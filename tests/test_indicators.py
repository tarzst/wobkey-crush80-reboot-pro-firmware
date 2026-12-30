"""Check the actual GRB stream as well as the committed RGB frame."""
import itertools
import shutil
import unittest

from rc2emu.keyboard import KEYMAP
from rc2emu.coldstart import deliver_timer
from test_c8usb import Control, Dual, FRAME, GP, REPLY, TOKEN
from test_firmware import load_tool
from test_lamparray import fill
from test_lamp_fast import update
import indicators
import lamp_fast


def encode(frame):
    return bytes(0xf0 if c & (1 << bit) else 0xc0
                 for r, g, b in zip(*[iter(frame)]*3)
                 for c in (g, r, b) for bit in reversed(range(8)))


def c8(seq, channel):
    return bytes([13, seq, 1, 0]) + bytes([channel])*56 + b'C8\x03Z'


class IndicatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = indicators.verify()
        cls.old = lamp_fast.verify()

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_source_matches_release(self):
        image, _, elf = indicators.candidate()
        self.assertEqual(image, self.image)
        self.assertEqual(elf, indicators.OVERLAY.read_bytes())

    def setUp(self):
        self.usb = Dual(self.image)
        self.m = self.usb.m
        self.host = Control(self.m)
        for layer, pos, code in [(0, 90, 0x5221), (1, 85, 0x7f0f), (0, 49, 0x7f05)]:
            self.m.bus.poke(KEYMAP+256*layer+2*pos, code.to_bytes(2, 'big'))
        self.settings = self.m.bus.peek(GP+104, 64)

    def tearDown(self):
        self.assertEqual(self.m.bus.peek(GP+104, 64), self.settings)

    def press(self):
        self.usb.live.event(90, True)
        self.usb.live.event(85, True)
        self.assertEqual(self.m.gp(808) & 3, 3)

    def output(self, row=None, white=(), badge=None):
        m = self.m
        if m.gp(369):
            m.device.values[0x8014004e] = 64
            deliver_timer(m, 0x257c)
        self.assertEqual(m.gp(369), 0)
        m.set_gp(856, 20)
        before = m.bus.peek(FRAME, 327)
        self.usb.live.run(8)
        self.usb.live.finish_iteration()
        self.assertTrue(m.gp(369))
        self.assertTrue(m.gp(TOKEN))
        self.assertEqual(m.bus.peek(FRAME, 312), before[:312])
        expected = bytearray(before)
        for led in white:
            expected[led*3:led*3+3] = b'\xc0'*3
        if row is not None:
            expected[54:84] = row
        if badge is not None:
            expected[312:] = badge
        self.assertEqual(m.bus.peek(GP+5256, 109*24), encode(expected))

    def test_policy(self):
        tool = load_tool()
        new, prev = map(tool.reject_unsafe_image, (self.image, self.old))
        self.assertEqual(new, indicators.OUTPUT_SHA256)
        self.assertEqual(self.image[-4:][::-1].hex(), '4b26232d')
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[new]['from_crcs'], (0x89c29ded,))
        tool.validate_flash_transition(new, 0x89c29ded)
        tool.validate_flash_transition(prev, 0x4b26232d)
        for digest in tool.APPROVED_FLASH_IMAGES:
            if digest != prev:
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(digest, 0x4b26232d)

    def test_windows_live_then_static_and_uncommitted_frame(self):
        self.host.send(b'\x0c\0')
        self.press()
        self.m.set_gp(422, 0)
        for percent, rgb in [(0, '000000'), (20, 'c00000'), (63, 'c0c000'), (90, '00c000')]:
            self.m.set_gp(268, percent)
            self.host.send(fill(0, 108, (percent, 20, 250, 255)))
            self.output((bytes.fromhex(rgb)*(percent//10)).ljust(30, b'\0'))
        # A pending update to the entire row must not leak out on release.
        self.host.send(update(range(18, 28), [(0, 255, 0, 255)]*10, 0))
        self.usb.live.event(90, False)
        self.output(b'\0\xc0\0'*9 + bytes(3))
        self.usb.live.event(85, False)
        self.output()
        self.host.send(fill(0, 0, (0, 0, 0, 255)))
        self.assertEqual(self.m.bus.peek(FRAME+54, 30), b'\0\xbf\0'*10)
        self.output()

    def test_c8_press_and_release_inside_frames(self):
        self.m.set_gp(422, 2)
        for seq in range(6):
            self.usb.exchange(c8(seq, 30))
        for seq in range(6):
            p = c8(seq, 80+seq)
            self.assertEqual(self.usb.exchange(p), (p[:8] if seq == 5 else b'', REPLY))
            if seq == 1:
                self.press()
            if seq >= 1:
                self.output(b'\0\xc0\0'*10)
        self.usb.exchange(c8(16, 200))
        self.usb.live.event(85, False)
        self.usb.live.event(90, False)
        self.output()
        self.assertEqual(self.m.gp(TOKEN), 17)
        self.assertEqual(self.m.bus.peek(FRAME+54, 30), bytes([60, 61, 63])*10)
        for seq in range(1, 6):
            self.usb.exchange(c8(16+seq, 200))
        self.assertEqual(self.m.bus.peek(FRAME+54, 30), bytes([150])*30)
        self.output()

    def test_status_priority_and_release_without_host_refresh(self):
        # Win Lock is persistent. Releasing Fn flushes its pending OEM
        # config change, just as on v1.5.2. Observe only that journal call.
        saves = []

        def journal(m):
            address, size, ptr = m.cpu.x[11:14]
            saves.append((address, size, ptr, m.gp(125)))
            return size

        self.m.stub(0x2000e804, journal)
        self.host.send(b'\x0c\0')
        self.host.send(fill(0, 108, (0, 0, 255, 255)))
        self.usb.live.event(49, True)
        self.usb.live.event(49, False)
        self.output(white=[80])
        self.press()
        self.m.set_gp(422, 0)
        self.m.set_gp(268, 20)
        # OEM USB LED output bitmap: Caps Lock and Scroll Lock.
        self.m.set_gp(840, 6)
        self.m.set_gp(807, 24)
        self.m.set_gp(808, 0x33)
        self.m.set_gp(920, 0, 2)
        self.output(b'\xc0\0\0'*2+bytes(24), [15, 80], b'\x30'*15)
        self.usb.live.event(85, False)
        self.usb.live.event(90, False)
        self.m.set_gp(840, 0)
        self.m.set_gp(807, 0)
        self.output(white=[22, 80], badge=b'\0\0\x3f'*5)
        self.m.set_gp(808, 0x20)
        self.usb.live.event(49, True)
        self.usb.live.event(49, False)
        self.output()
        self.assertEqual(saves, [(0x83000, 64, GP+104, 255)])

    def test_stock_charge_wave_and_full_range(self):
        old = Dual(self.old).m
        old.bus.poke(GP, self.m.bus.peek(GP, 8080))
        for state, pin, percent in itertools.product(range(4), (0, 8), range(101)):
            for m in (old, self.m):
                m.device.readers[0x80140320] = lambda n: pin
                m.set_gp(808, 35)
                m.set_gp(268, percent)
                m.set_gp(422, state)
                m.set_gp(618, percent % 96)
                m.set_gp(871, 40)
                m.call(0x2000a104)
            self.assertEqual(old.bus.peek(GP, 7850), self.m.bus.peek(GP, 7850))

    def test_charging_uses_stock_wave(self):
        old = Dual(self.old).m
        self.host.send(b'\x0c\0')
        self.host.send(fill(0, 108, (23, 100, 245, 255)))
        self.press()
        for m in (old, self.m):
            m.set_gp(422, 1)
            m.set_gp(618, 0)
        old.set_gp(808, 35)
        for _ in range(4):
            old.set_gp(871, 40)
            old.call(0x2000a104)
            self.output(old.bus.peek(FRAME+54, 30))
        self.usb.live.event(85, False)
        self.usb.live.event(90, False)
        self.output()
