"""Inspect the actual HID Feature 9 data, then drive only the discovered lamps."""
import shutil
import struct
import unittest

from test_c8usb import Control, Dual, FRAME
from test_firmware import load_tool
from test_lamparray import multi
import fullboard
import lamp_purposes
import lamp_fast


def purposes(report):
    return int.from_bytes(report[19:23], 'little')


class PurposeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = lamp_purposes.verify()

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_source_build_matches_release(self):
        image, _, elf = lamp_purposes.candidate()
        self.assertEqual(image, self.image)
        self.assertEqual(elf, lamp_purposes.OVERLAY.read_bytes())

    def test_policy(self):
        tool = load_tool()
        release = tool.reject_unsafe_image(fullboard.verify())
        digest = tool.reject_unsafe_image(self.image)
        self.assertEqual(digest, lamp_purposes.OUTPUT_SHA256)
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[digest]['from_crcs'], (0xfd280b1b, 0x89c29ded))
        tool.validate_flash_transition(digest, 0xfd280b1b)
        tool.validate_flash_transition(release, 0xd9059e31)
        for other in tool.APPROVED_FLASH_IMAGES:
            if other not in (release, lamp_fast.OUTPUT_SHA256):
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(other, 0xd9059e31)

    def test_attributes_sequential_and_random_access(self):
        old = Control(Dual(fullboard.verify()).m)
        new = Control(Dual(self.image).m)
        self.assertEqual(new.feature(7), old.feature(7))
        for i in range(109):
            ref, data = old.feature(9), new.feature(9)
            mask = 1 if i < 92 else 3 if i < 104 else 5
            self.assertEqual(data, ref[:19] + struct.pack('<I', mask) + ref[23:])
        for i in (104, 103, 92, 91, 108, 109, 65535, 0):
            new.send(struct.pack('<BH', 8, i))
            report = new.feature(9, 29)
            j = i if i < 109 else 0
            self.assertEqual((report[1], purposes(report)),
                             (j, 1 if j < 92 else 3 if j < 104 else 5))

    def test_color_zones_using_only_flags(self):
        usb = Dual(self.image)
        host = Control(usb.m)
        reports = [host.feature(9) for _ in range(109)]
        host.send(b'\x0c\x00')
        for bit, group, channel in [(1, range(109), 2), (2, range(92, 104), 1), (4, range(104, 109), 0)]:
            ids = [r[1] for r in reports if purposes(r) & bit]
            self.assertEqual(ids, list(group))
            color = bytearray((0, 0, 0, 255))
            color[channel] = 255
            expected = bytearray(usb.m.bus.peek(FRAME, 327))
            for i in ids:
                expected[i*3:i*3+3] = bytes(c*(3 if i < 92 else 1)//4 for c in color[:3])
            for k in range(0, len(ids), 8):
                part = ids[k:k+8]
                host.send(multi(part, [color]*len(part), int(k+8 >= len(ids))))
            self.assertEqual(usb.m.bus.peek(FRAME, 327), expected)
        host.send(b'\x0c\x01')
