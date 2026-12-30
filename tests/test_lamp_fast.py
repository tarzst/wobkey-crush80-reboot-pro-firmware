"""Exercise the expanded HID feature via the actual eight-byte EP0 path."""
import random
import shutil
import struct
import unittest

from test_c8usb import Dual, Control, FRAME, GP, REPLY, VERSION
from test_firmware import load_tool
from test_fullboard import scale
from test_lamparray import Stall, fill, report_sizes
from rc2emu.coldstart import deliver_timer
import c8usb
import indicators
import lamp_fast
import lamp_purposes
import lamparray


def update(ids, colors, complete=1, capacity=22):
    unused = capacity - len(ids)
    return (struct.pack(f'<BBB{capacity}H', 10, len(ids), complete, *ids, *([65535]*unused))
            + b''.join(bytes(c) for c in colors) + b'\xff'*4*unused)


class FastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = lamp_fast.verify()
        cls.old = lamp_purposes.verify()

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_source_build_matches_release(self):
        image, _, elf = lamp_fast.candidate()
        self.assertEqual(image, self.image)
        self.assertEqual(elf, lamp_fast.OVERLAY.read_bytes())

    def setUp(self):
        self.usb = Dual(self.image)
        self.m = self.usb.m
        self.host = Control(self.m)
        self.settings = self.m.bus.peek(GP+104, 64)

    def tearDown(self):
        self.assertEqual(self.m.bus.peek(GP+104, 64), self.settings)

    def test_policy_and_identity(self):
        tool = load_tool()
        digest = tool.reject_unsafe_image(self.image)
        self.assertEqual(digest, lamp_fast.OUTPUT_SHA256)
        self.assertEqual(self.image[-4:][::-1].hex(), '89c29ded')
        self.assertEqual(self.image[:0x8bb4], self.old[:0x8bb4])
        self.assertEqual(self.image[0x1dca0:-4], self.old[0x1dca0:-4])
        rollback = tool.reject_unsafe_image(self.old)
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[digest]['from_crcs'], (0xd9059e31, 0x4b26232d))
        tool.validate_flash_transition(digest, 0xd9059e31)
        tool.validate_flash_transition(rollback, 0x89c29ded)
        for other in tool.APPROVED_FLASH_IMAGES:
            if other not in (rollback, indicators.OUTPUT_SHA256):
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(other, 0x89c29ded)
            with self.assertRaises(RuntimeError):
                tool.validate_flash_transition(other, 0x309c33fa)

    def test_descriptor_and_padded_features(self):
        old = Control(Dual(self.old).m)
        args = (0x80, 6, 0x200, 0, 123)
        config = bytearray(old.get(*args))
        config[107:109] = struct.pack('<H', 482)
        self.assertEqual(self.host.get(*args), config)
        for i in range(4):
            args = (0x81, 6, 0x2200, i, 512)
            expected = old.get(*args)
            if i == 3:
                expected = expected[:37] + lamparray.descriptor(22) + c8usb.COLLECTION
                self.assertEqual(len(expected), 482)
                self.assertIn(bytes.fromhex('09 03 09 55 25 16 75 08 95 02 b1 02'), expected)
                self.assertIn(bytes.fromhex('09 51 09 52 09 53 09 54') * 22, expected)
                self.assertEqual(report_sizes(expected), {7:23, 8:3, 9:29, 10:135, 11:10, 12:2})
            self.assertEqual(self.host.get(*args), expected)
        self.assertEqual(self.host.feature(7, 135), old.feature(7))
        for i in range(109):
            self.host.send(bytes([8, i, 0]).ljust(135, b'\xff'))
            self.assertEqual(self.host.feature(9, 135), old.feature(9))
        self.host.send(b'\x0c\0'.ljust(135, b'\0'))
        self.host.send(fill(0, 108, [0, 255, 0, 255]).ljust(135, b'\xff'))
        self.assertEqual(self.m.bus.peek(FRAME, 327), b'\0\xbf\0'*92+b'\0\x3f\0'*17)
        self.host.send(b'\x0c\x01'.ljust(135, b'\0'))
        self.assertEqual(self.m.gp(1498), 0)

    def test_atomic_frames_via_and_dma(self):
        self.assertFalse(any(self.m.bus.ram[1].valid[0x2800:0x2900]))
        self.m.bus.poke(0x82800, b'\x43'*256)
        self.host.send(b'\x0c\0')
        order = list(range(109))
        rng = random.Random(91)
        for frame in range(5):
            if frame:
                rng.shuffle(order)
            before = self.m.bus.peek(FRAME, 327)
            colors = [rng.randbytes(4) for _ in range(109)]
            expected = b''.join(scale(i, c) for i, c in enumerate(colors))
            for i in range(0, 109, 22):
                part = order[i:i+22]
                self.host.send(update(part, [colors[j] for j in part], int(i == 88)))
                self.assertEqual(self.usb.send(VERSION), REPLY)
                self.assertEqual(self.m.bus.peek(FRAME, 327), expected if i == 88 else before)
            self.usb.live.event(49, True)
            self.usb.live.event(49, False)
            if self.m.gp(369):
                self.m.device.values[0x8014004e] = 64
                deliver_timer(self.m, 0x257c)
                self.assertEqual(self.m.gp(369), 0)
            self.m.set_gp(856, 20)
            self.usb.live.run(12)
            self.usb.live.finish_iteration()
            grb = bytes(0xf0 if c & (1 << bit) else 0xc0
                        for r, g, b in zip(*[iter(expected)]*3)
                        for c in (g, r, b) for bit in reversed(range(8)))
            self.assertEqual(self.m.bus.peek(GP+5256, 109*24), grb)
            self.assertEqual(self.m.bus.peek(0x82800, 1), b'\x43')
            self.assertEqual(self.m.bus.peek(0x82888, 120), b'\x43'*120)

    def test_invalid_partial_and_out_of_order(self):
        self.host.send(b'\x0c\0')
        self.host.send(fill(0, 108, (0, 0, 0, 255)))
        for size in (0, 51, 127, 134, 136, 255, 65535):
            with self.assertRaises(Stall):
                self.host.setup(10, size)
        white = [b'\xff'*4]*22
        valid = update(range(22), white)
        for last in (0, 17, 20, 109, 65535):
            self.host.send(update([*range(21), last], white))
        self.host.send(update([28, 7, 100, 28], white[:4]))
        self.host.send(b'\x0a\x17'+valid[2:])
        self.host.send(update([], []))
        self.assertEqual(self.m.bus.peek(FRAME, 327), bytes(327))
        self.host.setup(10, 135)
        for pos in range(0, 128, 8):
            self.host.event(32, valid[pos:pos+8])
        start = bytes([15, 1, 255, 1, 255]).ljust(32, b'\0')
        self.assertEqual(self.usb.send(start), start)
        with self.assertRaises(Stall):
            self.host.event(32, valid[128:])
        self.assertEqual(self.m.bus.peek(FRAME, 327), bytes(327))
        self.host.send(valid)
        self.assertEqual(self.m.bus.peek(FRAME, 327), b'\xbf'*66 + bytes(261))

    def test_full_frame_ep0_cost(self):
        # Count executed instructions and OEM EP0 events, not wall-clock FPS.
        for image, slots in [(self.old, 8), (self.image, 22)]:
            host = Control(Dual(image).m)
            host.send(b'\x0c\0')
            counts = [0, 0]

            def count(cpu, pc, op):
                counts[0] += 1
                counts[1] += int(pc == 0x2000d664)

            host.m.cpu.trace = count
            for i in range(0, 109, slots):
                ids = range(i, min(i+slots, 109))
                host.send(update(ids, [(255,)*4]*len(ids), int(i+slots >= 109), slots))
            host.m.cpu.trace = None
            if slots == 8:
                baseline = counts
                self.assertEqual(counts[1], 126)
            else:
                self.assertEqual(counts[1], 95)
                self.assertLess(counts[0], baseline[0]*0.8)
