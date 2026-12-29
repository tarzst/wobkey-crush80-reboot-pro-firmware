"""Full Board RGB regression tests on the firmware's HID and LED driver paths."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import unittest

from test_c8usb import Control, Dual, FRAME, GP, REPLY, TOKEN, rgb, verify_release
from test_lamparray import fill, multi
from fullboard import candidate, verify, OVERLAY, OUTPUT_SHA256, SLOTS
import c8usb
import lamparray
from lamp_purposes import OUTPUT_SHA256 as COMBINED
from test_firmware import load_tool
from nativeheld.elf_layout import symbols


def scale(i, color):
    return bytes(c * color[3] // (340 if i < 92 else 1020) for c in color[:3])


class FullBoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = verify()
        cls.symbols = symbols(OVERLAY.read_bytes())

    def setUp(self):
        self.usb = Dual(self.image)
        self.m = self.usb.m
        self.host = Control(self.m)
        self.settings = self.m.bus.peek(GP+104, 64)

    def tearDown(self):
        self.assertEqual(self.m.bus.peek(GP+104, 64), self.settings)

    def tick(self, duration=15):
        self.m.set_gp(369, 0)
        self.m.set_gp(856, 20)
        self.usb.live.run(duration)
        self.usb.live.finish_iteration()

    def assert_driver(self, expected):
        self.tick()
        self.assertEqual(self.m.bus.peek(FRAME, 327), expected)
        grb = bytes(0xf0 if c & (1 << bit) else 0xc0
                    for r, g, b in zip(*[iter(expected)] * 3)
                    for c in (g, r, b) for bit in reversed(range(8)))
        self.assertEqual(self.m.bus.peek(GP+5256, 109*24), grb)

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_source_build_matches_release(self):
        image, _, elf = candidate()
        self.assertEqual(image, self.image)
        self.assertEqual(elf, OVERLAY.read_bytes())

    def test_release_policy(self):
        tool = load_tool()
        self.assertEqual(tool.reject_unsafe_image(self.image), OUTPUT_SHA256)
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[OUTPUT_SHA256]['from_crcs'], (0x29740187, 0xd9059e31))
        tool.validate_flash_transition(OUTPUT_SHA256, 0x29740187)
        previous = tool.reject_unsafe_image(verify_release())
        tool.validate_flash_transition(previous, 0xfd280b1b)
        for digest in tool.APPROVED_FLASH_IMAGES:
            with self.assertRaises(RuntimeError):
                tool.validate_flash_transition(digest, 0xa69137ca)
            if digest not in (previous, COMBINED):
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(digest, 0xfd280b1b)
        altered = bytearray(self.image)
        altered[0xb868] ^= 1
        with self.assertRaises(ValueError):
            tool.reject_unsafe_image(altered)

    def test_plane_bounds_and_timeout(self):
        # Trap any new reader or writer in the extended first bank, and
        # put canaries between the three banks through both ownership modes.
        m = self.m
        start = GP+3268
        guards = [(start+127, b'\x43'), (start+240, b'\xaa'*16), (start+368, b'\x55'*16)]
        for address, data in guards:
            m.bus.poke(address, data)
        read, write = m.bus.read, m.bus.write
        sym = self.symbols
        ranges = [(sym['copy'], sym['ack']), (sym['render_planes'], 0x2001c95c),
                  (sym['logo_copy'], 0x2000e4dc), (sym['publish'], 0x2001bfb8),
                  (sym['acquire'], 0x2000e4dc), (sym['next'], sym['finish'])]

        def check(a, n, pc):
            if a < start+128 and a+n > start+92:
                self.assertTrue(any(lo <= pc < hi for lo, hi in ranges), (hex(pc), hex(a)))

        def observed_read(a, n, pc):
            check(a, n, pc)
            return read(a, n, pc)

        def observed_write(a, n, v, pc):
            check(a, n, pc)
            return write(a, n, v, pc)

        m.bus.read, m.bus.write = observed_read, observed_write
        self.host.send(b'\x0c\x00')
        self.host.send(fill(0, 108, (32, 0, 200, 255)))
        self.host.send(b'\x0c\x01')
        for i in range(6):
            p = bytes([13, i, 0, 1]) + bytes([i+1])*56 + b'C8\x03Z'
            self.assertEqual(self.usb.exchange(p), (p[:8] if i == 5 else b'', REPLY))
        for k in (0, 48, 49, 90, 111, 127):
            self.usb.live.event(k, True)
            self.usb.live.event(k, False)
        self.tick()
        self.assertEqual(m.gp(TOKEN), 6)
        m.set_gp(1500, (m.ticks() - (1 << 25)) & 0xffffffff, 4)
        self.tick()
        self.assertEqual(m.gp(TOKEN), 0)
        for address, data in guards:
            self.assertEqual(m.bus.peek(address, len(data)), data)

    def test_cancel_between_main_and_decorative_passes(self):
        m = self.m
        self.host.send(b'\x0c\x00')
        seen = []

        def trace(c, pc, op):
            if pc == 0x2000b868 and not seen:
                seen.append(c.x[9])
                m.set_gp(TOKEN, 0)

        m.cpu.trace = trace
        self.tick()
        self.assertEqual(seen, [GP+104])

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_unified_purpose_is_only_metadata_change(self):
        base = lamparray.verify_base()
        hid = lamparray.interface(base) + c8usb.COLLECTION
        elf = lamparray.link(base, 'riscv64-unknown-elf-gcc', 'fullboard', hid, SLOTS)
        original, _ = lamparray.place(base, elf, hid, SLOTS)
        with self.assertRaises(ValueError):
            load_tool().reject_unsafe_image(original)
        self.assertEqual(original[:0x1bd38], self.image[:0x1bd38])
        self.assertEqual(original[0x1bd4a:-4], self.image[0x1bd4a:-4])
        before = Control(Dual(original).m)
        self.assertEqual(before.feature(7), self.host.feature(7))
        for i in range(109):
            old, new = before.feature(9), self.host.feature(9)
            self.assertEqual(old[19], 1 if i < 92 else 2 if i < 104 else 4)
            self.assertEqual(new, old[:19] + b'\x01' + old[20:])

    def test_control_only_host_updates_all_zones(self):
        # Model an app that selects only Control lamps. The system effect's
        # actual USB traffic has not been traced.
        self.m.bus.poke(FRAME+276, bytes(36) + b'\x3f\0\0'*5)
        lamps = [self.host.feature(9) for _ in range(109)]
        ids = [r[1] for r in lamps if r[19] & 1]
        self.assertEqual(ids, list(range(109)))
        self.host.send(b'\x0c\x00')
        self.host.send(fill(ids[0], ids[-1], (0, 0, 255, 255)))
        self.assertEqual(self.m.bus.peek(FRAME, 276), b'\0\0\xbf'*92)
        self.assertEqual(self.m.bus.peek(FRAME+276, 51), b'\0\0\x3f'*17)

    def test_windows_metadata(self):
        old = Control(Dual(verify_release()).m)
        self.assertEqual(self.host.feature(7), b'\x07\x6d\x00' + old.feature(7)[3:])
        for i in range(109):
            data = self.host.feature(9)
            _, index, x, y, _, _, purpose, *_, binding = struct.unpack('<BH5I6B', data)
            self.assertEqual(index, i)
            self.assertTrue(0 < x < 361950 and 0 < y < 114300)
            if i < 92:
                self.assertEqual(data, old.feature(9))
            else:
                self.assertEqual((purpose, binding), (1, 0))
        self.assertEqual(self.host.feature(9)[1], 0)
        for index in (108, 109, 65535):
            self.host.send(struct.pack('<BH', 8, index))
            self.assertEqual(self.host.feature(9)[1], 108 if index == 108 else 0)

    def test_individual_lamps_and_grb_output(self):
        self.host.send(b'\x0c\x00')
        colors = [(255, 255-i, i*2, 255-i) for i in range(109)]
        for i in range(0, 109, 8):
            part = colors[i:i+8]
            self.host.send(multi(range(i, i+len(part)), part, int(i+8 >= 109)))
        expected = b''.join(scale(i, color) for i, color in enumerate(colors))
        self.assert_driver(expected)
        white = (255,)*4
        self.host.send(fill(92, 109, white))
        self.host.send(multi([0, 109], [white]*2))
        self.assert_driver(expected)
        self.host.send(fill(0, 108, white))
        self.assert_driver(b'\xbf'*276 + b'\x3f'*51)
        self.host.send(b'\x0c\x01')
        self.assertEqual(self.m.gp(TOKEN), 0)
        self.tick(120)
        self.assertNotEqual(self.m.bus.peek(FRAME+276, 51), b'\x3f'*51)

    def test_badge_status_and_pending_windows_frame(self):
        self.host.send(b'\x0c\x00')
        self.host.send(fill(0, 108, (0, 0, 255, 255)))
        self.host.send(fill(92, 108, (0, 255, 0, 255), 0))
        for offset, value in [(762, 1), (763, 0), (761, 255), (760, 0), (759, 0)]:
            self.m.set_gp(offset, value)
        self.tick()
        self.assertEqual(self.m.bus.peek(FRAME+312, 15), b'\x3f\0\0'*5)
        self.m.set_gp(763, 40)
        self.tick(40)
        self.assertEqual(self.m.gp(762), 0)
        self.assertEqual(self.m.bus.peek(FRAME+276, 51), b'\0\0\x3f'*17)
        self.host.send(fill(0, 0, (255, 255, 255, 255)))
        self.assertEqual(self.m.bus.peek(FRAME+276, 51), b'\0\x3f\0'*17)

    def test_plugin_via_and_indicators(self):
        if shutil.which('qjs'):
            js = ['qjs', '-m']
        elif shutil.which('node'):
            js = ['node', '--experimental-default-type=module']
        else:
            self.skipTest('requires QuickJS or Node')
        capture = json.loads(subprocess.check_output(js + [Path(__file__).with_name('fullboard.mjs')]))
        probe, *parts, release = map(bytes, capture['reports'])
        expected = b''.join(scale(i, (6*x, 23*y, 255-x-y, 255))
                            for i, (x, y) in enumerate(capture['positions']))
        self.assertEqual(Dual(verify_release()).exchange(probe), (b'', REPLY))
        self.assertEqual(self.usb.exchange(rgb(254)), (b'', REPLY))
        self.assertEqual(self.usb.exchange(probe), (probe[:8], REPLY))
        self.usb.exchange(parts[0])
        frozen = self.m.bus.peek(FRAME, 327)
        for part in parts[2:]:
            self.assertEqual(self.usb.exchange(part), (b'', REPLY))
        self.assertEqual(self.m.bus.peek(FRAME, 327), frozen)
        for i, part in enumerate(parts):
            self.assertEqual(self.usb.exchange(part), (part[:8] if i == 5 else b'', REPLY))
        self.usb.live.event(49, True)
        self.usb.live.event(49, False)
        self.assert_driver(expected)
        self.assertEqual(self.usb.exchange(release), (b'', REPLY))
        self.assertEqual(self.m.gp(TOKEN), 0)
        self.host.send(b'\x0c\x00')
        self.assertEqual(self.usb.exchange(probe), (b'', REPLY))
        self.m.set_gp(757, 0)
        self.tick()
        self.assertEqual(self.m.gp(TOKEN), 0)
