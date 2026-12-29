"""Build or verify NativeHeld v1.5.1 with combined Windows LampPurposes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import c8usb
import fullboard
import lamparray

OUTPUT_SHA256 = '3fadcedf7ce3c33ed1bf59a3e9c28bb25797de0e44c3af9f2546ee06211fdc05'
BUILD = fullboard.ROOT / 'build/lamp-purposes'
VERSION = 'v1.5.1'
IMAGE = fullboard.ROOT / f'firmware/patched/Crush80-RGB-0108-NativeHeld-{VERSION}.bin'
OVERLAY = fullboard.ROOT / f'firmware/nativeheld/LampPurposes-{VERSION}.elf'
MANIFEST = OVERLAY.with_name('manifest-lamp-purposes.json')


def assemble(base, elf):
    released = fullboard.verify()
    hid = lamparray.interface(base) + c8usb.COLLECTION
    image, sizes = lamparray.place(base, elf, hid, fullboard.SLOTS)
    # Only the last instructions of extra_attributes and the OTA CRC can change.
    if image[:0x1bd38] != released[:0x1bd38] or image[0x1bd4e:-4] != released[0x1bd4e:-4]:
        raise ValueError('unexpected change outside the extra lamp attributes')
    if sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('unexpected combined-purpose image')
    return image, sizes


def candidate(compiler='riscv64-unknown-elf-gcc'):
    base = lamparray.verify_base()
    hid = lamparray.interface(base) + c8usb.COLLECTION
    elf = lamparray.link(base, compiler, 'fullboard_purposes', hid, fullboard.SLOTS)
    image, sizes = assemble(base, elf)
    return image, sizes, elf


def manifest():
    return lamparray.lighting_manifest(VERSION, 'C8 v3', IMAGE, OVERLAY, fullboard.PLUGIN, led_count=109)


def verify():
    if manifest() != json.loads(MANIFEST.read_text()):
        raise ValueError('LampPurposes manifest mismatch')
    image, _ = assemble(lamparray.verify_base(), OVERLAY.read_bytes())
    if image != IMAGE.read_bytes():
        raise ValueError('LampPurposes reconstruction differs from the packaged image')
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
    for name, data in [(IMAGE.name, image), (OVERLAY.name, elf)]:
        path = args.output_dir / name
        if not path.exists():
            with path.open('xb') as f:
                f.write(data)
        if path.read_bytes() != data:
            raise FileExistsError(path)
        print(path, sha256(data).hexdigest())
    print('OTA CRC', image[-4:][::-1].hex(), 'overlay bytes', sum(sizes.values()))
