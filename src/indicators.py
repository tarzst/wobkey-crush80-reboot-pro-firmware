"""Build or verify NativeHeld v1.5.3 with native indicator priority."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import c8usb
import fullboard
import lamp_fast
import lamparray

BUILD = lamp_fast.BUILD.parent / 'indicators'
VERSION = 'v1.5.3'
IMAGE = lamp_fast.IMAGE.with_name(f'Crush80-RGB-0108-NativeHeld-{VERSION}.bin')
OVERLAY = lamp_fast.OVERLAY.with_name(f'Indicators-{VERSION}.elf')
MANIFEST = OVERLAY.with_name('manifest-indicators.json')
OUTPUT_SHA256 = 'fb2df1869fd6c2dbe87ca93b13b34f6d9305f94be2512f9729bd408f88fcb317'
EXTRA = {
    'locks': (0x95ec, 0x963c),
    'usb_status': (0x9768, 0x978c),
    'battery': (0xb744, 0xb858),
    'red': (0xb894, 0xb8a0),
    'yellow': (0xb8b4, 0xb8c0),
    'charge_return': (0xc5f4, 0xc5f8),
    'encode_hook': (0xcba4, 0xcba8),
    'battery_key': (0x10bfc, 0x10c00),
}


def placement():
    return dict(sorted((lamp_fast.placement() | EXTRA).items(), key=lambda s: s[1]))


def assemble(base, elf):
    old = lamp_fast.verify()
    if (sorted(old[0x1d710:0x1d710+92]) != list(range(92)) or
            old[0x1ca6c:0x1ca76] != bytes(range(18, 28))):
        raise ValueError('unexpected OEM LED order')
    hid = lamparray.interface(base, lamp_fast.SLOTS) + c8usb.COLLECTION
    image, sizes = lamparray.place(base, elf, hid, placement())
    allowed = {i for start, end in EXTRA.values() for i in range(start, end)}
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(old[:-4], image))):
        raise ValueError('unexpected change outside the indicator code')
    if sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('build differs from the tested v1.5.3 image')
    return image, sizes


def candidate(compiler='riscv64-unknown-elf-gcc'):
    base = lamparray.verify_base()
    hid = lamparray.interface(base, lamp_fast.SLOTS) + c8usb.COLLECTION
    elf = lamparray.link(base, compiler, 'indicators', hid, placement())
    image, sizes = assemble(base, elf)
    return image, sizes, elf


def manifest():
    return lamparray.lighting_manifest(VERSION, 'C8 v3', IMAGE, OVERLAY, fullboard.PLUGIN, led_count=109)


def verify():
    if manifest() != json.loads(MANIFEST.read_text()):
        raise ValueError('indicator manifest mismatch')
    image, _ = assemble(lamparray.verify_base(), OVERLAY.read_bytes())
    if image != IMAGE.read_bytes():
        raise ValueError('indicator reconstruction differs from the packaged image')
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
    out = args.output_dir
    image, sizes, elf = candidate()
    out.mkdir(parents=True, exist_ok=True)
    for name, data in [(IMAGE.name, image), (OVERLAY.name, elf)]:
        path = out / name
        if not path.exists():
            with path.open('xb') as f:
                f.write(data)
        if path.read_bytes() != data:
            raise FileExistsError(path)
        print(path, sha256(data).hexdigest())
    print('CRC', image[-4:][::-1].hex(), 'indicator bytes', sum(sizes[k] for k in EXTRA))
