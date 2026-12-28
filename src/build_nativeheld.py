#!/usr/bin/env python3
"""Reproduce the exact hardware-tested NativeHeld application image.

Compiles the published C/assembly into its fixed verified placement, applies
the TRNS, entry and pairing patches to pinned RC2, then requires the tested SHA-256.
This program has no HID/device access and does not change the flasher policy.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import zlib

from build_firmware import branch, pack32
from nativeheld.elf_layout import audit_gp, sections, symbols
from nativeheld.trns import i_type, jal, patch as patch_trns

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src/nativeheld'
RELEASE_MANIFEST = ROOT / 'firmware/nativeheld/manifest.json'
OUTPUT_SHA256 = '21adda8ce3c2e8affb2322f95d2e54e25b34361332e183d757dca9d6237811bf'
TRNS_SHA256 = '31722203eab882eb436b80c2bf02ee54d32c125b7474700c40a220c2b883918b'
XIP = 0x20000000
CFLAGS = ['-std=c11', '-Wall', '-Wextra', '-Wconversion', '-Wshadow', '-Werror', '-Wpedantic',
          '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-builtin',
          '-fno-pic', '-msmall-data-limit=0', '-ffunction-sections', '-fdata-sections',
          '-fstack-usage', '-fno-tree-loop-distribute-patterns', '-fno-jump-tables']
MODULES = ['compact_holds.c', 'delta_adapter.c', 'macro_stream.c', 'firmware_binding.c', 'via_commands.c']
FIXED_SECTIONS = {
    '.text.cdb_hook_reset_common': 0xcccc,
    '.text.cdb_macro_poll': 0x13df8,
    # In-place USB call/ack blocks and the former retry tails.
    '.text.cdb_usb_consumer': 0x1b66c,
    '.text.cdb_usb_system': 0x1b694,
    '.text.cdb_usb_mouse': 0x1b6bc,
    '.text.cdb_usb_nkro': 0x1b6f0,
    '.text.cdb_usb_basic': 0x1b710,
    '.text.cdb_usb_write': 0x1b760,
    # HID enqueue sites and the former success branches of both radio senders.
    '.text.cdb_ble_consumer': 0x11038,
    '.text.cdb_ble_system': 0x11058,
    '.text.cdb_ble_nkro': 0x11080,
    '.text.cdb_ble_basic': 0x110a0,
    '.text.cdb_ble_mouse': 0x11190,
    '.text.cdb_radio_write': 0x11450,
    '.text.cdb_rf_mouse': 0x128e0,
    '.text.cdb_rf_system': 0x12918,
    '.text.cdb_rf_basic': 0x1297c,
    '.text.cdb_rf_consumer': 0x129a0,
    '.text.cdb_rf_nkro': 0x129c0,
    '.text.cdb_radio_ack': 0x12a08,
}
WORKSPACE = 0x80be4


def pairing_gate():
    # At 0x1afb8 s0 = gp+804. Read the four aligned NativeHeld layer
    # hold counters, not the missing OEM Fn bit. No change to the scanner's
    # status flags. The OEM checks the current transport and selected slot.
    counts = WORKSPACE + 480 - (0x80800 + 804)
    return [
        (0x1afbc, '83070400', pack32(i_type(counts, 8, 2, 15, 0x03))),  # lw a5,672(s0)
        (0x1afc0, '5bf0574e', branch(15, 0, 1, 0x1b0a0 - 0x1afc0)),  # bnez a5,check
        # Bit 7 of gp+806 belongs to an unrelated reset, not pairing.
        # Keep it disabled as on v1.3.2 and clear the shared hold timer.
        (0x1b0a8, '63420726', branch(14, 0, 4, 0x1afc4 - 0x1b0a8)),  # bltz a4,cancel
    ]


PAIRING_PATCHES = [{'offset': off, 'before': old, 'after': new.hex()}
                   for off, old, new in pairing_gate()]
HOOK_SPECS = [
    ('cdb_hook_physical', 0x13268, 0, 'JAL'),
    ('cdb_hook_synthetic', 0x8fbc, 0, 'JAL'),
    ('cdb_hook_reset_common', 0xcccc, 0, 'replaced-component-entry'),
    ('cdb_macro_poll', 0x13df8, 0, 'replaced-component-entry'),
    ('cdb_hook_ready', 0x1ade0, 0, 'JAL'),
    ('cdb_hook_via', 0xda04, 0, 'JAL'),
    ('cdb_macro_scan', 0xec20, 1, 'JAL'),
    ('cdb_macro_empty', 0xedbc, 1, 'JAL'),
    ('cdb_reset_begin', 0x10c14, 1, 'JAL'),
    ('cdb_reset_end', 0x10c50, 1, 'JAL'),
    ('cdb_reset_begin', 0x110b8, 1, 'JAL'),
    ('cdb_reset_end', 0x110ec, 1, 'JAL'),
    ('cdb_reset_begin', 0x12934, 1, 'JAL'),
    ('cdb_reset_end', 0x12968, 1, 'JAL'),
    ('cdb_reset_begin', 0x1b728, 1, 'JAL'),
    ('cdb_reset_end', 0x1b758, 1, 'JAL'),
    ('cdb_reset_begin', 0x1aacc, 1, 'JAL'),
    ('cdb_reset_end', 0x1ab30, 1, 'JAL'),
    ('cdb_rgb_frame', 0xa772, 1, 'JAL'),
    ('cdb_rgb_frame', 0xb01a, 1, 'JAL'),
]


def align_up(value, alignment):
    return (value + alignment - 1) & ~(alignment - 1)


def find_compiler(cc):
    found = shutil.which(cc)
    if found:
        return found
    fallback = ROOT.parent / 'crush80-fix/via-research-20261010/toolchain/root/usr/bin' / cc
    if fallback.is_file():
        return str(fallback)
    raise ValueError(f'RISC-V compiler not found: {cc}; see docs/NATIVEHELD.md')


def load_plan(path=None):
    plan = json.loads((SOURCE / 'plan.json' if path is None else Path(path)).read_text())
    if (plan['base_sha256'], plan['size']) != (TRNS_SHA256, 124436):
        raise ValueError('placement plan does not match transparent-layer base')
    return plan


def load_release_plan(path=RELEASE_MANIFEST):
    manifest = json.loads(path.read_text())
    return {
        'regions': manifest['regions'],
        'allocated_bytes': manifest['allocated_bytes'],
        'capacity_bytes': manifest['capacity_bytes'],
        'linked_sections': manifest['linked_sections'],
        'base_sha256': manifest['base_sha256'],
        'output_sha256': manifest['image']['sha256'],
        'output_crc': manifest['image']['ota_crc'],
        'size': manifest['image']['size'],
        'hooks': manifest['hooks'],
        'pairing_patches': manifest.get('pairing_patches', []),
        'protected_ranges': manifest['protected_ranges'],
    }


def compile_payload(cc, build_dir, plan, script_path=None):
    compiler = find_compiler(cc)
    build_dir.mkdir(parents=True, exist_ok=True)
    memory, elf = build_dir / 'memory.o', build_dir / 'payload.elf'
    script = SOURCE / 'layout.ld' if script_path is None else script_path
    subprocess.run([compiler, *CFLAGS, '-Os', '-march=rv32imac', '-c',
                    str(SOURCE / 'core/freestanding_memory.c'), '-o', str(memory)], check=True)
    args = [compiler, *CFLAGS, '-Oz', '-flto', '-save-temps=obj', '-nostdlib', '-nostartfiles',
            '-Wl,--gc-sections', '-Wl,--relax', '-Wl,--no-relax-gp', '-Wl,--orphan-handling=error',
            f'-Wl,-T,{script}', f'-Wl,-Map={build_dir / "payload.map"}']
    args += [f'-Wl,--undefined={name}' for name in plan['roots']]
    args += [f'-Wl,--defsym={name}={value:#x}' for name, value in plan['absolute_symbols'].items()]
    args += [str(SOURCE / 'compact' / name) for name in MODULES]
    args += [str(SOURCE / 'compact/firmware_hooks.S'), str(SOURCE / 'core/irq_guard.S'),
             str(memory), '-o', str(elf)]
    subprocess.run(args, check=True)
    return elf.read_bytes()


def subset_pack(items, bounds):
    fixed_placed = {i: [] for i in range(len(bounds))}
    cursors = [a for a, _ in bounds]
    remaining = []
    for item in items:
        if item['section'] in FIXED_SECTIONS:
            target = FIXED_SECTIONS[item['section']]
            idx = next(i for i, (a, b) in enumerate(bounds) if a <= target and target + item['size'] <= b)
            if align_up(cursors[idx], item['align']) != target:
                raise ValueError(f'fixed section cannot start at {target:#x}')
            fixed_placed[idx].append(item)
            cursors[idx] = target + item['size']
        else:
            remaining.append(item)
    import random
    for seed in range(256):
        rng = random.Random(seed)
        shuffled = list(remaining)
        rng.shuffle(shuffled)
        ordered = sorted(shuffled, key=lambda x: (-x['size'], -x['align']))
        placed = {i: list(fixed_placed[i]) for i in range(len(bounds))}
        cur = list(cursors)
        ok = True
        for item in ordered:
            candidates = [
                i for i, (_, b) in enumerate(bounds)
                if align_up(cur[i], item['align']) + item['size'] <= b
            ]
            if not candidates:
                ok = False
                break
            best = min(
                candidates,
                key=lambda i: (
                    bounds[i][1] - (align_up(cur[i], item['align']) + item['size']),
                    rng.random(),
                ),
            )
            cur[best] = align_up(cur[best], item['align']) + item['size']
            placed[best].append(item)
        if ok:
            return [placed[i] for i in range(len(bounds))]
    orders = [
        sorted(range(len(bounds)), key=lambda i: bounds[i][1] - cursors[i]),
        sorted(range(len(bounds)), key=lambda i: -(bounds[i][1] - cursors[i])),
    ]
    for seed in range(64):
        rng = random.Random(seed)
        order = list(range(len(bounds)))
        rng.shuffle(order)
        orders.append(order)
    for tie in (-1, 1):
        for order in orders:
            rem = list(remaining)
            placed = {}
            for idx in order:
                start, end = cursors[idx], bounds[idx][1]
                states = {start: []}
                for item in sorted(rem, key=lambda x: (-x['align'], -x['size'], x['section'])):
                    nxt = dict(states)
                    for pos, chosen in states.items():
                        pos2 = align_up(pos, item['align']) + item['size']
                        cand = [*chosen, item]
                        if pos2 <= end and (pos2 not in nxt or (tie * len(cand) > tie * len(nxt[pos2]))):
                            nxt[pos2] = cand
                    states = nxt
                best_pos = max(states, key=lambda p: (p, tie * len(states[p])))
                chosen = states[best_pos]
                placed[idx] = [*fixed_placed[idx], *chosen]
                used = {x['section'] for x in chosen}
                rem = [x for x in rem if x['section'] not in used]
            if not rem:
                return [placed[i] for i in range(len(bounds))]
    big_regs = sorted(
        [i for i in range(len(bounds)) if bounds[i][1] - cursors[i] > 504],
        key=lambda i: -(bounds[i][1] - cursors[i]),
    )
    if len(big_regs) >= 3:
        r0, r1, r2 = big_regs[:3]
        big_items = sorted([x for x in remaining if x['size'] > 504], key=lambda x: -x['size'])
        small_items = [x for x in remaining if x['size'] <= 504]
        assigns = [[]]
        for item in big_items:
            assigns = [[*a, (r, item)] for a in assigns for r in (r0, r1, r2)]
        for assign in assigns:
            cur = list(cursors)
            placed = {i: list(fixed_placed[i]) for i in range(len(bounds))}
            ok = True
            for r, item in assign:
                pos2 = align_up(cur[r], item['align']) + item['size']
                if pos2 > bounds[r][1]:
                    ok = False
                    break
                cur[r] = pos2
                placed[r].append(item)
            if not ok:
                continue
            sub_orders = [
                sorted(range(len(bounds)), key=lambda i: (bounds[i][1] - cur[i], i)),
                sorted(range(len(bounds)), key=lambda i: (-(bounds[i][1] - cur[i]), i)),
            ]
            for seed in range(16):
                rng = random.Random(seed)
                so = list(range(len(bounds)))
                rng.shuffle(so)
                sub_orders.append(so)
            for tie in (1, -1):
                for sub_order in sub_orders:
                    rem = list(small_items)
                    pl = {i: list(placed[i]) for i in range(len(bounds))}
                    for idx in sub_order:
                        start, end = cur[idx], bounds[idx][1]
                        states = {start: []}
                        for item in sorted(rem, key=lambda x: (-x['align'], -x['size'], x['section'])):
                            nxt = dict(states)
                            for pos, chosen in states.items():
                                pos2 = align_up(pos, item['align']) + item['size']
                                cand = [*chosen, item]
                                if pos2 <= end and (pos2 not in nxt or (tie * len(cand) > tie * len(nxt[pos2]))):
                                    nxt[pos2] = cand
                            states = nxt
                        best_pos = max(states, key=lambda p: (p, tie * len(states[p])))
                        chosen = states[best_pos]
                        pl[idx].extend(chosen)
                        used = {x['section'] for x in chosen}
                        rem = [x for x in rem if x['section'] not in used]
                    if not rem:
                        return [pl[i] for i in range(len(bounds))]
    raise ValueError(f'unplaced sections: {[x["section"] for x in rem]}')


def render_script(groups, bounds, asserts=True):
    lines = ['OUTPUT_ARCH(riscv)', 'ENTRY(cdb_hook_physical)', 'SECTIONS {']
    for index, (items, (start, end)) in enumerate(zip(groups, bounds)):
        if not items:
            continue
        lines.append(f'  . = {XIP + start:#x};')
        for item in items:
            lines.append(f'  {item["section"]} ALIGN({item["align"]}) : {{ *({item["pattern"]}) }}')
        if asserts:
            lines.append(f'  ASSERT(. <= {XIP + end:#x}, "replacement region {index} overflow")')
    lines += [
        '  ASSERT(cdb_physical_handled - cdb_physical_stock == 22, "physical continuations changed")',
        '  .forbidden 0 : { *(.data .data.* .sdata .sdata.* .bss .bss.* .sbss .sbss.* COMMON)',
        '    *(.got .got.* .iplt .rela.*) }',
        '  ASSERT(SIZEOF(.forbidden) == 0, "implicit RAM or unsupported dynamic allocation")',
        '  /DISCARD/ : { *(.comment .riscv.attributes .note.GNU-stack) }',
        '}',
    ]
    return '\n'.join(lines) + '\n'


def repack_payload(cc, build_dir, rc2):
    compiler = find_compiler(cc)
    plan = json.loads((SOURCE / 'plan.json').read_text())
    bounds = [tuple(r) for r in plan['regions']]
    build_dir.mkdir(parents=True, exist_ok=True)
    memory, unplaced = build_dir / 'memory.o', build_dir / 'unplaced.elf'
    subprocess.run([compiler, *CFLAGS, '-Os', '-march=rv32imac', '-c',
                    str(SOURCE / 'core/freestanding_memory.c'), '-o', str(memory)], check=True)
    args = [compiler, *CFLAGS, '-Oz', '-flto', '-nostdlib', '-nostartfiles',
            '-Wl,--gc-sections', '-Wl,--relax', '-Wl,--no-relax-gp',
            '-Wl,--unique=.text.*', '-Wl,--unique=.rodata.*',
            '-Wl,--entry=cdb_hook_physical', '-Wl,-Ttext=0x20030000']
    args += [f'-Wl,--undefined={name}' for name in plan['roots']]
    args += [f'-Wl,--defsym={name}={value:#x}' for name, value in plan['absolute_symbols'].items()]
    args += [str(SOURCE / 'compact' / name) for name in MODULES]
    args += [str(SOURCE / 'compact/firmware_hooks.S'), str(SOURCE / 'core/irq_guard.S'),
             str(memory), '-o', str(unplaced)]
    subprocess.run(args, check=True)
    items = []
    for s in sections(unplaced.read_bytes()):
        if not (s.flags & 2 and s.size):
            continue
        out_name = '.text.irq_guard' if s.name == '.text' else s.name
        items.append({'section': out_name, 'pattern': s.name,
                      'size': s.size, 'align': max(s.alignment, 2)})
    flat_file = build_dir / 'flat.ld'
    flat_file.write_text(render_script([items], [(0x10000, 0x18000)], asserts=False))
    flat_elf = compile_payload(compiler, build_dir, plan, flat_file)
    flat_sizes = {s.name: s.size for s in sections(flat_elf) if s.flags & 2 and s.size}
    for it in items:
        it['size'] = flat_sizes.get(it['section'], it['size'])
    for step in range(4):
        groups = subset_pack(items, bounds)
        probe_file = build_dir / 'probe.ld'
        probe_file.write_text(render_script(groups, bounds, asserts=False))
        probe_elf = compile_payload(compiler, build_dir, plan, probe_file)
        actual = {s.name: s.size for s in sections(probe_elf) if s.flags & 2 and s.size}
        if all(actual.get(it['section'], it['size']) <= it['size'] for it in items):
            break
        for it in items:
            real_sz = actual.get(it['section'], it['size'])
            it['size'] = real_sz if step == 0 else max(it['size'], real_sz)
    script_text = render_script(groups, bounds, asserts=True)
    script_file = build_dir / 'repack.ld'
    script_file.write_text(script_text)
    elf = compile_payload(compiler, build_dir, plan, script_file)
    audit_gp(elf)
    syms = symbols(elf)
    alloc = [s for s in sections(elf) if s.flags & 2 and s.size]
    plan['allocated_bytes'] = sum(s.size for s in alloc)
    plan['linked_sections'] = [
        {'name': s.name, 'address': s.address, 'size': s.size,
         'sha256': hashlib.sha256(s.data).hexdigest()}
        for s in alloc
    ]
    plan['hooks'] = [
        {'offset': offset, 'target': syms[symbol], 'link_register': rd, 'symbol': symbol, 'kind': kind}
        for symbol, offset, rd, kind in HOOK_SPECS
    ]
    plan['output_sha256'] = None
    image = assemble(rc2, elf, plan)
    plan['output_sha256'] = hashlib.sha256(image).hexdigest()
    plan['output_crc'] = f'{struct.unpack_from("<I", image, len(image) - 4)[0]:08x}'
    (SOURCE / 'layout.ld').write_text(script_text)
    (SOURCE / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    # A new placement is a candidate, not a release. Keep published metadata pinned.
    return elf, image, plan


def assemble(rc2, elf, plan=None):
    if plan is None:
        current = load_plan()
        names = {s.name for s in sections(elf) if s.flags & 2 and s.size}
        if names == {s['name'] for s in current['linked_sections']}:
            plan = current
        else:
            plan = load_release_plan(RELEASE_MANIFEST.with_name('manifest-20261021.json'))
    base, _ = patch_trns(rc2)
    if hashlib.sha256(base).hexdigest() != TRNS_SHA256:
        raise ValueError('transparent-layer base SHA-256 mismatch')
    audit_gp(elf)
    payload = [s for s in sections(elf) if s.flags & 2 and s.size]
    expected = {s['name']: s for s in plan['linked_sections']}
    if len(payload) != len(expected) or {s.name for s in payload} != set(expected):
        raise ValueError('unexpected allocated sections; possible RAM allocation or compiler mismatch')
    image, occupied = bytearray(base), []
    for section in payload:
        record = expected[section.name]
        a, b = section.address - XIP, section.address - XIP + section.size
        if a != FIXED_SECTIONS.get(section.name, a):
            raise ValueError(f'misplaced fixed section: {section.name}')
        if section.kind != 1 or section.flags & 1 or section.address % max(section.alignment, 2) or \
                not 0 <= a < b <= len(image) - 4 or \
                not any(start <= a and b <= end for start, end in plan['regions']) or \
                any(a < end and start < b for start, end in occupied):
            raise ValueError(f'invalid read-only placement: {section.name}')
        if (section.address, section.size, hashlib.sha256(section.data).hexdigest()) != \
                (record['address'], record['size'], record['sha256']):
            raise ValueError(f'compiled section differs from tested bytes: {section.name}; check toolchain version')
        image[a:b] = section.data
        occupied.append((a, b))
    for hook in plan['hooks']:
        offset, target, rd = hook['offset'], hook['target'], hook['link_register']
        if rd not in (0, 1) or not any(s.flags & 4 and s.address == target for s in payload):
            raise ValueError('hook target is not a tested executable section entry')
        if target == XIP + offset:
            if rd:
                raise ValueError('fixed component entry cannot replace a linked call')
            continue
        if not 0 <= offset <= len(image) - 8 or any(offset < b and a < offset + 4 for a, b in occupied):
            raise ValueError('hook overlaps payload or image trailer')
        image[offset:offset + 4] = struct.pack('<I', jal(rd, target - XIP - offset))
    patches = plan.get('pairing_patches', [])
    if patches:
        if patches != PAIRING_PATCHES or symbols(elf)['cdb_workspace'] != WORKSPACE:
            raise ValueError('unexpected pairing gate or workspace')
        for patch in patches:
            offset = patch['offset']
            if image[offset:offset + 4].hex() != patch['before']:
                raise ValueError('unexpected OEM pairing instruction')
            image[offset:offset + 4] = bytes.fromhex(patch['after'])
    image[-4:] = struct.pack('<I', ~zlib.crc32(image[:-4]) & 0xffffffff)
    for a, b in plan['protected_ranges']:
        if image[a:b] != base[a:b]:
            raise ValueError('startup or initializer source changed')
    expected_sha = plan.get('output_sha256')
    if len(image) != 124436 or zlib.crc32(image) != 0xffffffff or \
            (expected_sha is not None and hashlib.sha256(image).hexdigest() != expected_sha):
        raise ValueError('reproduced firmware length, CRC or SHA-256 differs from tested image')
    return bytes(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'firmware/patched/Crush80-RGB-20260618-MacLayers-RC2.bin')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/Crush80-RGB-0108-NativeHeld-20261228.bin')
    parser.add_argument('--build-dir', type=Path, default=ROOT / 'build/nativeheld')
    parser.add_argument('--cc', default='riscv64-unknown-elf-gcc')
    parser.add_argument('--repack', action='store_true', help='recompute section packing, layout.ld and plan.json')
    parser.add_argument('--verify', action='store_true', help='verify published release image from reference ELF')
    args = parser.parse_args()
    rc2 = args.source.read_bytes()
    if args.verify:
        manifest = json.loads(RELEASE_MANIFEST.read_text())
        ref_elf = (ROOT / manifest['payload']['file']).read_bytes()
        published = (ROOT / manifest['image']['file']).read_bytes()
        if hashlib.sha256(ref_elf).hexdigest() != manifest['payload']['sha256']:
            raise ValueError('reference payload SHA-256 mismatch')
        image = assemble(rc2, ref_elf, load_release_plan())
        crc = f'{int.from_bytes(image[-4:], "little"):08x}'
        if image != published or hashlib.sha256(image).hexdigest() != OUTPUT_SHA256 or \
                crc != manifest['image']['ota_crc']:
            raise ValueError('reconstructed image does not match published NativeHeld release')
        print(f'verified published release: {len(image)} bytes, SHA-256 {OUTPUT_SHA256}, OTA CRC {crc}')
        return
    if args.repack:
        _, image, plan = repack_payload(args.cc, args.build_dir.resolve(), rc2)
    else:
        plan = load_plan()
        image = assemble(rc2, compile_payload(args.cc, args.build_dir.resolve(), plan), plan)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(image)
    print(f'{args.output}: {len(image)} bytes, allocated {plan["allocated_bytes"]}/{plan["capacity_bytes"]} B, '
          f'SHA-256 {plan["output_sha256"]}, OTA CRC {plan["output_crc"]}')



if __name__ == '__main__':
    main()
