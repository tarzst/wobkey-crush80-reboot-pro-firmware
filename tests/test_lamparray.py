"""Exercise v1.4.0 via the OEM EP0 SETUP/DATA/STATUS loop."""
import shutil
import struct
import unittest
import zlib

from test_perkey import FRAME, PROBE, RELEASE, STAMP, TOKEN, Wired, ack, configure, packet
from build_perkey import OUTPUT_SHA256 as PREVIEW, verify
from lamparray import ART, OUTPUT_SHA256, candidate, descriptor, verify as verify_release
from c8usb import OUTPUT_SHA256 as C8_USB
from test_firmware import load_tool
from rc2emu.coldstart import Live
from rc2emu.machine import GP, Machine


class Stall(Exception):
    pass


class Control:
    def __init__(self, machine):
        self.m = machine

    def event(self, phase, data=b''):
        m = self.m
        fifo = bytearray(data)
        m.device.readers[0x80100801] = lambda n: fifo.pop(0)
        m.device.values[0x80100803] = phase
        m.device.log.clear()
        # Call between main iterations, preserving the Live CPU for EP6 and keys.
        c = m.cpu
        saved = (list(c.x), c.pc, dict(c.csr), c.steps)
        m.call(0x2000d664)
        assert c.csr[0x300] & 8 == saved[2][0x300] & 8
        c.x[:], c.pc, c.csr, c.steps = saved
        m.device.values[0x80100803] = 0
        if m.device.values[0x80100802] == 2:
            raise Stall()
        assert not fifo
        assert m.device.values[0x80100802] == (4 if phase == 64 else 1)
        result = bytes(v for rw, _, a, _, v in m.device.log if rw == 'w' and a == 0x80100801)
        assert len(result) <= 8
        return result

    def get(self, kind, request, value, interface, length):
        chunk = self.event(16, struct.pack('<BBHHH', kind, request, value, interface, length))
        result = bytearray(chunk)
        while len(chunk) == 8 and len(result) < length:
            chunk = self.event(32)
            result.extend(chunk)
        self.event(64)
        return bytes(result)

    def feature(self, number, length=51):
        return self.get(0xa1, 1, 0x300 + number, 3, length)

    def setup(self, number, length):
        self.event(16, struct.pack('<BBHHH', 0x21, 9, 0x300 + number, 3, length))

    def send(self, report):
        self.setup(report[0], len(report))
        for pos in range(0, len(report), 8):
            self.event(32, report[pos:pos+8])
        self.event(64)


def fill(first, last, color, complete=1):
    return struct.pack('<BBHH4B', 11, complete, first, last, *color)


def multi(ids, colors, complete=1):
    # Invalid IDs in unused slots must be ignored.
    return (struct.pack('<BBB8H', 10, len(ids), complete, *ids, *([65535] * (8-len(ids)))) +
            b''.join(map(bytes, colors)).ljust(32, b'\xff'))


def pixel(color):
    return bytes(value * color[3] // 340 for value in color[:3])


def report_sizes(data):
    """Parse short HID items and count bytes per Feature report including ID."""
    sizes = {}
    i = bits = count = number = 0
    while i < len(data):
        tag = data[i]
        n = (0, 1, 2, 4)[tag & 3]
        value = int.from_bytes(data[i+1:i+1+n], 'little')
        i += n + 1
        if tag == 0x85:
            number = value
        elif tag == 0x75:
            bits = value
        elif tag == 0x95:
            count = value
        elif tag == 0xb1:
            sizes[number] = sizes.get(number, 1) + bits * count // 8
    return sizes


class LampArrayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = verify_release()

    @unittest.skipUnless(shutil.which('riscv64-unknown-elf-gcc'), 'requires RISC-V GCC')
    def test_source_matches_installed_image(self):
        self.assertEqual(candidate()[0], self.image)

    def test_keyboard_artwork(self):
        png = ART.read_bytes()
        self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack_from('>IIBB', png, 16), (1024, 1024, 8, 6))

    def setUp(self):
        self.m = Machine(self.image)
        configure(self.m)
        self.m.set_gp(929, 8)
        self.ep = Control(self.m)

    def test_exact_upgrade_and_rollback(self):
        tool = load_tool()
        self.assertEqual(tool.reject_unsafe_image(self.image), OUTPUT_SHA256)
        self.assertEqual(tool.APPROVED_FLASH_IMAGES[OUTPUT_SHA256]['from_crcs'], (0xac97b4fa, 0x29740187))
        tool.validate_flash_transition(OUTPUT_SHA256, 0xac97b4fa)
        tool.validate_flash_transition(tool.reject_unsafe_image(verify()), 0x0f7ea785)
        for digest in tool.APPROVED_FLASH_IMAGES:
            if digest not in (PREVIEW, C8_USB):
                with self.assertRaises(RuntimeError):
                    tool.validate_flash_transition(digest, 0x0f7ea785)
        altered = bytearray(self.image)
        altered[0x1ba1c] ^= 1
        altered[-4:] = struct.pack('<I', ~zlib.crc32(altered[:-4]) & 0xffffffff)
        with self.assertRaises(ValueError):
            tool.reject_unsafe_image(altered)

    def test_enumeration_and_existing_interfaces(self):
        base = verify()
        self.assertEqual(zlib.crc32(self.image), 0xffffffff)
        self.assertEqual(self.image[:0x8bb4], base[:0x8bb4])
        self.assertEqual(self.image[0x1dca0:-4], base[0x1dca0:-4])
        host = self.ep
        old = Control(Machine(base))
        config = bytearray(old.get(0x80, 6, 0x200, 0, 123))
        self.assertEqual(len(config), 123)
        self.assertEqual(config[107:109], b'\x25\x00')
        config[107:109] = struct.pack('<H', 37 + len(descriptor()))
        for size in (9, 123):
            self.assertEqual(host.get(0x80, 6, 0x200, 0, size), config[:size])
        for interface, offset in enumerate((18, 43, 75, 100)):
            self.assertEqual(host.get(0x81, 6, 0x2100, interface, 9), config[offset:offset+9])
            args = (0x81, 6, 0x2200, interface)
            expected = old.get(*args, 512)
            if interface == 3:
                self.assertEqual(len(expected), 37)
                expected += descriptor()
            self.assertEqual(host.get(*args, len(expected)), expected)
        ota = (0xa1, 1, 0x305, 2, 8)
        self.assertEqual(host.get(*ota), old.get(*ota))
        self.assertEqual(report_sizes(descriptor()), {7: 23, 8: 3, 9: 29, 10: 51, 11: 10, 12: 2})

    def test_attributes_and_cursor_wrap(self):
        attrs = self.ep.feature(7)
        self.assertEqual(self.ep.feature(7, 6), attrs[:6])
        self.assertEqual(struct.unpack('<BH5I', attrs), (7, 92, 361950, 114300, 25000, 1, 33333))
        for i in range(93):
            info = struct.unpack('<BH5I6B', self.ep.feature(9))
            self.assertEqual(info[:2], (9, i % 92))
            self.assertTrue(0 < info[2] < 361950 and 0 < info[3] < 114300)
            self.assertEqual(info[4:-1], (0, 33333, 1, 255, 255, 255, 255, 1))
        for i, code in [(53, 4), (91, 79), (92, 41), (65535, 41)]:
            self.ep.send(struct.pack('<BH', 8, i))
            attr = self.ep.feature(9)
            self.assertEqual((attr[1], attr[-1]), (i if i < 92 else 0, code))

    def test_padded_feature_reports_and_transport_gates(self):
        m, host = self.m, self.ep
        for mode in range(3):
            for configured in (0, 1):
                for ready in (7, 8):
                    m.set_gp(339, mode)
                    m.set_gp(757, configured)
                    m.set_gp(929, ready)
                    if (mode, configured, ready) == (2, 1, 8):
                        continue
                    with self.assertRaises(Stall):
                        host.send(b'\x0c\x00')
                    self.assertEqual(m.gp(TOKEN), 0)
        host.send(b'\x08\x35\x00'.ljust(51, b'\x00'))
        self.assertEqual(host.feature(9)[1], 53)
        host.send(b'\x0c\x00'.ljust(51, b'\x00'))
        self.assertEqual(m.gp(TOKEN), 253)
        color = (55, 90, 255, 255)
        host.send(fill(0, 91, color).ljust(51, b'\x00'))
        self.assertEqual(m.bus.peek(FRAME, 276), pixel(color) * 92)
        for size in (0, 1, 3, 50, 52, 0xffff):
            with self.assertRaises(Stall):
                host.setup(12, size)
        host.send(b'\x0c\x01'.ljust(51, b'\x00'))
        self.assertEqual(m.gp(TOKEN), 0)

    def test_control_does_not_route_to_vendor_out_or_touch_ota(self):
        usb = Wired(self.image)
        m, host = usb.m, Control(usb.m)
        # OEM interrupt OUT report 4 uses a separate 64-byte buffer. No
        # feature traffic should be dispatched to this vendor channel.
        vendor = GP + 0xe44
        before = m.bus.peek(vendor, 64)
        m.device.readers[0x8010081d] = lambda n: self.fail('unexpected EP5 read')
        m.stub(0x2001b7d0, lambda _: self.fail('unexpected vendor OUT dispatch'))
        expected = host.get(0x81, 6, 0x2200, 2, 193)
        self.assertEqual(expected, verify()[0x1c99c:0x1c99c+193])
        host.send(b'\x0c\x00')
        for i in range(92):
            self.assertEqual(host.feature(9)[1], i)
        host.send(fill(0, 91, (120, 80, 40, 255)))
        self.assertEqual(m.bus.peek(vendor, 64), before)
        self.assertEqual(host.get(0xa1, 1, 0x305, 2, 8), bytes.fromhex('0458000000000800'))
        self.assertEqual(host.get(0x81, 6, 0x2200, 2, 193), expected)
        self.assertEqual(m.gp(339), 2)

    def test_batch_partial_updates_intensity_and_bad_reports(self):
        initial = bytes([70, 30, 90]) * 92
        self.m.bus.poke(FRAME, initial)
        def frame():
            return self.m.bus.peek(FRAME, 276)

        self.ep.send(b'\x0c\x00')
        self.ep.send(fill(1, 1, (255, 120, 0, 255)))
        self.assertEqual(frame(), initial[:3] + bytes([191, 90, 0]) + initial[6:])
        colors = [(i, 255-i, 190, i*2) for i in range(92)]
        old = frame()
        for i in range(0, 92, 8):
            self.assertEqual(frame(), old)
            ids = list(range(i, min(i+8, 92)))[::-1]
            self.ep.send(multi(ids, [colors[j] for j in ids], int(i == 88)))
        expected = b''.join(map(pixel, colors))
        self.assertEqual(frame(), expected)
        red = (255, 0, 0, 255)
        for report in (multi([1, 1], [red, red]), multi([3, 92], [red, red]),
                       fill(8, 3, red), fill(0, 256, red), fill(0, 1, red, 2),
                       bytes([10, 9, 1]) + bytes(48)):
            self.ep.send(report)
        self.ep.send(fill(91, 91, (255, 255, 255, 0)))
        self.assertEqual(frame(), expected[:-3] + bytes(3))
        with self.assertRaises(Stall):
            self.ep.send(b'\x0a\x01')
        with self.assertRaises(Stall):
            self.ep.setup(12, 2)
            self.ep.event(32, b'\x07\x01')
        self.assertEqual(self.m.gp(TOKEN), 253)

    def test_live_handoff_and_disconnect(self):
        usb = Wired(self.image)
        m, host = usb.m, Control(usb.m)
        config = m.bus.peek(GP + 104, 64)
        self.assertEqual(usb.send(packet(PROBE)), ack(packet(PROBE)))
        usb.send(packet(0))
        host.send(b'\x0c\x00')
        color = (255, 0, 110, 255)
        host.send(fill(0, 91, color))
        m.set_gp(STAMP, m.ticks() - (1 << 25), 4)
        for report in (packet(PROBE), packet(0), packet(RELEASE)):
            self.assertEqual(usb.send(report), b'')
        usb.live.event(49, True)
        self.assertEqual(usb.fifo(1)[-8:], bytes([0, 0, 4]) + bytes(5))
        usb.live.event(49, False)
        usb.live.run(40)
        usb.live.finish_iteration()
        self.assertEqual(m.gp(TOKEN), 253)
        self.assertEqual(m.bus.peek(FRAME, 276), pixel(color) * 92)
        host.send(b'\x0c\x01')
        self.assertEqual(m.gp(TOKEN), 0)
        self.assertEqual(usb.send(packet(PROBE)), ack(packet(PROBE)))
        host.send(b'\x0c\x00')
        m.set_gp(757, 0)
        usb.live.run(10)
        usb.live.finish_iteration()
        self.assertEqual(m.gp(TOKEN), 0)
        self.assertEqual(m.bus.peek(GP + 104, 64), config)

    def test_macro_upload_interrupts_transfer_without_playback(self):
        usb = Wired(self.image)
        m, host = usb.m, Control(usb.m)
        host.send(b'\x0c\x00')
        update = multi([0], [(255, 0, 0, 255)])
        host.setup(10, 51)
        host.event(32, update[:8])
        start_upload = bytes([15, 1, 255, 1, 255]).ljust(32, b'\0')
        self.assertEqual(usb.send(start_upload), start_upload)
        with self.assertRaises(Stall):
            host.event(32, update[8:16])
        host.send(update)
        self.assertEqual(m.bus.peek(FRAME, 3), bytes([191, 0, 0]))
        m.set_gp(813, m.gp(813) | 4)
        usb.live.run(10)
        usb.live.finish_iteration()
        self.assertFalse(m.gp(813) & 4)
        self.assertEqual(usb.fifo(1), b'')

    def test_via_macro_storage_round_trip_during_lighting(self):
        usb = Wired(self.image)
        m, host = usb.m, Control(usb.m)
        sector = bytearray(b'\xff' * 4096)
        sector[:512] = bytes(512)
        writes = []

        def transfer(machine, program=False):
            address, length, buf = machine.cpu.x[10:13]
            offset = address - 0x89000
            self.assertTrue(0 <= offset <= len(sector) - length)
            if program:
                writes.append((offset, length))
                sector[offset:offset+length] = machine.bus.peek(buf, length)
            else:
                machine.bus.poke(buf, sector[offset:offset+length])
            return 0

        def write(offset, data):
            req = struct.pack('>BHB', 15, offset, len(data)) + data
            req = req.ljust(32, b'\0')
            self.assertEqual(usb.send(req), req)

        m.stub(0x2000d510, transfer)
        m.stub(0x2000d58c, lambda machine: transfer(machine, True))
        m.set_gp(396, 0, 2)
        host.send(b'\x0c\x00')
        bank = (b'example\x00' * 15 + b'x' * 391 + b'\x00')
        write(511, b'\xff')
        for i in range(0, 511, 28):
            write(i, bank[i:min(i+28, 511)])
            host.send(fill(0, 91, (i % 256, 40, 80, 255)))
        write(511, b'\x00')
        self.assertEqual(writes, [(516, 508), (512, 4)])
        self.assertEqual(m.gp(396, 2), 512)
        for i in range(0, 512, 28):
            expected = bank[i:i+28]
            req = struct.pack('>BHB', 14, i, len(expected)).ljust(32, b'\0')
            self.assertEqual(usb.send(req)[4:4+len(expected)], expected)
        self.assertEqual(m.gp(TOKEN), 253)

    def test_local_effect_change_waits_for_windows_release(self):
        usb = Wired(self.image)
        m, host = usb.m, Control(usb.m)
        host.send(b'\x0c\x00')
        color = (125, 40, 240, 255)
        host.send(fill(0, 91, color))
        change = bytes([7, 3, 2, 11]).ljust(32, b'\0')
        self.assertEqual(usb.send(change), change)
        self.assertEqual((m.gp(TOKEN), m.gp(105)), (253, 11))
        self.assertEqual(m.bus.peek(FRAME, 276), pixel(color) * 92)
        host.send(fill(1, 1, (0, 0, 0, 0)))
        self.assertEqual(m.bus.peek(FRAME, 9), pixel(color) + bytes(3) + pixel(color))
        host.send(b'\x0c\x01')
        self.assertEqual(m.gp(TOKEN), 0)
        self.assertEqual(len(set(m.bus.peek(GP + 3524, 92))), 92)

    def test_cold_boot_and_original_hotkeys(self):
        for fill_byte in (0, 0x5a, 0xa5, 0xfd, 0xff):
            live = Live(self.image, garbage=fill_byte)
            live.run(300)
            live.finish_iteration()
            self.assertEqual((live.m.gp(929), live.m.gp(TOKEN)), (8, 0))
            self.assertEqual(live.m.cpu.csr[0x300] & 8, 8)
        reference = Machine(verify())
        other = Machine(self.image)
        for code in range(0x5bff, 0x5cd6):
            for down in (1, 0):
                for m in (reference, other):
                    m.set_gp(562, down)
                    m.call(0x2000cffc, code)
                self.assertEqual(reference.bus.peek(GP, 7000), other.bus.peek(GP, 7000), hex(code))
