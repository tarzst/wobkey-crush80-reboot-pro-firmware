"""Exercise the experimental overlay without a USB device or flasher."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from build_perkey import BASE, DIGEST, IMAGE, OUTPUT_SHA256, OVERLAY, PALETTE, SLOTS, assemble, build, verify
from lamparray import OUTPUT_SHA256 as LAMPARRAY
from rc2emu.coldstart import Live
from rc2emu.keyboard import USB_ENDPOINT_WRITE
from rc2emu.machine import GP, Machine
from test_firmware import load_tool

FRAME = GP + 4928
TOKEN = 1498
STAMP = 1500
TRAILER = b'\0\0C8\x01Z'
PROBE = 0xfe
RELEASE = 0xff


def packet(command, payload=bytes(23)):
    return bytes([0xf3, 0x80, command]) + payload + TRAILER


def ack(report):
    return b'\xf4' + report[1:]


def configure(m):
    m.set_gp(757, 1)
    m.set_gp(808, 32)
    m.set_gp(807, 0)
    m.set_gp(339, 2)


class Wired:
    """Inject EP6 OUT packets; observe real EP4 IN writes and LED driver data."""
    def __init__(self, image):
        self.live = Live(image, keymap=[[4] * 128 for _ in range(4)])
        self.live.run(350)
        self.live.finish_iteration()
        m = self.m = self.live.m
        configure(m)
        self.out = bytearray()
        del m.cpu.hooks[USB_ENDPOINT_WRITE]
        m.device.values[0x8010080b] = 1
        m.device.readers[0x80100839] = lambda n: 64 if self.out else 0
        m.device.readers[0x80100816] = lambda n: len(self.out)
        m.device.readers[0x8010081e] = lambda n: self.out.pop(0)
        m.device.readers[0x80140320] = m.device.readers[0x80140310] = lambda n: 8

        def unexpected_save(m):
            raise AssertionError('unexpected flash write')

        for address in (0x2000e804, 0x20008ce0, 0x20008d44):
            m.stub(address, unexpected_save)

    def send(self, report, busy=False):
        m = self.m
        m.device.log.clear()
        m.device.values[0x80100824] = int(busy)
        self.out.extend(report)
        self.live.run(1)
        self.live.finish_iteration()
        if self.out:
            raise AssertionError('unconsumed OUT packet')
        return self.fifo(4)

    def fifo(self, endpoint):
        return bytes(v for rw, _, a, _, v in self.m.device.log
                     if rw == 'w' and a == 0x80100818 + endpoint)


class PerKeyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = BASE.read_bytes()
        cls.image = verify()

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_preview_build_matches_installed_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build(Path(tmp)), self.image)

    def test_exact_preview_and_rollback(self):
        tool = load_tool()
        for path, digest, source in ((IMAGE, OUTPUT_SHA256, 0x94381247), (BASE, DIGEST, 0xac97b4fa)):
            data = tool.load_image(path)
            self.assertEqual(tool.reject_unsafe_image(data), digest)
            tool.validate_flash_transition(digest, source)
            self.assertEqual(len(list(tool.packets(data))), 2595)
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[OUTPUT_SHA256]['from_crcs'],
                         (0x94381247, 0x0f7ea785))
        for digest in tool.APPROVED_FLASH_IMAGES:
            if digest not in (DIGEST, LAMPARRAY):
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(digest, 0xac97b4fa)
        with self.assertRaises(RuntimeError):
            tool.validate_flash_transition(OUTPUT_SHA256, 0xca2d85dc)
        with self.assertRaises(ValueError):
            assemble(self.image, OVERLAY.read_bytes())
        altered = bytearray(self.image)
        altered[PALETTE] ^= 1
        with self.assertRaises(ValueError):
            tool.reject_unsafe_image(altered)

    def test_patch_boundaries_and_palette_readers(self):
        allowed = set(range(PALETTE, PALETTE + 768))
        for start, end in SLOTS.values():
            allowed.update(range(start, end))
        self.assertEqual(len(self.image), len(self.base))
        self.assertFalse([i for i in range(len(self.base) - 4)
                          if self.image[i] != self.base[i] and i not in allowed])
        old, new = Machine(self.base), Machine(self.image)
        for m in (old, new):
            m.cpu.x[3] = GP
        for hue in range(256):
            for m in (old, new):
                m.bus.poke(GP + 932, bytes([7, 3, 4, hue, 255]))
                m.call(0x20012c28, GP + 932)
            start = PALETTE + 3 * hue
            self.assertEqual(new.bus.peek(GP + 110, 3), self.base[start:start+3])
            self.assertEqual(old.bus.peek(GP + 104, 64), new.bus.peek(GP + 104, 64))
        for start in (0, 92, 184):
            for m in (old, new):
                m.set_gp(106, 9)
                m.set_gp(109, 1)
                m.set_gp(134, 0)
                m.bus.poke(GP + 3396, bytes(i % 256 for i in range(start, start+92)))
                m.bus.poke(GP + 3524, b'\xff' * 92)
                m.call(0x20009370)
            self.assertEqual(old.bus.peek(FRAME, 276), new.bus.peek(FRAME, 276))

    def test_stock_and_timeout_match_original_effects(self):
        def render(image, effect, interrupted=False):
            m = Machine(image)
            m.cpu.x[3] = GP
            configure(m)
            m.set_gp(929, 8)
            m.set_gp(105, effect)
            m.set_gp(106, 9)
            m.set_gp(109, 1)
            if interrupted:
                m.set_gp(TOKEN, 8)
                m.set_gp(STAMP, m.ticks() - (1 << 24), 4)  # timer wrap
                for offset in (3268, 3396, 3524):
                    m.bus.poke(GP + offset, b'\xfe' * 92)
                m.bus.poke(FRAME, b'\x79' * 276)
            else:
                m.call(0x2000cd88)
            frames = []
            for _ in range(4):
                m.set_gp(871, 40)
                m.call(0x2000a104)
                frames.append(m.bus.peek(FRAME, 276))
            self.assertEqual(m.gp(TOKEN), 0)
            return frames

        for effect in range(19):
            with self.subTest(effect=effect):
                expected = render(self.base, effect)
                self.assertEqual(render(self.image, effect), expected)
                self.assertEqual(render(self.image, effect, True), expected)

    def test_fragment_loss_keys_and_recovery(self):
        usb = Wired(self.image)
        m = usb.m
        m.set_gp(105, 7)    # reactive effect
        m.set_gp(133, 1)    # low latency
        config = m.bus.peek(GP + 104, 64)
        self.assertEqual(usb.send(packet(PROBE)), ack(packet(PROBE)))
        self.assertEqual(usb.send(packet(PROBE), busy=True), b'')
        self.assertNotEqual(usb.send(packet(0)[:-1]), ack(packet(0)))
        self.assertEqual(m.gp(TOKEN), 0)
        for command in (0x4c, 0x0f, 0xb1, 0xfb):
            self.assertEqual(usb.send(packet(command)), b'')
        self.assertEqual(m.gp(TOKEN), 0)
        self.assertEqual(usb.send(packet(0x20)), b'')
        old_frame = m.bus.peek(FRAME, 276)
        first_stamp = m.gp(STAMP, 4)
        for command in (0x21, 0x21, 0x32, *range(0x23, 0x2c)):
            self.assertEqual(usb.send(packet(command)), b'')
        self.assertEqual(m.gp(TOKEN), 0x22)
        self.assertEqual(m.gp(STAMP, 4), first_stamp)
        self.assertEqual(m.bus.peek(FRAME, 276), old_frame)
        for i in range(12):
            report = packet(0xf0 + i, bytes([i + 1]) * 23)
            self.assertEqual(usb.send(report), ack(report) if i == 11 else b'')
            if i < 11:
                self.assertEqual(m.bus.peek(FRAME, 276), old_frame)
            if i in (4, 9):
                m.device.values[0x80100821] = 0
                usb.live.event(49, i == 4)
                self.assertEqual(usb.fifo(1), bytes([0, 0, 4 if i == 4 else 0]) + bytes(5))
        self.assertEqual(m.bus.peek(FRAME, 276),
                         b''.join(bytes([i * 3 // 4]) * 23 for i in range(1, 13)))
        self.assertEqual(usb.send(bytes([8, 3, 2]).ljust(32, b'\0'))[:4], bytes([8, 3, 2, 7]))
        self.assertEqual(m.bus.peek(GP + 104, 64), config)
        self.assertEqual(m.gp(805) & 0x21, 0)
        m.set_gp(757, 0)
        usb.live.run(2)
        usb.live.finish_iteration()
        self.assertEqual(m.gp(TOKEN), 0)

    def test_reinitialization_and_transport_gates(self):
        usb = Wired(self.image)
        m = usb.m
        for i in range(6):
            usb.send(packet(i, b'\xfd' * 23))
        self.assertEqual(m.gp(TOKEN), 6)
        # A manual effect change owns the banks again. A late fragment
        # must not write into the newly seeded FLOWERS_OPEN phase table.
        change = bytes([7, 3, 2, 11]).ljust(32, b'\0')
        self.assertEqual(usb.send(change), change)
        self.assertEqual((m.gp(TOKEN), m.gp(105)), (0, 11))
        self.assertEqual(usb.send(packet(6)), b'')
        self.assertEqual(m.gp(TOKEN), 0)
        for mode, ready, configured, expected in (
                (0, 8, 1, 0), (1, 8, 1, 0), (2, 7, 1, 0),
                (2, 8, 0, 0), (2, 8, 1, 1)):
            m.set_gp(339, mode)
            m.set_gp(929, ready)
            m.set_gp(757, configured)
            usb.out.extend(packet(0))
            m.call(0x2000d664)
            self.assertFalse(usb.out)
            self.assertEqual(m.gp(TOKEN), expected)
        # Runtime cm_init must not expose partially assembled frame data to
        # reactive key events. Before READY it clears the entire workspace.
        for ready, expected in ((8, 1), (7, 0)):
            m.set_gp(929, ready)
            m.call(0x20013914)
            self.assertEqual(m.gp(TOKEN), expected)

    def test_plugin_to_led_driver(self):
        if shutil.which('qjs'):
            js = ['qjs', '-m']
        elif shutil.which('node'):
            js = ['node', '--experimental-default-type=module']
        else:
            self.skipTest('requires QuickJS or recent Node')
        capture = json.loads(subprocess.check_output(js + [ROOT / 'tests/signalrgb.mjs']))
        reports = list(map(bytes, capture['reports']))
        self.assertEqual(reports[0], packet(PROBE))
        self.assertNotEqual(Wired(self.base).send(reports[0]), ack(reports[0]))
        usb = Wired(self.image)
        m = usb.m
        config = m.bus.peek(GP + 104, 64)
        self.assertEqual(usb.send(reports[0]), ack(reports[0]))
        for phase in range(2):
            for i in range(12):
                report = reports[1 + phase * 12 + i]
                self.assertEqual(usb.send(report), ack(report) if i == 11 else b'')
            rgb = [(x * 7 * 3 // 4, y * 23 * 3 // 4, phase * 127 * 3 // 4)
                   for x, y in capture['positions']]
            self.assertEqual(m.bus.peek(FRAME, 276), b''.join(map(bytes, rgb)))
            # Simulate completion of the previous LED transfer and verify
            # the OEM driver expanded the new colors MSB-first in GRB order.
            m.set_gp(369, 0)
            m.set_gp(856, 20)
            usb.live.run(2)
            usb.live.finish_iteration()
            symbols = bytes(0xf0 if c & (1 << bit) else 0xc0
                            for r, g, b in rgb for c in (g, r, b) for bit in reversed(range(8)))
            self.assertEqual(m.bus.peek(GP + 5256, len(symbols)), symbols)
        self.assertEqual(reports[-1], packet(RELEASE))
        self.assertEqual(usb.send(reports[-1]), b'')
        self.assertEqual(m.gp(TOKEN), 0)
        self.assertEqual(m.bus.peek(GP + 104, 64), config)
