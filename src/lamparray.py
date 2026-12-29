"""Build or verify NativeHeld v1.4.0 without opening a device."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from build_perkey import IMAGE as PREVIOUS, PLUGIN, verify as verify_base
from nativeheld.elf_layout import sections

ROOT = Path(__file__).resolve().parent
BASE = 0x20000000
BUILD = ROOT.parent / 'build' / 'lamparray'
VERSION = 'v1.4.0'
IMAGE = ROOT.parent / f'firmware/patched/Crush80-RGB-0108-NativeHeld-{VERSION}.bin'
OVERLAY = ROOT.parent / f'firmware/nativeheld/LampArray-{VERSION}.elf'
ART = PLUGIN.with_suffix('.png')
MANIFEST = OVERLAY.with_name('manifest-lamparray.json')
OUTPUT_SHA256 = '02ed7090e7a901120d1b55b01a03ffbfee45df20d07cc2de04fe7950ef567f2e'
# VIA macro *playback* disabled.
# Keep the scheduler, watchdog, pending tap/hold check and VIA storage.
SLOTS = {
    'control': (0x9c58, 0x9c5c),
    'descriptor': (0x9fec, 0x9ffc),
    'dispatch': (0xd010, 0xd01e),
    'features': (0xe142, 0xe4dc),       # cm_step
    'updates': (0x13e76, 0x13f88),      # macro-specific part of poll
    'pending': (0x13f8c, 0x13f90),
    'reports': (0x1ba1c, 0x1bd70),     # sparse OEM keycode table
    'pixels': (0x1bf10, 0x1bfb8),       # macro_emit
    'cancel': (0x1c7e0, 0x1c7e4),
    'timeout': (0x1c7fc, 0x1c800),
    'stream': (0x1c852, 0x1c856),
}


def descriptor(slots=8):
    """HID Lighting and Illumination page, six logical feature collections."""
    data = bytearray.fromhex('05 59 09 01 a1 01 15 00')

    def report(number, usage, *fields):
        data.extend([0x85, number, 9, usage, 0xa1, 2])
        for bits, count, usages, *limit in fields:
            for code in usages:
                data.extend([9, code])
            # LampCount sets the batch capacity; AutonomousMode is a boolean.
            if limit:
                data.extend([0x25, limit[0]])
            else:
                data.extend({8: b'\x26\xff\x00', 16: b'\x27\xff\xff\0\0',
                             32: b'\x27\xff\xff\xff\x7f'}[bits])
            data.extend([0x75, bits, 0x95, count, 0xb1, 3 if number == 7 else 2])
        data.append(0xc0)

    lamp = (16, 1, [0x21])
    channels = [0x51, 0x52, 0x53, 0x54]
    report(7, 2, (16, 1, [3]), (32, 5, range(4, 9)))
    report(8, 0x20, lamp)
    report(9, 0x22, lamp, (32, 5, [0x23, 0x24, 0x25, 0x27, 0x26]),
           (8, 6, range(0x28, 0x2e)))
    report(10, 0x50, (8, 2, [3, 0x55], slots), (16, slots, [0x21]),
           (8, 4 * slots, channels * slots))
    report(11, 0x60, (8, 1, [0x55]), (16, 2, [0x61, 0x62]), (8, 4, channels))
    report(12, 0x70, (8, 1, [0x71], 1))
    data.append(0xc0)
    return bytes(data)


def compact_keys(image):
    """Offsets from 0x2000d000; 191 of 213 entries return immediately."""
    table = struct.unpack_from('<213I', image, 0x1ba1c)
    keys = [0, 20, 22, *range(194, 213)]
    if [i for i, addr in enumerate(table) if addr != 0x2000d04c] != keys:
        raise ValueError('unexpected OEM dispatch table')
    return struct.pack('<22H', *(table[i] - 0x2000d000 for i in keys))


def interface(original, slots=8):
    # Interface 2, containing the OTA collection, remains byte-identical.
    return original[0x1c974:0x1c974+37] + descriptor(slots)


def compile_overlay(original, compiler='riscv64-unknown-elf-gcc'):
    return link(original, compiler, 'lamparray', interface(original), SLOTS)


def link(original, compiler, source, hid, slots):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out / 'interface.bin').write_bytes(hid)
        (out / 'keys.bin').write_bytes(compact_keys(original))
        script = ['SECTIONS {']
        for name, (start, end) in slots.items():
            script.append(f'.{name} {BASE+start:#x} : {{ *(.{name}) }}')
            script.append(f'ASSERT(. <= {BASE+end:#x}, "{name} overflow")')
        (out / 'lab.ld').write_text('\n'.join(script + ['}']))
        gcc = [compiler, '-march=rv32imac_zicsr', '-mabi=ilp32']
        subprocess.run(gcc + ['-c', f'-DREPORT_BYTES={len(hid)}', ROOT / f'{source}.S',
                              '-o', f'{source}.o'], cwd=out, check=True)
        subprocess.run(gcc + ['-nostdlib', '-Wl,--no-relax', '-T', 'lab.ld', f'{source}.o',
                              '-o', 'lab.elf'], cwd=out, check=True)
        return (out / 'lab.elf').read_bytes()


def assemble(original, elf):
    image, sizes = place(original, elf, interface(original), SLOTS)
    if hashlib.sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('image differs from the hardware-tested LampArray release')
    return image, sizes


def place(original, elf, hid, slots):
    image = bytearray(original)
    sizes = {}
    for s in sections(elf):
        if not s.size or not s.flags & 2:
            continue
        name = s.name[1:]
        a, b = slots[name]
        if name in sizes or s.kind != 1 or s.address != BASE + a or s.size > b-a:
            raise ValueError(s.name)
        if name == 'descriptor' and s.size != b-a:
            raise ValueError('report descriptor handler must fall through at 0x9ffc')
        sizes[name] = s.size
        image[a:b] = s.data.ljust(b-a, b'\0')
    if sizes.keys() != slots.keys() or image[:0x8bb4] != original[:0x8bb4] or \
            image[0x1dca0:] != original[0x1dca0:] or \
            image[0x1ba1c:0x1ba1c+len(hid)] != hid or \
            image[0x1c974:0x1ca5d] != original[0x1c974:0x1ca5d]:
        raise ValueError('incomplete overlay or changed protected bytes')
    image[-4:] = (~zlib.crc32(image[:-4]) & 0xffffffff).to_bytes(4, 'little')
    if len(image) != 124436 or zlib.crc32(image) != 0xffffffff:
        raise ValueError('bad image size or CRC')
    return bytes(image), sizes


def candidate(compiler='riscv64-unknown-elf-gcc'):
    original = verify_base()
    elf = compile_overlay(original, compiler)
    image, sizes = assemble(original, elf)
    return image, sizes, elf


def manifest():
    return lighting_manifest(VERSION, 'C8 v1', IMAGE, OVERLAY, PLUGIN)


def lighting_manifest(version, protocol, image, overlay, plugin, *, led_count=92):
    entries = {'version': version, 'transport': 'USB 320f:5055', 'led_count': led_count,
               'protocols': ['HID LampArray', protocol], 'via_macro_playback': False}
    for key, path in [('base', PREVIOUS), ('image', image), ('overlay', overlay),
                      ('plugin', plugin), ('artwork', ART)]:
        data = path.read_bytes()
        entries[key] = {'file': path.relative_to(ROOT.parent).as_posix(), 'bytes': len(data),
                        'sha256': hashlib.sha256(data).hexdigest()}
        if path.suffix == '.bin':
            entries[key]['crc'] = data[-4:][::-1].hex()
    return entries


def verify():
    if manifest() != json.loads(MANIFEST.read_text()):
        raise ValueError('LampArray manifest mismatch')
    image, _ = assemble(verify_base(), OVERLAY.read_bytes())
    if image != IMAGE.read_bytes():
        raise ValueError('LampArray reconstruction differs from the packaged image')
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='reconstruct from packaged ELFs without GCC')
    parser.add_argument('--output-dir', type=Path, default=BUILD)
    args = parser.parse_args()
    if args.verify:
        image = verify()
        print(f'{VERSION}: {len(image)} bytes, CRC {image[-4:][::-1].hex()}, SHA-256 {OUTPUT_SHA256}')
        raise SystemExit(0)
    image, sizes, elf = candidate()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in [(OVERLAY.name, elf), (IMAGE.name, image)]:
        path = args.output_dir / name
        if path.exists() and path.read_bytes() != content:
            parser.error(f'{path} already exists with different contents, use --output-dir')
        path.write_bytes(content)
        print(f'{path}: {hashlib.sha256(content).hexdigest()}')
    for name, size in sizes.items():
        a, b = SLOTS[name]
        print(f'{name}: {size}/{b-a}')
    print(f'LampArray: {len(descriptor())} bytes. OTA: {len(image)} bytes; CRC {image[-4:][::-1].hex()}')
