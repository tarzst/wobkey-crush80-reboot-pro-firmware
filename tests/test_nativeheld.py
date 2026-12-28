import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from build_nativeheld import OUTPUT_SHA256, assemble, compile_payload, load_plan, load_release_plan
from nativeheld.elf_layout import audit_gp, sections, symbols
from nativeheld.trns import patch as trns_patch
from rc2emu.coldstart import Live
from rc2emu.keyboard import DISPATCH, GP, SELECT_SENDER, USB_ENDPOINT_WRITE, Keyboard
from test_firmware import load_tool

LOCAL_RISCV_CC = ROOT.parent / 'crush80-fix/via-research-20261010/toolchain/root/usr/bin/riscv64-unknown-elf-gcc'
RISCV_CC = shutil.which('riscv64-unknown-elf-gcc') or (str(LOCAL_RISCV_CC) if LOCAL_RISCV_CC.exists() else None)


class NativeHeldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc2 = (ROOT / 'firmware/patched/Crush80-RGB-20260618-MacLayers-RC2.bin').read_bytes()
        cls.image = (ROOT / 'firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin').read_bytes()
        cls.elf = (ROOT / 'firmware/nativeheld/NativeHeld-20261228.elf').read_bytes()
        cls.plan = load_plan()

    def test_preview_still_reconstructs_from_archived_payload(self):
        elf = (ROOT / 'firmware/nativeheld/NativeHeld-20261021.elf').read_bytes()
        image = (ROOT / 'firmware/patched/Crush80-RGB-0108-NativeHeld-20261021.bin').read_bytes()
        self.assertEqual(assemble(self.rc2, elf), image)

    def test_exact_image_reconstructs_from_published_payload_and_rc2(self):
        self.assertEqual(hashlib.sha256(self.image).hexdigest(), OUTPUT_SHA256)
        self.assertEqual(assemble(self.rc2, self.elf), self.image)
        self.assertEqual(len(self.image), 124436)
        self.assertEqual(struct.unpack_from('<I', self.image, 24)[0], len(self.image))
        self.assertEqual(zlib.crc32(self.image), 0xffffffff)
        base, _ = trns_patch(self.rc2)
        for a, b in self.plan['protected_ranges']:
            self.assertEqual(self.image[a:b], base[a:b])
        self.assertEqual(len(self.plan['hooks']), 20)
        self.assertEqual(len({h['offset'] for h in self.plan['hooks']}), 20)

    def test_only_declared_sections_hooks_and_crc_differ(self):
        base, _ = trns_patch(self.rc2)
        allowed = [(s.address - 0x20000000, s.address - 0x20000000 + s.size)
                   for s in sections(self.elf) if s.flags & 2 and s.size]
        allowed += [(h['offset'], h['offset'] + 4) for h in self.plan['hooks']]
        allowed += [(p['offset'], p['offset'] + 4) for p in self.plan['pairing_patches']]
        allowed.append((len(base) - 4, len(base)))
        for i, (a, b) in enumerate(zip(base, self.image)):
            if a != b:
                self.assertTrue(any(start <= i < end for start, end in allowed), hex(i))

    def test_corrupt_source_and_payload_are_rejected(self):
        damaged = bytearray(self.rc2)
        damaged[0x1000] ^= 1
        with self.assertRaises(ValueError):
            assemble(bytes(damaged), self.elf)
        shoff = struct.unpack_from('<I', self.elf, 32)[0]
        payload_index = next(i for i, s in enumerate(sections(self.elf)) if s.flags & 4 and s.size)
        offset = struct.unpack_from('<I', self.elf, shoff + payload_index * 40 + 16)[0]
        damaged = bytearray(self.elf)
        damaged[offset] ^= 1
        with self.assertRaisesRegex(ValueError, 'differs from tested bytes'):
            assemble(self.rc2, bytes(damaged))
        damaged = bytearray(self.elf)
        flags_at = shoff + payload_index * 40 + 8
        flags = struct.unpack_from('<I', damaged, flags_at)[0]
        struct.pack_into('<I', damaged, flags_at, flags | 1)
        with self.assertRaisesRegex(ValueError, 'invalid read-only placement'):
            assemble(self.rc2, bytes(damaged))

    def test_manifest_and_checksums_match_public_files(self):
        manifest = json.loads((ROOT / 'firmware/nativeheld/manifest.json').read_text())
        for key, value in load_release_plan().items():
            self.assertEqual(self.plan[key], value, key)
        self.assertEqual((ROOT / manifest['image']['file']).read_bytes(), self.image)
        self.assertEqual((ROOT / manifest['payload']['file']).read_bytes(), self.elf)
        for name, digest in manifest['sources'].items():
            self.assertFalse(Path(name).is_absolute())
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual(hashlib.sha256(self.elf).hexdigest(), manifest['payload']['sha256'])
        for line in (ROOT / 'SHA256SUMS').read_text().splitlines():
            digest, name = line.split(None, 1)
            self.assertEqual(hashlib.sha256((ROOT / name.strip()).read_bytes()).hexdigest(), digest, name)

    def test_exact_flasher_policy_and_rollback(self):
        tool = load_tool()
        self.assertEqual(tool.reject_unsafe_image(self.image), OUTPUT_SHA256)
        for crc in (0xca2d85dc, 0xfe1aa4c2, 0x350ad5c5, 0x239d8875, 0x13dadb12,
                    0x2f4f4974, 0x0b43de9a, 0xd852d17a, 0x2e715951, 0x94381247):
            tool.validate_flash_transition(OUTPUT_SHA256, crc)
        with self.assertRaises(RuntimeError):
            tool.validate_flash_transition(OUTPUT_SHA256, 0x12345678)
        for old in ('b1dcb56d42c0a2fad1006d572392630a5d4c15f92b63f1701784f732426886da',
                    '7663f2fc7357ce3f4ae7f1331577c8e0f2a1bd0f7b1c038a89a6efab31ce7d88',
                    '4ac22516b72b93a33252f7a7e2e1c72a115c635e93e0192b70eac9d2d0fdc95f'):
            tool.validate_flash_transition(old, 0x94381247)
        altered = bytearray(self.image)
        altered[0x1000] ^= 1
        altered[-4:] = struct.pack('<I', ~zlib.crc32(altered[:-4]) & 0xffffffff)
        with self.assertRaises(ValueError):
            tool.reject_unsafe_image(altered)

    @unittest.skipUnless(shutil.which('cc'), 'native C checks require a host C compiler')
    def test_native_ownership_and_streaming_macros(self):
        source = ROOT / 'src/nativeheld'
        with tempfile.TemporaryDirectory(prefix='crush80-native-test-') as folder:
            executable = Path(folder) / 'check'
            subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wpedantic',
                            '-I', str(source / 'compact'), str(ROOT / 'tests/nativeheld_check.c'),
                            *[str(source / 'compact' / name) for name in
                              ('compact_holds.c', 'delta_adapter.c', 'macro_stream.c')],
                            '-o', str(executable)], check=True, timeout=30)
            subprocess.run([str(executable)], check=True, timeout=10)

    def test_elf_symbols_and_gp_audit(self):
        syms = symbols(self.elf)
        self.assertIn('cdb_hook_physical', syms)
        self.assertIn('cdb_via_packet', syms)
        self.assertEqual(audit_gp(self.elf), [syms['cdb_oem_common']])

    def test_rc2emu_cold_start_and_live_chords(self):
        keymap = [[0] * 128 for _ in range(4)]
        keymap[0][0] = 0x0104  # LCTL(KC_A)
        keymap[0][1] = 0x0005  # KC_B
        keymap[0][2] = 0x5221  # MO(1)
        keymap[1][1] = 0x0001  # KC_TRNS -> falls back to KC_B on layer 0
        keymap[1][2] = 0x0001
        live = Live(self.image, keymap=keymap)
        live.run(300)
        # A fixed instruction budget can expire inside the guarded poll.
        live.finish_iteration()
        self.assertEqual(live.m.gp(929), 8)
        self.assertEqual(live.m.cpu.csr[0x300] & 8, 8)
        live.take()
        live.event(0, True)
        self.assertEqual(live.take(1)[-1], '0100040000000000')
        live.event(1, True)
        self.assertEqual(live.take(1)[-1], '0100040500000000')
        live.event(0, False)
        self.assertEqual(live.take(1)[-1], '0000000500000000')
        live.event(2, True)
        live.event(1, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        live.event(1, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(1, False)
        live.event(2, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        self.assertEqual(live.m.cpu.csr[0x300] & 8, 8)

    def test_rc2emu_macro_interrupt_and_reset_scopes(self):
        keymap = [[0] * 128 for _ in range(4)]
        keymap[0][1] = 0x0104  # LCTL(KC_A)
        macros = bytearray(b'a\x00'.ljust(512, b'\x00'))
        kb = Keyboard(keymap, macros=macros, image=self.image, fast_delay=True)
        m = kb.machine
        m.bus.poke(0x9F000, bytes([0xA5]) * 4096)
        m.cpu.csr[0x300] = 8
        m.cpu.hooks[0x2001ADE4] = m._returned
        m.set_gp(929, 7)
        m.cpu.x[10] = 0x80800 + 929
        m.cpu.x[13] = 8
        m.call(0x2001ADE0)
        m.cpu.hooks.pop(0x2001ADE4, None)
        self.assertEqual(m.gp(929), 8)
        kb.key(1, True)
        self.assertEqual(m.bus.peek(0x80800 + 848, 8).hex(), '0100040000000000')
        # Verify atomic reset scope (0x1B728..0x1B75C) clears both stock buffers and NativeHeld state
        m.cpu.hooks[0x2001B75C] = m._returned
        m.cpu.hooks[0x2001B63C] = m._returned
        m.cpu.x[8] = 0x80800 + 804
        m.cpu.x[9] = 0x02
        m.call(0x2001B728)
        m.cpu.hooks.pop(0x2001B75C, None)
        m.cpu.hooks.pop(0x2001B63C, None)
        self.assertEqual(m.bus.peek(0x80800 + 848, 8).hex(), '0000000000000000')
        self.assertEqual(m.cpu.csr[0x300] & 8, 8)
        # Verify streaming macro execution and re-entrancy guard during flash read
        seen_guard = []
        orig_flash_read = kb._flash_read

        def hooked_flash_read(mm):
            seen_guard.append(mm.bus.peek(0x80BE4 + 445, 1)[0])
            return orig_flash_read(mm)

        m.stub(0x2000D510, hooked_flash_read)
        kb.take()
        m.set_gp(392, 0)
        m.set_gp(813, m.gp(813) | 4)
        kb.idle(20)
        self.assertEqual(seen_guard, [1])
        ep1 = [data for ep, data, _ in kb.take() if ep == 1]
        self.assertIn('0000040000000000', ep1)
        self.assertEqual(ep1[-1], '0000000000000000')


    def test_factory_fn_survives_win_mac_round_trip(self):
        # Factory 0108: even L2 and L3 have MO(1), not MO(3).
        fn, f1, m = 90, 1, 72
        keymap = [[0] * 128 for _ in range(4)]
        for layer in keymap:
            layer[fn], layer[f1], layer[m] = 0x5221, 0x003A, 0x0010
        keymap[1][f1], keymap[1][m] = 0x00BE, 0x7F06
        kb = Keyboard(keymap, image=self.image, fast_delay=True)
        machine = kb.machine

        def check_fn():
            kb.tap(fn, f1)
            self.assertIn('037000', [data for _, data, _ in kb.take()])
            kb.tap(f1)
            self.assertIn('00003a0000000000', [data for _, data, _ in kb.take()])

        check_fn()
        for mac in (True, False):
            kb.key(fn, True)
            kb.key(m, True)
            for _ in range(60):
                # Accelerate timer ISR counters for the OEM long-press handler.
                machine.set_gp(916, 1)
                machine.set_gp(928, 40)
                machine.call(0x2001AC64)
            kb.key(m, False)
            kb.key(fn, False)
            kb.take()
            self.assertEqual(bool(machine.gp(130)), mac)
            check_fn()

    def test_pairing_timer_ignores_other_slots_transports_and_reset(self):
        keys = [[0] * 128 for _ in range(4)]
        keys[0][90] = 0x5221
        kb = Keyboard(keys, image=self.image, fast_delay=True)
        m = kb.machine
        m.stub(SELECT_SENDER, lambda mm: 0)
        kb.key(90, True)
        m.stub(0x2000e804, lambda mm: self.fail('unexpected configuration write'))
        m.stub(0x2000cccc, lambda mm: self.fail('unexpected reset'))
        # Inject stale channel flags with one tick left before timeout.
        for mode, slot, flags in ((0, 1, 8), (1, 0, 8), (2, 0, 64), (0, 0, 0x88)):
            with self.subTest(mode=mode, slot=slot, flags=flags):
                m.set_gp(339, mode)
                m.set_gp(0x12d1, slot)
                m.set_gp(806, flags)
                m.set_gp(918, 59)
                m.set_gp(916, 1)
                m.set_gp(928, 40)
                m.call(0x2001ac64)
                self.assertEqual(m.gp(918), 0)

    def test_wireless_pairing_requires_continuous_fn_and_channel_hold(self):
        for mac in (False, True):
            for channel in range(1, 5):
                with self.subTest(mac=mac, channel=channel):
                    self._check_pairing(mac, channel)

    def _check_pairing(self, mac, channel):
        keys = [[0] * 128 for _ in range(4)]
        fn, number = 90, 16 + channel
        layer = 3 if mac else 1
        keys[2 if mac else 0][fn] = 0x5220 + layer
        keys[layer][number] = 0x7f00 + channel % 4
        kb = Keyboard(keys, image=self.image, mac=mac, fast_delay=True)
        m = kb.machine
        m.cpu.csr[0x300] = 8
        m.set_gp(339, int(channel == 4))
        m.set_gp(0x12d1, (channel - 1) % 3)  # already on the requested slot
        events = []
        m.stub(SELECT_SENDER, lambda mm: 0)
        m.stub(0x2000e804, lambda mm: events.append(tuple(mm.cpu.x[11:13])) or 16)
        m.stub(0x2000f858, lambda mm: events.append('BLE'))
        m.stub(0x20010194, lambda mm: 0)
        m.stub(0x2000f7b8, lambda mm: 0)
        m.stub(0x2000f518, lambda mm: events.append(mm.cpu.x[10]))

        def ticks(count):
            for _ in range(count):
                m.set_gp(916, 1)
                m.set_gp(928, 40)
                m.call(0x2001ac64)

        for first, second in ((fn, number), (number, fn)):
            kb.key(fn, True)
            kb.key(number, True)
            ticks(59)
            kb.key(first, False)
            ticks(2)
            kb.key(second, False)
            self.assertEqual(events, [])
            self.assertEqual(m.gp(918), 0)
        kb.key(fn, True)
        kb.key(number, True)
        ticks(59)
        self.assertEqual(events, [])
        ticks(1)
        self.assertEqual(events, [(0x8a000, 16), 7 if channel == 4 else 'BLE'])
        ticks(61)
        self.assertEqual(len(events), 2)

    def test_fn_rgb_saves_once_and_survives_config_reload(self):
        for mode in (2, 1, 0):  # USB, 2.4 GHz, BLE selectors; no radio emulation
            for mac in (False, True):
                for fn_first in (False, True):
                    with self.subTest(mode=mode, mac=mac, fn_first=fn_first):
                        self.check_rgb_journal(mode, mac, fn_first)

    def check_rgb_journal(self, mode, mac, fn_first):
        fn, effect, logo, side = 90, 45, 43, 58
        keymap = [[1] * 128 for _ in range(4)]
        keymap[0][fn], keymap[2][fn] = 0x5221, 0x5223
        for layer in (keymap[1], keymap[3]):
            layer[effect], layer[logo], layer[side] = 0x7821, 0x7F07, 0x7F0A
        kb = Keyboard(keymap, image=self.image, mac=mac, fast_delay=True)
        m = kb.machine
        m.stub(SELECT_SENDER, lambda mm: 0)
        m.cpu.csr[0x300] = 8
        m.set_gp(339, mode)
        m.set_gp(105, 7)
        m.set_gp(805, 0x10)  # unrelated status bit
        config = GP + 104
        flash = bytearray(b'\xff' * 4096)
        flash[:64] = m.bus.peek(config, 64)
        writes = []

        # Run the OEM journal writer and loader; model only the flash hardware.
        def transfer(mm, write=False):
            address, size, buf = mm.cpu.x[10:13]
            offset = address - 0x83000
            self.assertTrue(0 <= offset <= len(flash) - size)
            if write:
                writes.append((address, size))
                flash[offset:offset + size] = mm.bus.peek(buf, size)
            else:
                mm.bus.poke(buf, flash[offset:offset + size])
            return 0

        m.stub(0x20008C48, transfer)
        m.stub(0x20008CE0, lambda mm: transfer(mm, True))
        kb.tap(fn)
        m.call(0x2001A938)
        self.assertEqual(writes, [])
        kb.key(fn, True)
        kb.tap(effect)
        kb.tap(logo)
        kb.tap(side)
        kb.key(effect, True)
        if not fn_first:
            kb.key(effect, False)
        m.call(0x2001A938)
        self.assertEqual(writes, [])
        kb.key(fn, False)
        self.assertEqual(m.gp(805) & 0x31, 0x11)
        if fn_first:
            kb.key(effect, False)
        m.call(0x2001A938)
        kb.tap(fn)
        m.call(0x2001A938)
        self.assertEqual(writes, [(0x83040, 64)])
        expected = flash[:64]
        expected[1], expected[32], expected[36] = 9, 2, 2
        m.bus.poke(config, bytes(64))
        self.assertEqual(m.call(0x2000E75C, 0x83000, config, 64), 64)
        self.assertEqual(m.bus.peek(config, 64), expected)

    def report_keyboard(self, mode):
        layout = [[0] * 128 for _ in range(4)]
        layout[0][49:51] = [4, 5]  # A, B
        kb = Keyboard(layout, image=self.image, debounced=True, fast_delay=True)
        m = kb.machine
        m.set_gp(339, mode)
        m.cpu.csr[0x300] = 8
        if mode in (0, 1):
            # Run the selector, connected sender and real queue copy. Skip
            # radio service outside that path, returning via the OEM epilogue.
            m.set_gp(466 if mode == 0 else 497, 2)
            if mode == 0:
                m.stub(0x6c68, lambda m: 0)

            def finish(c):
                c.pc = 0x20010f14 if mode == 0 else 0x200126d8

            for pc in ((0x20010db0, 0x20010d40) if mode == 0 else (0x200127ec,)):
                m.cpu.hooks[pc] = finish
            return kb
        # Exercise the actual byte-copy loop, not Keyboard's atomic capture.
        del m.cpu.hooks[USB_ENDPOINT_WRITE]
        m.set_gp(757, 1)
        m.device.values[0x8010080b] = 1
        return kb

    @staticmethod
    def fifo(m, endpoint):
        return bytes(v for rw, _, addr, _, v in m.device.log
                     if rw == 'w' and addr == 0x80100818 + endpoint)

    def press_b_with_pending_release(self, kb, request):
        m = kb.machine
        delivered = pending = False

        def trace(c, pc, op):
            nonlocal delivered, pending
            # The timer IRQ can only run when MIE is set.
            pending = pending or request(c, pc)
            if not pending or not c.csr[0x300] & 8:
                return
            c.trace = None
            saved = (c.x[:], c.pc, dict(c.csr), c.steps, c.min_sp)
            c.csr[0x300] &= ~8
            m.set_gp(4904 + 1, 0)  # release A, column 1
            m.call(DISPATCH, 1)
            c.x[:], c.pc, c.csr, c.steps, c.min_sp = saved
            delivered = True

        m.cpu.trace = trace
        kb.key(50, True)
        self.assertTrue(delivered)
        self.assertEqual(m.bus.peek(GP + 848, 8), bytes.fromhex('0000000500000000'))

    def test_radio_release_during_enqueue(self):
        for mode in (0, 1):
            with self.subTest(mode=mode):
                kb = self.report_keyboard(mode)
                m = kb.machine
                kb.key(49, True)
                # After memcpy, just before the producer index advances.
                self.press_b_with_pending_release(kb, lambda c, pc: pc == 0x2000c7e4)
                kb.idle(2)
                self.assertEqual(m.gp(4612), 3)
                self.assertEqual([m.bus.peek(GP + 4324 + 18*i, 10).hex() for i in range(3)],
                                 ['24080000040000000000', '24080000040500000000',
                                  '24080000000500000000'])
                self.assertEqual(m.gp(804) & 2, 0)

    def test_radio_full_queue_retry_and_index_wrap(self):
        for mode in (0, 1):
            for status in (0x1880, 0x1888):
                with self.subTest(mode=mode, status=status):
                    kb = self.report_keyboard(mode)
                    m = kb.machine
                    m.cpu.csr[0x300] = status
                    m.set_gp(4612, 255)
                    m.set_gp(4613, 239)  # all 16 slots occupied
                    flags = 0x5a193021
                    m.set_gp(804, flags | 0x401e, 4)
                    reports = [(36, 848, 8), (39, 4841, 15), (37, 793, 2),
                               (38, 913, 2), (35, 861, 7)]
                    packets = []
                    for kind, offset, size in reports:
                        data = bytes(range(kind, kind + size))
                        m.bus.poke(GP + offset, data)
                        packets.append(bytes([kind, size]) + data)

                    def trace(c, pc, op):
                        if pc == 0x2000c794:
                            self.assertEqual(c.csr[0x300], status & ~8)
                        if pc == 0x20009240:
                            self.assertEqual(c.csr[0x300], status)

                    m.cpu.trace = trace
                    queue = m.bus.peek(GP + 4324, 290)
                    kb.idle()
                    self.assertEqual(m.bus.peek(GP + 4324, 290), queue)
                    self.assertEqual(m.gp(804, 4), flags | 0x401e)
                    self.assertEqual(m.bus.peek(GP + 861, 7), packets[-1][2:])
                    self.assertEqual(m.cpu.csr[0x300], status)
                    m.set_gp(4613, 255)
                    kb.idle()
                    self.assertEqual(m.gp(4612), 4)
                    for i, packet in enumerate(packets):
                        slot = GP + 4324 + 18 * ((15 + i) % 16)
                        self.assertEqual(m.bus.peek(slot, len(packet)), packet)
                    self.assertEqual(m.gp(804, 4), flags)
                    self.assertEqual(m.bus.peek(GP + 861, 7), bytes([35]) + bytes(6))
                    self.assertEqual(m.cpu.csr[0x300], status)

    def test_usb_release_during_fifo_copy(self):
        for after in range(1, 9):
            with self.subTest(after=after):
                kb = self.report_keyboard(2)
                m = kb.machine
                kb.key(49, True)
                m.device.values[0x80100821] = 0  # host consumed A
                self.press_b_with_pending_release(
                    kb, lambda c, pc: pc == 0x2000cc98 and c.x[14] == after)
                m.device.values[0x80100821] = 0
                kb.idle(2)
                self.assertEqual(self.fifo(m, 1), bytes.fromhex(
                    '0000040000000000 0000040500000000 0000000500000000'))
                self.assertEqual(m.gp(804) & 2, 0)

    def test_usb_ack_and_retry_preserve_interrupt_state(self):
        # mask, buffer, report ID (None for unnumbered 6KRO), length
        for mask, offset, report, size in [(2, 848, None, 8), (4, 4840, 1, 16),
                                           (8, 792, 3, 3), (16, 912, 2, 3),
                                           (0x4000, 860, 6, 8)]:
            for status in (0x1880, 0x1888):
                with self.subTest(mask=mask, status=status):
                    kb = self.report_keyboard(2)
                    m = kb.machine
                    m.cpu.csr[0x300] = status
                    ep = 1 if report is None else 2
                    data = bytes([report or 0]) + bytes(range(1, size))
                    m.bus.poke(GP + offset, data)
                    other = 0x5a193021
                    m.set_gp(804, other | mask, 4)

                    def check_guard(c, pc, op):
                        if pc == USB_ENDPOINT_WRITE or pc == 0x2000cc94:
                            self.assertEqual(c.csr[0x300] & 8, 0)

                    def watch(addr, width, value, pc):
                        if addr == GP + 804:
                            self.assertEqual(m.cpu.csr[0x300] & 8, 0)

                    m.cpu.trace = check_guard
                    m.bus.watch = watch
                    m.device.values[0x80100820 + ep] = 1  # endpoint busy
                    kb.idle()
                    self.assertEqual(self.fifo(m, ep), b'')
                    self.assertEqual(m.gp(804, 4), other | mask)
                    self.assertEqual(m.bus.peek(GP + offset, size), data)
                    self.assertEqual(m.cpu.csr[0x300], status)
                    m.device.values[0x80100820 + ep] = 0
                    kb.idle()
                    self.assertEqual(self.fifo(m, ep), data)
                    self.assertEqual(m.gp(804, 4), other)
                    self.assertEqual(m.cpu.csr[0x300], status)
                    expected = data[:2] + bytes(6) if report == 6 else data
                    self.assertEqual(m.bus.peek(GP + offset, size), expected)

    def test_usb_rgb_frames_match_manual_selection_after_phase_clear(self):
        for effect in (11, 15):  # FLOWERS_OPEN, RAIN
            with self.subTest(effect=effect):
                live = Live(self.image)
                m = live.m
                # Let the real USB main loop reinitialize and then clear RGB.
                m.set_gp(105, effect)
                live.run(350)
                self.assertEqual((m.gp(339), m.gp(929)), (2, 8))
                self.assertEqual(m.bus.peek(GP + 3524, 112), bytes(112))
                # Model a configured USB host, past the connection indicator.
                m.set_gp(757, 1)
                m.set_gp(808, m.gp(808) & ~4)
                m.set_gp(807, m.gp(807) & ~2)
                m.set_gp(106, 9)
                m.set_gp(134, 0)
                config = m.bus.peek(GP + 104, 64)

                def frames():
                    result = []
                    for _ in range(3):
                        m.set_gp(871, 40)
                        m.call(0x2000A104)  # full OEM render dispatch and epilogue
                        self.assertEqual(m.gp(871), 0)
                        result.append(m.bus.peek(GP + 0x1340, 92 * 3))
                    return result

                restored = frames()
                m.call(0x2000CD88)  # normal manual application of this effect
                self.assertEqual(restored, frames())
                self.assertNotEqual(restored[0], restored[1])
                self.assertGreater(len(set(restored[0][i:i+3] for i in range(0, 276, 3))), 20)
                self.assertEqual(m.bus.peek(GP + 104, 64), config)

    def test_mac_overlays_and_transparent_fallback(self):
        keymap = [[1] * 128 for _ in range(4)]
        keymap[2][0:2] = [0x5221, 0x5223]  # MO(1), custom Mac MO(3)
        keymap[0][2:5] = [4, 4, 4]
        keymap[2][2:5] = [5, 5, 1]
        keymap[1][2:5] = [6, 1, 1]
        keymap[3][2] = 7
        keymap[1][5], keymap[2][5] = 0, 5  # KC_NO blocks fallback
        kb = Keyboard(keymap, image=self.image, mac=True, fast_delay=True)
        for chord, usage in [((2,), 5), ((0, 2), 6), ((1, 2), 7),
                             ((0, 1, 2), 7), ((0, 3), 5), ((0, 4), 4)]:
            with self.subTest(chord=chord):
                kb.tap(*chord)
                reports = [data for ep, data, _ in kb.take() if ep == 1]
                self.assertEqual(reports, [f'0000{usage:02x}0000000000', '0000000000000000'])
        kb.tap(0, 5)
        self.assertEqual(kb.take(), [])

    @unittest.skipUnless(RISCV_CC, 'RISC-V build tests require riscv64-unknown-elf-gcc')
    def test_source_build_matches_release(self):
        with tempfile.TemporaryDirectory(prefix='crush80-riscv-test-') as folder:
            elf = compile_payload(RISCV_CC, Path(folder), self.plan)
        self.assertEqual(assemble(self.rc2, elf, self.plan), self.image)

    def test_layer_operators_and_redundant_flash_writes(self):
        syms = symbols(self.elf)
        self.assertEqual(audit_gp(self.elf), [syms['cdb_oem_common']])
        keymap = [[0] * 128 for _ in range(4)]
        keymap[0][0] = 0x0104  # LCTL(KC_A)
        keymap[0][1] = 0x2204  # MT(MOD_LSFT, KC_A)
        keymap[0][2] = 0x0005  # KC_B
        keymap[0][3] = 0x412C  # LT(1, KC_SPC)
        keymap[0][4] = 0x5281  # OSL(1)
        keymap[0][5] = 0x5261  # TG(1)
        keymap[0][6] = 0x52C1  # TT(1)
        keymap[0][7] = 0x5F10  # FN_MO13
        keymap[0][8] = 0x5222  # MO(2)
        keymap[0][9] = 0x5242  # DF(2)
        keymap[0][10] = 0x00E1  # KC_LSFT
        keymap[0][11] = 0x00E5  # KC_RSFT
        keymap[0][12] = 0x002D  # KC_MINS
        keymap[0][13] = 0x001E  # KC_1
        keymap[0][14] = 0x002C  # KC_SPC
        keymap[0][15] = 0x7C73  # CW_TOGG
        keymap[0][16] = 0x7C16  # KC_GESC
        keymap[0][17] = 0x00E0  # KC_LCTL
        keymap[1][2] = 0x0006  # KC_C on layer 1
        keymap[1][5] = 0x0001  # KC_TRNS -> TG(1) on layer 0
        keymap[1][6] = 0x0001  # KC_TRNS -> TT(1) on layer 0
        keymap[1][8] = 0x0001  # KC_TRNS -> MO(2) on layer 0
        keymap[2][2] = 0x0008  # KC_E on layer 2
        keymap[3][2] = 0x0007  # KC_D on layer 3
        live = Live(self.image, keymap=keymap)
        live.run(300)
        live.finish_iteration()
        self.assertEqual(live.m.gp(929), 8)
        self.assertEqual(live.m.device.values.get(0x8014014C), 0x0B700000)
        self.assertEqual(live.m.device.values.get(0x80140142), 0x80)
        self.assertTrue(any(op == 'w' and addr == 0x80140143 and val == 0x0C
                            for op, _, addr, _, val in live.m.device.log))
        live.take()
        live.event(0, True)
        self.assertEqual(live.take(1)[-1], '0100040000000000')
        live.event(0, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 1a. MT quick tap -> emits KC_A (0x04) then release
        live.event(1, True)
        live.event(1, False)
        reports = live.take(1)
        self.assertIn('0000040000000000', reports)
        self.assertEqual(reports[-1], '0000000000000000')
        # 1b. MT Quick Tap auto-repeat: pressing 1 again within 200ms holds KC_A immediately
        live.event(1, True)
        self.assertEqual(live.take(1)[-1], '0000040000000000')
        live.event(1, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 2a. MT Rolling protection (1 down -> 2 down -> 1 up -> 2 up): emits KC_A then KC_B without Shift
        live.event(1, True)
        live.event(2, True)
        live.event(1, False)
        reports = live.take(1)
        self.assertIn('0000040000000000', reports)
        self.assertEqual(reports[-1], '0000050000000000')
        live.event(2, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 2b. MT Permissive Hold (1 down -> 2 down -> 2 up -> 1 up): nested tap promotes MT to LSFT + KC_B
        live.event(1, True)
        live.event(2, True)
        live.event(2, False)
        reports = live.take(1)
        self.assertIn('0200050000000000', reports)
        self.assertEqual(reports[-1], '0200000000000000')
        live.event(1, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 2c. Reverse rolling (2 down -> 1 down -> 2 up -> 1 up): releasing prior key 2 does NOT promote MT 1
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(1, True)
        live.event(2, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        live.event(1, False)
        reports = live.take(1)
        self.assertIn('0000040000000000', reports)
        self.assertEqual(reports[-1], '0000000000000000')
        live.run(210)
        live.finish_iteration()
        live.take()
        # 3a. LT quick tap -> emits KC_SPC (0x2C) then release
        live.event(3, True)
        live.event(3, False)
        reports = live.take(1)
        self.assertIn('00002c0000000000', reports)
        self.assertEqual(reports[-1], '0000000000000000')
        # 3b. LT Quick Tap auto-repeat: pressing 3 again within 200ms holds KC_SPC immediately
        live.event(3, True)
        self.assertEqual(live.take(1)[-1], '00002c0000000000')
        live.event(3, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 4. LT + another key press -> promotes LT(1) and resolves key 2 on layer 1 as KC_C (0x06)
        live.event(3, True)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000060000000000')
        live.event(2, False)
        live.event(3, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 5. OSL(1) tap -> next key 2 resolves on layer 1 (KC_C = 0x06), subsequent key 2 back on layer 0 (KC_B = 0x05)
        live.event(4, True)
        live.event(4, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000060000000000')
        live.event(2, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 6. TG(1) toggles layer 1 on and off (through KC_TRNS on layer 1)
        live.event(5, True)
        live.event(5, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000060000000000')
        live.event(2, False)
        live.take()
        live.event(5, True)
        live.event(5, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 7. MT hold timeout (>200ms without other keys) promotes to pure modifier
        live.event(1, True)
        # Resume the actual poll loop. A time slice can stop inside a guarded
        # poll, where calling the poll recursively skips the timeout check.
        live.run(210)
        live.finish_iteration()
        self.assertEqual(live.take(1)[-1], '0200000000000000')
        live.event(1, False)
        self.assertEqual(live.take(1)[-1], '0000000000000000')
        # 8. OSL(1) held like MO(1): pressing a key while holding OSL(1) clears oneshot on release
        live.event(4, True)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000060000000000')
        live.event(2, False)
        live.event(4, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 9. TT(1): tap toggles layer 1 on/off; hold + key acts as momentary without toggling
        live.event(6, True)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000060000000000')
        live.event(2, False)
        live.event(6, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        live.event(6, True)
        live.event(6, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000060000000000')
        live.event(2, False)
        live.take()
        live.event(6, True)
        live.event(6, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 10. FN_MO13 + MO(2) activates Tri-Layer 3 (KC_D = 0x07)
        live.event(7, True)
        live.event(8, True)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000070000000000')
        live.event(2, False)
        live.event(8, False)
        live.event(7, False)
        live.take()
        # 11. DF(2) switches default layer to 2 (KC_E = 0x08); physical OS switch resets DF
        live.event(9, True)
        live.event(9, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000080000000000')
        live.event(2, False)
        live.take()
        live.m.set_gp(130, 1)  # switch to Mac
        live.m.set_gp(130, 0)  # switch back to Win (first event on Mac then Win resets DF)
        live.m.set_gp(130, 1)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000080000000000')
        live.event(2, False)
        live.take()
        live.m.set_gp(130, 0)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 12. Caps Word: Both Shifts (10 + 11) toggles Caps Word on; letters/minus shifted, digits preserved, Space breaks
        live.event(10, True)
        live.event(11, True)
        live.event(10, False)
        live.event(11, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0200050000000000')
        live.event(2, False)
        live.take()
        live.event(12, True)
        self.assertEqual(live.take(1)[-1], '02002d0000000000')
        live.event(12, False)
        live.take()
        live.event(13, True)
        self.assertEqual(live.take(1)[-1], '00001e0000000000')
        live.event(13, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0200050000000000')
        live.event(2, False)
        live.take()
        live.event(14, True)
        self.assertEqual(live.take(1)[-1], '00002c0000000000')
        live.event(14, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        live.event(15, True)
        live.event(15, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0200050000000000')
        live.event(2, False)
        live.take()
        live.event(15, True)
        live.event(15, False)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 12b. Caps Word + Ctrl shortcut: Ctrl+B emits clean Ctrl+B without Shift and exits Caps Word
        live.event(15, True)
        live.event(15, False)
        live.event(17, True)
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0100050000000000')
        live.event(2, False)
        live.event(17, False)
        live.take()
        live.event(2, True)
        self.assertEqual(live.take(1)[-1], '0000050000000000')
        live.event(2, False)
        live.take()
        # 13. MT(MOD_LSFT, KC_A) + KC_GESC within 200ms promotes MT and resolves KC_GESC to Shift + KC_GRV (0x35)
        live.event(1, True)
        live.event(16, True)
        self.assertEqual(live.take(1)[-1], '0200350000000000')
        live.event(16, False)
        live.event(1, False)
        live.take()
        # Verify VIA 0x13 buffer write in RISC-V emulator skips flash program when unchanged
        programs = []
        erases = []
        live.m.stub(0x2000D58C, lambda mm: programs.append((mm.cpu.x[10], mm.cpu.x[11])))
        live.m.stub(0x20008D44, lambda mm: erases.append(mm.cpu.x[10]))
        pkt_addr = 0x80800 + 932
        current_chunk = live.m.bus.peek(0x80800 - 1536, 28)
        packet = bytes([0x13, 0x00, 0x00, 28]) + current_chunk
        live.m.bus.poke(pkt_addr, packet)
        live.m.call(syms['cdb_via_packet'], pkt_addr, sp=0x9FA00)
        self.assertEqual(programs, [])
        self.assertEqual(erases, [])
        # Modify 1 byte on layer 0 and verify exactly 1 flash slot write occurs
        modified = bytearray(current_chunk)
        modified[0] ^= 0xFF
        live.m.bus.poke(pkt_addr, bytes([0x13, 0x00, 0x00, 28]) + bytes(modified))
        live.m.call(syms['cdb_via_packet'], pkt_addr, sp=0x9FA00)
        self.assertEqual(len(programs), 1)
        self.assertEqual(programs[0][1], 256)


if __name__ == '__main__':
    unittest.main()
