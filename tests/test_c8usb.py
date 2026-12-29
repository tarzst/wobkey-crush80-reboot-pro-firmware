"""VIA and SignalRGB on independent HID collections, including simultaneous OUT."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import unittest

from test_lamparray import Control, FRAME, GP, Machine, TOKEN, Wired, fill, packet, pixel
from c8usb import COLLECTION, OUTPUT_SHA256, SLOTS, candidate, verify as verify_release
from lamparray import OUTPUT_SHA256 as PREVIOUS, verify
from fullboard import OUTPUT_SHA256 as FULL_BOARD
from test_firmware import load_tool

VERSION = b'\x01' + bytes(31)
REPLY = b'\x01\x00\x0b' + bytes(29)


def rgb(cmd, value=0):
    return bytes([13, cmd]) + b'C8' + bytes(4) + bytes([value])*46 + bytes(6) + b'C8\x02Z'


class Dual(Wired):
    def __init__(self, image):
        super().__init__(image)
        self.c8 = bytearray()
        d = self.m.device
        d.readers[0x80100839] = lambda n: (64 if self.out else 0) | (32 if self.c8 else 0)
        d.readers[0x80100815] = lambda n: len(self.c8)
        d.readers[0x8010081d] = lambda n: self.c8.pop(0)

    def exchange(self, report, via=VERSION, busy=False):
        self.m.device.values[0x80100823] = int(busy)
        self.c8.extend(report)
        result = self.send(via)
        if self.c8:
            raise AssertionError('unconsumed EP5 packet')
        return self.fifo(3), result


class IndependentHIDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = verify_release()
        cls.previous = verify()

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_source_build_matches_release(self):
        self.assertEqual(candidate()[0], self.image)

    def test_placement_upgrade_and_rollback(self):
        tool = load_tool()
        allowed = set()
        for a, b in SLOTS.values():
            self.assertFalse(allowed.intersection(range(a, b)))
            allowed.update(range(a, b))
        for i, (old, new) in enumerate(zip(self.previous[:-4], self.image[:-4])):
            if old != new:
                self.assertIn(i, allowed)
        self.assertEqual(tool.reject_unsafe_image(self.image), OUTPUT_SHA256)
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[OUTPUT_SHA256]['from_crcs'],
                         (0x0f7ea785, 0xfd280b1b))
        tool.validate_flash_transition(OUTPUT_SHA256, 0x0f7ea785)
        tool.validate_flash_transition(PREVIOUS, 0x29740187)
        for digest in tool.APPROVED_FLASH_IMAGES:
            if digest not in (PREVIOUS, FULL_BOARD):
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(digest, 0x29740187)

    def test_descriptor_is_append_only(self):
        old, new = [Control(Machine(img)) for img in (self.previous, self.image)]
        args = (0x80, 6, 0x200, 0, 123)
        expected = bytearray(old.get(*args))
        expected[107:109] = (341 + len(COLLECTION)).to_bytes(2, 'little')
        self.assertEqual(new.get(*args), expected)
        for iface in range(4):
            req = (0x81, 6, 0x2200, iface, 512)
            self.assertEqual(new.get(*req), old.get(*req) + (COLLECTION if iface == 3 else b''))
        self.assertEqual(old.feature(7), new.feature(7))
        for _ in range(92):
            self.assertEqual(old.feature(9), new.feature(9))

    def test_reported_via_failure_and_handshake(self):
        # The old build put exactly this 0x4b frame reply into the VIA FIFO.
        legacy = Wired(self.previous)
        current = Dual(self.image)
        last = packet(0x4b, bytes([100, 100, 31]) + bytes([30, 30, 31])*6 + bytes([30, 30]))
        for cmd in range(0x40, 0x4b):
            self.assertEqual(legacy.send(packet(cmd)), b'')
            self.assertEqual(current.send(packet(cmd)), b'')
        self.assertEqual(legacy.send(last), b'\xf4' + last[1:])
        for p in [last, packet(254), packet(255)]:
            self.assertEqual(current.send(p), b'')
        self.assertEqual(current.send(VERSION), REPLY)
        self.assertEqual(current.m.gp(812) & 8, 0)
        for mode in (0, 1, 2):
            m = current.m
            m.set_gp(339, mode)
            m.set_gp(812, 0x41)
            m.bus.poke(GP+932, VERSION)
            m.call(0x20012c28, GP+932)
            self.assertEqual(m.gp(812), 0x41 if mode == 2 else 0x49)
            self.assertEqual(m.bus.peek(GP+932, 32), REPLY)

    def test_plugin_frames_and_via_in_same_poll(self):
        if shutil.which('qjs'):
            js = ['qjs', '-m']
        elif shutil.which('node'):
            js = ['node', '--experimental-default-type=module']
        else:
            self.skipTest('requires QuickJS or Node')
        capture = json.loads(subprocess.check_output(js + [Path(__file__).with_name('c8usb.mjs')]))
        usb = Dual(self.image)
        m = usb.m
        config = m.bus.peek(GP+104, 64)
        for i, report in enumerate(map(bytes, capture['reports'])):
            ack = report[:8] if i in (0, 6, 12) else b''
            self.assertEqual(usb.exchange(report), (ack, REPLY))
            self.assertEqual(m.gp(812) & 8, 0)
            if i in (6, 12):
                phase = i//6-1
                expected = b''.join(bytes([x*7*3//4, y*23*3//4, phase*127*3//4])
                                    for x, y in capture['positions'])
                self.assertEqual(m.bus.peek(FRAME, 276), expected)
        self.assertEqual(m.gp(TOKEN), 0)
        self.assertEqual(m.bus.peek(GP+104, 64), config)

    def test_keymap_and_macro_reads_under_load(self):
        usb = Dual(self.image)
        m = usb.m
        m.set_gp(133, 1)
        banks = bytes((i*17 + i//256) & 255 for i in range(1536))
        for i in range(4):
            m.set_gp(380 + 2*i, 0, 2)
        m.set_gp(396, 0, 2)

        def flash(mm):
            addr, n, dest = mm.cpu.x[10:13]
            if addr >= 0x89000:
                offset = 1024 + addr - 0x89000
            else:
                layer, pos = divmod(addr-0x84000, 4096)
                offset = layer*256 + pos
            mm.bus.poke(dest, banks[offset:offset+n])
            return 0

        m.stub(0x2000d510, flash)
        packets = 0
        for command, start, length in ((18, 0, 1024), (14, 1024, 512)):
            for i in range(0, length, 28):
                n = min(length-i, 28)
                req = struct.pack('>BHB', command, i, n)
                frag = rgb((packets//6 % 16)*16 + packets%6, packets)
                a, b = usb.exchange(frag, req.ljust(32, b'\0'))
                self.assertEqual(a, frag[:8] if packets%6 == 5 else b'')
                self.assertEqual(b, (req + banks[start+i:start+i+n]).ljust(32, b'\0'))
                packets += 1

        # Change the last key on layer 0 and the first on layer 1. Each
        # modified layer gets exactly one new slot, even if the host retries.
        writes = {}

        def program(mm):
            addr, n, buf = mm.cpu.x[10:13]
            self.assertNotIn(addr, writes)
            self.assertEqual(n, 256)
            writes[addr] = mm.bus.peek(buf, n)
            return 0

        m.stub(0x2000d58c, program)
        req = bytes([19, 0, 254, 4, 0, 5, 0, 6]).ljust(32, b'\0')
        for _ in range(2):
            self.assertEqual(usb.exchange(rgb(254), req), (rgb(254)[:8], req))
        self.assertEqual(set(writes), {0x84100, 0x85100})
        self.assertEqual(writes[0x84100][-2:] + writes[0x85100][:2], req[4:8])

    def test_loss_busy_and_windows_priority(self):
        usb = Dual(self.image)
        m, ep = usb.m, Control(usb.m)
        self.assertEqual(usb.exchange(rgb(254), busy=True), (b'', REPLY))
        self.assertEqual(usb.exchange(rgb(254), b''), (rgb(254)[:8], b''))
        for invalid in [rgb(254)[:-1], rgb(254)[:-4]+bytes(4), rgb(6), b'\x0e'+rgb(254)[1:]]:
            self.assertEqual(usb.exchange(invalid), (b'', REPLY))
        before = m.bus.peek(FRAME, 276)
        for i in [0, 1, 3, 4, 5]:
            self.assertEqual(usb.exchange(rgb(i, 127)), (b'', REPLY))
        self.assertEqual(m.bus.peek(FRAME, 276), before)
        ep.send(b'\x0c\x00')
        color = (40, 25, 255, 230)
        ep.send(fill(0, 91, color))
        for i in (254, *range(6), 255):
            self.assertEqual(usb.exchange(rgb(i)), (b'', REPLY))
        self.assertEqual(m.bus.peek(FRAME, 276), pixel(color)*92)
        ep.send(b'\x0c\x01')
        for i in range(6):
            report = rgb(i, 100)
            self.assertEqual(usb.exchange(report), (report[:8] if i == 5 else b'', REPLY))
        self.assertEqual(m.bus.peek(FRAME, 276), bytes([75])*276)
        m.set_gp(757, 0)
        usb.live.run(3)
        usb.live.finish_iteration()
        self.assertEqual(m.gp(TOKEN), 0)
