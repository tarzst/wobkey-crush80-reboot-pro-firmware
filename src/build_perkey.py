"""Build or verify NativeHeld v1.4.0-preview.1 without opening a device."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zlib

from nativeheld.elf_layout import sections

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin'
DIGEST = '21adda8ce3c2e8affb2322f95d2e54e25b34361332e183d757dca9d6237811bf'
VERSION = 'v1.4.0-preview.1'
IMAGE = ROOT / f'firmware/patched/Crush80-RGB-0108-NativeHeld-{VERSION}.bin'
OUTPUT_SHA256 = 'f69774642c196a2479f4e62a1304d2fdb23d74f10f6ca3e4a0912eadc6ebadea'
OVERLAY = ROOT / f'firmware/nativeheld/PerKey-{VERSION}.elf'
MANIFEST = ROOT / 'firmware/nativeheld/manifest-perkey.json'
PLUGIN = ROOT / 'signalrgb/Crush80.js'
PALETTE = 0x1c65c
# Half-open, file offsets in the pinned v1.3.4 image.
SLOTS = {
    '.reactive_hue': (0x93f8, 0x940c),
    '.via_hue': (0x12e78, 0x12eb4),
    '.receive': (0xd7e0, 0xd7e4),
    '.render': (0xa15c, 0xa160),
    '.keydown': (0x131dc, 0x131e0),
    '.init': (0xcdbc, 0xcdc0),
    '.workspace': (0x13920, 0x13924),
    '.stream': (PALETTE + 256, PALETTE + 768),
}


def build(directory, compiler='riscv64-unknown-elf-gcc'):
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / 'overlay.ld'
    script.write_text('SECTIONS {\n' + ''.join(
        f'  {name} {0x20000000 + address:#x} : {{ *({name}) }}\n'
        for name, (address, _) in sorted(SLOTS.items(), key=lambda item: item[1])
    ) + '}\n')
    elf = directory / 'overlay.elf'
    # The linker records the input object's basename in .strtab. GCC would
    # otherwise generate a different temporary name for each identical build.
    obj = directory / 'perkey.o'
    gcc = [compiler, '-march=rv32imac_zicsr', '-mabi=ilp32']
    subprocess.run(gcc + ['-c', ROOT / 'src/perkey.S', '-o', obj], check=True)
    subprocess.run(gcc + ['-nostdlib', '-Wl,--no-relax', '-T', script, obj, '-o', elf], check=True)
    return assemble(BASE.read_bytes(), elf.read_bytes())


def assemble(base, elf):
    if hashlib.sha256(base).hexdigest() != DIGEST:
        raise ValueError('expected NativeHeld v1.3.4')
    image = bytearray(base)
    # One nonconstant channel per hue. The six sector boundaries and black
    # sentinel in decode_hue are specific to this exact OEM table.
    image[PALETTE:PALETTE + 256] = bytes(
        sorted(base[i:i+3])[1] for i in range(PALETTE, PALETTE + 768, 3))
    slots = SLOTS.copy()
    for section in sections(elf):
        if not section.size or not section.flags & 2:
            continue
        if section.name not in slots or section.kind != 1:
            raise ValueError(f'unexpected {section.name}')
        start, end = slots.pop(section.name)
        if section.address != 0x20000000 + start or section.size > end - start:
            raise ValueError(f'{section.name}: {section.size} bytes, limit {end - start}')
        image[start:start + section.size] = section.data
    if slots:
        raise ValueError(f'missing sections: {slots}')
    image[-4:] = (~zlib.crc32(image[:-4]) & 0xffffffff).to_bytes(4, 'little')
    if len(image) != len(base) or image[:0x8bb4] != base[:0x8bb4] or \
            image[0x1dca0:-4] != base[0x1dca0:-4] or zlib.crc32(image) != 0xffffffff:
        raise ValueError('protected bytes, size or CRC changed unexpectedly')
    if hashlib.sha256(image).hexdigest() != OUTPUT_SHA256:
        raise ValueError('overlay differs from the hardware-tested preview')
    return bytes(image)


def verify():
    manifest = json.loads(MANIFEST.read_text())
    if manifest['version'] != VERSION:
        raise ValueError('unexpected preview version')
    for key, file in [('base', BASE), ('image', IMAGE), ('overlay', OVERLAY), ('plugin', PLUGIN)]:
        entry = manifest[key]
        data = file.read_bytes()
        if entry['file'] != file.relative_to(ROOT).as_posix() or \
                entry['sha256'] != hashlib.sha256(data).hexdigest() or entry['bytes'] != len(data):
            raise ValueError(f'preview manifest mismatch: {key}')
        if key in ('base', 'image') and entry['crc'] != data[-4:][::-1].hex():
            raise ValueError(f'preview CRC mismatch: {key}')
    binary = assemble(BASE.read_bytes(), OVERLAY.read_bytes())
    if binary != IMAGE.read_bytes():
        raise ValueError('preview reconstruction differs from the packaged image')
    return binary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='use the reference ELF instead of GCC')
    args = parser.parse_args()
    if args.verify:
        binary = verify()
    else:
        out = ROOT / 'build/perkey-preview'
        binary = build(out)
        (out / IMAGE.name).write_bytes(binary)
    print(f'{VERSION}: {len(binary)} bytes, CRC {binary[-4:][::-1].hex()}, '
          f'SHA-256 {hashlib.sha256(binary).hexdigest()}')
