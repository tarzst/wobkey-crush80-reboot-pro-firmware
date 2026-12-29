"""Build or verify NativeHeld v1.5.0 with 109 USB-controlled LEDs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import c8usb
import lamparray

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'v1.5.0'
IMAGE = ROOT / f'firmware/patched/Crush80-RGB-0108-NativeHeld-{VERSION}.bin'
OVERLAY = ROOT / f'firmware/nativeheld/FullBoard-{VERSION}.elf'
MANIFEST = OVERLAY.with_name('manifest-fullboard.json')
PLUGIN = ROOT / 'signalrgb/fullboard/Crush80.js'
OUTPUT_SHA256 = '85b401b26160960bb445f539f724485e6364180a3d7dc455e58e53fcfda10b9f'
SLOTS = dict(c8usb.SLOTS, badge=(0xb868, 0xb86c), sides=(0xb300, 0xb304))
SLOTS = dict(sorted(SLOTS.items(), key=lambda item: item[1]))


def assemble(base, elf):
    release = c8usb.verify()
    hid = lamparray.interface(base) + c8usb.COLLECTION
    for name, expected in [('badge', '83c73402'), ('sides', '83c77402')]:
        offset = SLOTS[name][0]
        if release[offset:offset+4] != bytes.fromhex(expected):
            raise ValueError(f'unexpected {name} instruction')
    image, sizes = lamparray.place(base, elf, hid, SLOTS)
    allowed = {i for start, stop in SLOTS.values() for i in range(start, stop)}
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(release[:-4], image))):
        raise ValueError('unexpected change outside the lighting overlay')
    if sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('build differs from the hardware-tested full-board image')
    return image, sizes


def candidate(compiler='riscv64-unknown-elf-gcc'):
    base = lamparray.verify_base()
    hid = lamparray.interface(base) + c8usb.COLLECTION
    elf = lamparray.link(base, compiler, 'fullboard_control', hid, SLOTS)
    image, sizes = assemble(base, elf)
    return image, sizes, elf


def manifest():
    return lamparray.lighting_manifest(VERSION, 'C8 v3', IMAGE, OVERLAY, PLUGIN, led_count=109)


def verify():
    if manifest() != json.loads(MANIFEST.read_text()):
        raise ValueError('Full Board RGB manifest mismatch')
    image, _ = assemble(lamparray.verify_base(), OVERLAY.read_bytes())
    if image != IMAGE.read_bytes():
        raise ValueError('Full Board RGB reconstruction differs from the packaged image')
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='reconstruct from packaged ELFs without GCC')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'build/fullboard')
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
