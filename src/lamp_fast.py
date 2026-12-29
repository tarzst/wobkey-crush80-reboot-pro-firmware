"""Build or verify NativeHeld v1.5.2 with 22-slot LampMultiUpdate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import c8usb
import fullboard
import lamp_purposes
import lamparray

SLOTS = 22
BUILD = fullboard.ROOT / 'build/lamp-fast'
VERSION = 'v1.5.2'
IMAGE = fullboard.ROOT / f'firmware/patched/Crush80-RGB-0108-NativeHeld-{VERSION}.bin'
OVERLAY = fullboard.ROOT / f'firmware/nativeheld/LampFast-{VERSION}.elf'
MANIFEST = OVERLAY.with_name('manifest-lamp-fast.json')
OUTPUT_SHA256 = '7fb45d7264a5252e48fd61126478119b9b5dce5a272ca6ff30bdf3292df1641a'


def placement():
    # The first instructions in .features and .updates are fixed OEM
    # entry points. Place the two templates in their unused tails.
    slots = dict(fullboard.SLOTS)
    for section, table, size in [('updates', 'array_info', 24), ('features', 'lamp_info', 30)]:
        start, end = slots[section]
        slots[section] = (start, end-size)
        slots[table] = (end-size, end)
    return dict(sorted(slots.items(), key=lambda item: item[1]))


def assemble(base, elf):
    old = lamp_purposes.verify()
    hid = lamparray.interface(base, SLOTS) + c8usb.COLLECTION
    layout = placement()
    image, sizes = lamparray.place(base, elf, hid, layout)
    allowed = {i for name in ('descriptor', 'features', 'updates', 'reports', 'pixels',
                              'array_info', 'lamp_info', 'sides', 'badge', 'dispatch', 'rgb', 'ep5')
               for i in range(*layout[name])}
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(old[:-4], image))):
        raise ValueError('unexpected change outside the lighting overlay')
    if sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('build differs from the tested v1.5.2 image')
    return image, sizes


def candidate(compiler='riscv64-unknown-elf-gcc'):
    base = lamparray.verify_base()
    hid = lamparray.interface(base, SLOTS) + c8usb.COLLECTION
    elf = lamparray.link(base, compiler, 'lamp_fast', hid, placement())
    image, sizes = assemble(base, elf)
    return image, sizes, elf


def manifest():
    return lamparray.lighting_manifest(VERSION, 'C8 v3', IMAGE, OVERLAY, fullboard.PLUGIN, led_count=109)


def verify():
    if manifest() != json.loads(MANIFEST.read_text()):
        raise ValueError('LampFast manifest mismatch')
    image, _ = assemble(lamparray.verify_base(), OVERLAY.read_bytes())
    if image != IMAGE.read_bytes():
        raise ValueError('LampFast reconstruction differs from the packaged image')
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='reconstruct offline without GCC')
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
