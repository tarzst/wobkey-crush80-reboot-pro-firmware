"""Build or verify NativeHeld v1.4.1 with separate VIA and SignalRGB HID collections."""
import argparse
import hashlib
import json
from pathlib import Path

import lamparray

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build/c8usb'
VERSION = 'v1.4.1'
IMAGE = ROOT / f'firmware/patched/Crush80-RGB-0108-NativeHeld-{VERSION}.bin'
OVERLAY = ROOT / f'firmware/nativeheld/C8USB-{VERSION}.elf'
MANIFEST = OVERLAY.with_name('manifest-c8usb.json')
PLUGIN = ROOT / 'signalrgb/c8usb/Crush80.js'
OUTPUT_SHA256 = '01a12c2b856abe08be0db95afb7e6b9f65f2e458fca0d260f259df418b62c622'
# Application FF38:0080. Report ID 13: 63 bytes of output, 7 of input.
COLLECTION = bytes.fromhex(
    '06 38 ff 09 80 a1 01 85 0d 15 00 26 ff 00 75 08 '
    '09 81 95 3f 91 02 09 82 95 07 81 02 c0')
SLOTS = {k: v for k, v in lamparray.SLOTS.items() if k != 'stream'}
SLOTS.update({
    'ep5': (0xd770, 0xd774),
    'handshake': (0x12cf0, 0x12cf4),
    'rgb': (0x1c81e, 0x1c95c),
})
SLOTS = dict(sorted(SLOTS.items(), key=lambda item: item[1]))


def assemble(base, elf):
    hid = lamparray.interface(base) + COLLECTION
    image, sizes = lamparray.place(base, elf, hid, SLOTS)
    if hashlib.sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('image differs from the hardware-tested C8 USB release')
    return image, sizes


def candidate(compiler='riscv64-unknown-elf-gcc'):
    base = lamparray.verify_base()
    elf = lamparray.link(base, compiler, 'c8usb', lamparray.interface(base) + COLLECTION, SLOTS)
    image, sizes = assemble(base, elf)
    return image, sizes, elf


def manifest():
    return lamparray.lighting_manifest(VERSION, 'C8 v2', IMAGE, OVERLAY, PLUGIN)


def verify():
    if manifest() != json.loads(MANIFEST.read_text()):
        raise ValueError('C8 USB manifest mismatch')
    image, _ = assemble(lamparray.verify_base(), OVERLAY.read_bytes())
    if image != IMAGE.read_bytes():
        raise ValueError('C8 USB reconstruction differs from the packaged image')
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
            raise FileExistsError(path)
        path.write_bytes(content)
        print(path, hashlib.sha256(content).hexdigest())
    print('OTA CRC', image[-4:][::-1].hex(), sizes)
