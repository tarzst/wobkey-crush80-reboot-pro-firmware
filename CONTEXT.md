# Crush 80 firmware project context

## Current result — 2026-12-28 (`v1.3.4`)

The owner's keyboard runs NativeHeld `v1.3.4` (`94381247`). This fixes the
modeled report race over USB, Bluetooth and 2.4 GHz. The owner reported
responsive simultaneous wireless key presses with no perceptible added delay.

## Previous result — 2026-12-18 (`v1.3.3`)

On NativeHeld `v1.3.3` (`2e715951`) the owner
confirmed Bluetooth re-pairing after holding Fn and the channel key.
The 2.4 GHz pairing path was verified in emulation only.

## Previous result — 2026-12-18 (`v1.3.2`)

NativeHeld `v1.3.2` (`d852d17a`) fixed RGB persistence. Fn release
schedules pending RGB changes for saving. FLOWERS_OPEN and RAIN recover
after the USB path clears their phases. The owner confirmed RGB operation
over USB, Bluetooth and 2.4 GHz. The v1.3.1 Mac Fn fix is included.

## Previous result — 2026-11-01 (`v1.3.0`)

NativeHeld `v1.3.0` was flashed on the owner's Crush 80 Reboot Pro RGB.
The exact image (`firmware/patched/Crush80-RGB-0108-NativeHeld-20261101.bin`)
has SHA-256 `3b6c6755b1a3b263d6e55c2a4415d7e91689ac43f897b3be970b236ef970de3a`,
OTA CRC `2f4f4974`, reference ELF `firmware/nativeheld/NativeHeld-20261101.elf`
SHA-256 `061883a5f06d25e8915162745f3f47289a44461445a3d1d17dc0ebe9dabdfe9f`,
size 124436 bytes (`8044 / 8132` payload bytes across 17 regions, 41 sections).
It implements full QMK/VIA layer operators (`MO`, `TG`, `TO`, `DF`, `OSL`, `TT`,
`LM`, `FN_MO13`/`FN_MO23` Tri-Layer, multi-layer `KC_TRNS`), Tap-Hold (`MT`/`LT`)
with **Quick Tap** auto-repeat and bidirectional rolling-safe **Permissive Hold**,
**Caps Word** (`Both Shifts` or `0x7C73` `CW_TOGG`), One-Shot Modifiers (`OSM`),
`KC_GESC`, held `QK_MODS` chords, dirty-layer flash persistence, and Telink B91
hardware watchdog protection (`0x8014014C = 0x0B700000` ~4.0 s, `0x80140142 = 0x80`,
cleared via `0x80140143 = 0x0C` on each main-loop pass). The earlier theory
of an RGB conflict with `gp+804 & 0x20` was disproved during the v1.3.2
and v1.3.3 investigations. Earlier `preview.1` (`7d154c51…`, `350ad5c5`) and `preview.2`
(`46c51d50…`, `239d8875`) remain in the repository and flasher allowlist
(alongside `13dadb12` as an accepted source CRC). This is a functional milestone,
not proof that every transport, interrupt and power-management case is safe.

## Milestones

1. Official WOBLAB RGB 2026-06-18 / USB release 0108: source image in
   `firmware/official/`, SHA `b1dcb56d…686da`, CRC `ca2d85dc`.
2. RC2: Windows layers 0/1, Mac layers 2/3, removal of hard-coded Mac remapping;
   retains OEM VIA buffer handling. SHA `7663f2fc…e7d88`, CRC `fe1aa4c2`.
3. Transparent-layer base: `KC_TRNS` on layer 1/3 falls back to 0/2. Reproduced
   from RC2 by `src/nativeheld/trns.py`, SHA `31722203…918b`, CRC `54ab7ac3`.
4. NativeHeld: per-position press-time latches and independent physical,
   builtin and macro owners; shared report contributions, streaming macros,
   replacement VIA commands and short interrupt guards.
5. The first NativeHeld preview exposed two VIA compatibility bugs. The app
   reads 28 bytes at macro offset 504, so rejecting a read crossing byte 512
   makes VIA report macros unsupported. Macro commit must preserve byte 511.
   The published `7d154c51…` image includes both corrections.
6. The owner authorized that exact image, flashed it, restored settings, then
   replaced five macro bindings with native `QK_MODS` and confirmed they work.
7. Public packaging preserves those exact bytes, publishes replacement C/
   assembly sources and a fixed linker placement, and reproduces the same SHA.
8. GitHub prerelease `v1.1.0-nativeheld-preview.1` was published at commit
   `42cae6a`, with the exact BIN, reference ELF, manifest and asset checksums.
   English and Russian READMEs now lead with that preview, link both releases
   and use NativeHeld in the main installation example.
9. After publication, the owner reported that the proposed BLE checks passed,
   including native chords, cold startup and sleep. This is a user-reported
   manual result, not a captured exhaustive test matrix; 2.4 GHz is not covered.

## Review — 2026-10-22

See [review findings](docs/REVIEW-20261022.ru.md). An unchanged keymap upload
was reproduced making 40 Flash program calls (10240 bytes). A cache32 payload
experiment freed 32 bytes of workspace and reduced allocated code/data by
6 bytes; it linked in the existing regions and passed limited public host-C
scenarios, but is not a flashable/released candidate. Production sources and
images remain unchanged. Public tests passed (10/10), and the original full
build reproduced the published SHA. Power-loss journal rollover and public
integration-test gaps remain review findings.

## Intermittent runtime freeze report — 2026-10-31

The owner clarified: switching lighting effects by keyboard bindings (keys,
logo, side) sometimes freezes all animation and input, requiring power off.
It occurs on USB/BLE/2.4 GHz regardless of switching speed. Connection-mode
switches work; the earlier transport-switch interpretation is withdrawn.
The owner subsequently confirmed freezes also occur without effect switching;
RGB is therefore not a necessary trigger. Idle versus typing was not separated.
No captured hardware reproduction or stock/RC2 comparison yet. A dispatch-only
instruction model completed58 effect/release-order scenarios on each of stock
and NativeHeld, but does not cover renderer/main-loop/async IRQ behavior.
See [diagnostic issue](docs/ISSUE-RUNTIME-FREEZE.ru.md). Firmware remains unchanged.

First live USB trial confirmed CRC350ad5c5 / release0108. The owner completed
effect cycles for all three lighting zones without freezing. All296 main-RGB
GET samples over295 seconds succeeded; logo/side effects were observed by the
owner, not read by this command. Input capture and a read-only keymap snapshot
were saved in the research project's rgb-freeze-20261031 directory. The second
input-only trial without GET polling also passed two cycles per lighting zone
according to the owner;108 HID reports and108 EV_KEY events were captured.
Both captures are stopped. No freeze reproduced; post-trial VIA/info responded,
CRC unchanged. No firmware or settings writes were performed by the tools.
Broaden investigation to general runtime IRQ/stack/peripheral waits, including
OEM paths; an ISR/MIE fault is a hypothesis, not a measured result.

A subsequent static and `rc2emu` runtime audit (recorded in
`docs/ISSUE-RUNTIME-FREEZE.ru.md`) mapped all PLIC vectors (`mtvec = 0x8A00`),
CSR transitions, WS2812 DMA (`0xCB30` / IRQ 23 `0x257C`), MSPI flash wrappers,
and all 500 RGB mode combinations (`0xA104` / `0xCD88`). It identified that
stock `main` (`0x40BC`) sets `0x80140142 = 0x20` without bit 7 (`0x80`,
`FLD_TMR_WD_EN`), leaving the CPU exception trap `vec[0]` (`0x2D6C`) as an
unrecovered infinite loop with `MIE = 0` despite periodic `0x80140143 = 0x0C`
watchdog clears. It also documented the two matrix scan paths selected by
`gp+133` (`Fn+H` `0x5F8D`), where `gp+133 != 0` invokes `0x130B8 -> 0x13268`
directly inside `timer0_irq_handler` (`0x2B80`).

Hardware confirmation of Watchdog recovery (`2026-11-02`, `v1.3.0` `CRC 2f4f4974`):
the owner confirmed that `v1.3.0` operates across all three connection modes
(`USB`, `2.4 GHz`, `Bluetooth`), and that when the intermittent runtime freeze
occurred again on hardware, the Telink B91 hardware watchdog reset the MCU
after ~4 seconds as configured (`0x8014014C = 0x0B700000`, `0x80140142 = 0x80`),
recovering input and lighting without toggling the power switch. Because the
watchdog is cleared inside `cdb_macro_poll` (`0x20013DF8`) on each main-loop
pass while PCLK remains active, this hardware reset proves that during the
freeze execution stops reaching `0x20013DF8` for 4 seconds while PCLK is running
(either trapped in `vec[0]` `0x2D6C` or stuck in a loop outside the main loop
body).

## Refactoring and build consolidation — 2026-10-31

- `src/nativeheld/core/`: removed 4 unused legacy headers (`physical_binding.h`,
  `stock_adapter.h`, `stock_reports.h`, `synthetic_binding.h`), trimmed unused
  legacy declarations from `via_core.h`, and consolidated all Telink B91 OEM
  GP offsets, MMIO addresses and flash layout constants into `core/oem_b91.h`.
- `src/nativeheld/compact/via_commands.c`: `keymap_write` now tracks a bitmask
  of modified 256-byte layers (`dirty`) under `vci_enter/leave` and calls
  `persist(layer)` only for changed layers, eliminating 40 redundant flash
  writes and 4 sector erases on unchanged VIA layout uploads (`REVIEW-20261022` P2).
- `src/nativeheld/compact/delta_adapter.c`: marked `valid_writer` as
  `__attribute__((always_inline)) static inline`, allowing LTO constant folding.
- `src/build_nativeheld.py` and `src/nativeheld/elf_layout.py`: integrated
  deterministic section packing (`--repack`), two-pass linker relaxation
  measurement, ELF symbol verification and `gp` instruction auditing.
  `--verify` reconstructs the published `2026-10-21` release (`350ad5c5`) from
  `firmware/nativeheld/NativeHeld-20261021.elf`, while the refactored source
  tree packs into `7563 / 7716` bytes (41 sections, 153 bytes free) and builds
  `firmware/patched/Crush80-RGB-0108-NativeHeld-20261031.bin` (SHA-256
  `46c51d50748dcef47c0e1bf2b0460bf2441e626ed8f4cf73eec2498ce6c363d0`, OTA CRC
  `239d8875`, ELF `firmware/nativeheld/NativeHeld-20261031.elf` SHA-256
  `22a7d5b3deb0c75b51ab08ab596f07b9dd6a6cd8c94cf11b605f0f9a231b2544`).
- Hardware verification (2026-10-31): the owner approved and flashed
  `Crush80-RGB-0108-NativeHeld-20261031.bin` via `tools/crush80.py`; the device
  rebooted and confirmed `CRC=239d8875` (`release=0108`). The 1024-byte keymap
  and a clean 512-byte macro slot (two-phase transaction `511:0xFF` -> data ->
  `511:0x00`) were restored and verified on hardware by the owner.
- `tests/rc2emu/` and `tests/test_nativeheld.py`: bundled standalone RV32IMC +
  XAndes emulator (`rc2emu`) and expanded public tests to 14 suites covering
  cold start (`Live`), native chords, macro flash streaming with `binding_active`
  guards, atomic reset scopes, and VIA `0x13` dirty-layer flash persistence.

## Files and architecture

- `src/build_firmware.py`: original RC2 patch builder.
- `src/build_nativeheld.py`: compile and assemble the pinned NativeHeld image.
- `src/nativeheld/compact/`: ownership, delta adapter, streaming macros, VIA
  commands and firmware binding; `firmware_hooks.S` preserves the OEM ABI.
- `src/nativeheld/core/`: shared interface headers, interrupt guard and memory
  helpers used by those modules; not a separate full firmware implementation.
- `src/nativeheld/layout.ld` and `plan.json`: verified fixed placement,
  section hashes, absolute ROM symbols and all 18 entry/reset hooks.
- `src/nativeheld/toolchain.json`: reference GCC/binutils package identities.
- `firmware/nativeheld/`: reference payload ELF and release manifest.
- `tools/crush80.py`: exact-hash OTA policy, source CRC gates and fresh-connection
  verification. Packaging/build/tests must never call its device commands.
- `tests/`: public artifact, policy and host-C behavior tests.
- `docs/NATIVEHELD.md`: validation scope, reproduction and known limitations.
- `docs/VIA-ROADMAP.ru.md`: original requirements and remaining scope.

The replacement occupies 8004 of 8132 selected bytes across 17 code regions
(including the retired stock layer handler `0x12F18..0x130B4` merged into
Region 4 `0x12C28..0x130B4`). Persistent ownership state is 420 bytes, layer
and Tap-Hold/OSM state is 32 bytes, engine metadata is 28 bytes and macro
playback cache is 32 bytes, reusing the original 512-byte macro playback object
at `0x80BE4..0x80DE4` while keeping the 512-byte VIA macro staging buffer at
`0x80DE4..0x80FE4` intact. A runtime reset preserves the in-flight binding
lease, toggled layers (`TG`) and custom default layer (`DF`); cold
initialization clears all 512 bytes. Journal scratch data uses the macro
streaming cache or live stack storage. No permanent stack reservation or image
extension is introduced. Firmware startup and initializer source ranges remain
unchanged.

## Known issues and limits

- v1.3.4 fixes the modeled sender race. Interrupt timing and radio delivery
  have not been measured on hardware.
- Separate per-transport RGB profiles were not established.
- Native chords, layers, Tap-Hold (`MT`/`LT`), `Caps Word`, and `OSM` passed the
  owner's checks across USB, 2.4 GHz, and BLE (`2026-11-02`), and hardware
  watchdog recovery (~4 s automatic MCU reset on runtime freeze) was confirmed
  on hardware. Exhaustive sleep/overflow/nested-IRQ cases remain unverified.
  Modeling is not hardware equivalence.
- The macro byte-511 fix is verified offline. Hardware backup/read-back already
  contained zero there, so it did not independently validate a fresh `0xFF` tail.
- OTA clears settings and recovery requires the OTA interface to enumerate.

## Maintenance rules

This session is scoped to Crush 80 only, per owner instruction on 2026-10-24.
Keep unrelated keyboard research outside this project and its session context.

Keep RC2 and the tested NativeHeld image intact. A firmware source change is a
new candidate, requires fresh placement/ABI/behavior checks, and cannot inherit
the previous image's hardware approval. Do not change boot/OTA or broaden the
image-size policy as a shortcut. Distinguish model evidence from hardware
observations. Record subsequent milestones and exact image hashes here.

## 2026-12-17 — issue #1, v1.3.1 (emulator and wired USB)

Rebuilt v1.3.0 byte-for-byte on WSL2 amd64 (GCC 14.2.0, binutils
2.45.50.20251209). With the captured 0108 keymap, Mac base L2 shadowed
factory `MO(1)` after a long Fn+M, including the chord to switch back.
The reporter's actual OS flag is unknown. `cdb_physical` now checks explicitly
active layers in descending order, then the effective base, then L0.
Tri-layer activation still counts the base. The existing linker layout,
18 hook targets and compiler-reported stack sizes are unchanged.

- `firmware/patched/Crush80-RGB-0108-NativeHeld-20261217.bin`: 124436 bytes,
  8050/8132 payload bytes, OTA CRC `0b43de9a`, SHA-256
  `add4d16cddd9d1dc402ffbd9f76773073b3e020e8cba4bcbff6203772a223245`.
- `firmware/nativeheld/NativeHeld-20261217.elf`: SHA-256
  `f6ff249c12c36885638722a8c932a5d84ea6eff03d12db025704f0dc32cb33d5`.
- `src/nativeheld/plan.json` pins this image. All 18 tests passed,
  including the Win → Mac → Win round trip. Offline checks covered 1024
  base/held/transparent combinations and OEM dispatch on Fn+Tab, Fn+M and
  Fn+Backspace key-down in both modes. Cold boots with RAM fills 00, 5A,
  A5 and FF reached READY with IRQs and watchdog enabled.

The owner authorized OTA from v1.3.0 and settings restoration. OTA returned
success; the restart detached USB/IP, so a fresh WSL attachment was needed
to confirm `0b43de9a` (no repeat flash). The post-OTA keymap matched the
captured factory 0108 layout byte-for-byte (`MO(1)` at position 90).
The owner confirmed Fn+Backspace in both modes and a round trip via Fn+M.

Restored the owner's four layers, 512-byte macro buffer and VIA RGB settings.
Two readbacks matched the pre-OTA backup. The owner repeated and passed the
same wired test with custom Fn at position 92 (`MO(1)` / `MO(3)`). Wireless
transports and the issue reporter's device have not been tested on this build.

## 2026-12-18 — RGB save candidate and separate wired startup defect

Local candidate based on 80620a1, OTA CRC `c06af9ce`, SHA-256
`fc7bfceb626037ec987b04503fb86519327c1340edf57edf927138e361b6c5b9`,
8086/8132 bytes. The OEM hotkeys set `gp+805 & 0x20`; the stock Fn
release at 0x13000 turned this into bit 0, scheduling the 64-byte journal
write at 0x83000. NativeHeld lost the handoff. Restored it on momentary
layer release under the existing IRQ guard. The retired macro jump table
at 0x1C2F0 hosts the 28-byte helper. No changes to startup or the renderer.
Emulated journal reload passed on RC2 and candidate, failed on v1.3.1
(all three transport selectors, both release orders and MO(1)/MO(3)).

Owner approved this image and settings restoration. Wired OTA from v1.3.1
returned success; verified CRC after fresh USB/IP attachment. Keymap,
macros and VIA RGB matched the pre-OTA backup on two reads. Owner confirmed
wireless persistence (transport unspecified). On USB after power cycling,
VORTEX (3) and TRAVERSE (12) matched the selected effect. FLOWERS_OPEN (11)
looked like COLOUR_CLOUD (2) but two VIA reads returned 11; RAIN (15)
pulsed uniformly red but two VIA reads returned 15.

On both 0108 and candidate, of IDs 0–18 only 11 and 15 seed nonzero data
in the two 112-byte buffers at gp+3396 and gp+3524 in 0xCD88. Wired startup
clears them *after* initialization (file 0x4074 and 0x4088, ILM 0x3FC4 and
0x3FD8). Wireless branches bypass those clears. With IDs injected at the
initializer, the candidate's emulated first render showed one color after
USB boot vs 92 after manual init for 11, one dim red vs 42 colors for 15.
This is separate from persistence. No additional image authorized.

## 2026-12-18 — combined Fn save + USB render fix (v1.3.2)

The running USB main loop also clears both buffers after calling 0xCD88
(ILM returns 0x4154 and 0x4164, already READY in the model). A one-time
READY fix would therefore be too early. Leave the protected startup, OTA
and initializer bytes intact. Only the two affected render paths call
the new helper, after checking the frame timer (0xA772 and 0xB01A).
If the first four phases are all zero, invoke the normal effect initializer
at 0x2000CD88 before loading brightness. The two phase patterns never
reach that state during normal animation. No persistent sentinel needed.
The 28-byte helper fits at 0x13618 and 0x136E4 by sharing the physical
continuation code and moving the VIA trampoline to 0xCD26.

`firmware/patched/Crush80-RGB-0108-NativeHeld-20261218.bin`, 124436 bytes,
8102/8132 payload, CRC `d852d17a`, SHA-256
`47b6da37c37bfc507846d2238c152b1868af8e1232642049065360cdcc589c90`.
ELF SHA-256 `0ddfbc474219c22b7cf4169600359f68edbdcc9df1f1b70bd55b943ded3791d5`.
Two builds matched. The render regression failed for 11 and 15 on both
0108 and `c06af9ce`, passed on this candidate. Compared 195 frames per
effect with manual selection on the first candidate, including wraparound:
same pixels and phase buffers for all three mode selectors, one reseed
after clear, none when already seeded. Other IDs matched for three frames.
Cold boot with four DLM fills, VIA SET/GET through the relocated trampoline,
Fn journal reload, 18 candidate tests and OTA dry run passed.

Owner approved the combined candidate and backup/restore. Wired OTA from
`c06af9ce` returned explicit success. USB/IP disconnected on reboot; fresh
attachments confirmed `d852d17a` twice. Factory keymap matched the 0108
baseline. Restored the pre-OTA layout, macros and VIA RGB (RAIN, ID 15);
two reads matched the backup. Detached to Windows. Owner confirmed the
wired reconnect check for RAIN and Fn-selected FLOWERS_OPEN passed on
`d852d17a`. The owner then confirmed Bluetooth and 2.4 GHz on this image.
Packaged the same image and ELF for v1.3.2. All 20 tests passed, including
source reproduction, release metadata, RGB regressions and flasher policy.
The intermediate candidate is excluded from the release allowlist.

## 2026-12-18 — wireless pairing hold (v1.3.3)

The owner could select Bluetooth but could not re-pair. From v1.2.0 through
v1.3.2 the OEM timer reset every tick because the replacement layer handler
did not set `gp+804 & 0x20`. Three instruction changes in `pairing_patches`
read the four NativeHeld hold counters and keep the unrelated reset path
disabled. The ELF is identical to v1.3.2. Only those instruction sites and
the CRC trailer differ in the image.

`firmware/patched/Crush80-RGB-0108-NativeHeld-PairHold-20261218.bin`
has SHA-256 `4ac22516b72b93a33252f7a7e2e1c72a115c635e93e0192b70eac9d2d0fdc95f`.
Wired OTA from `d852d17a` returned success. After USB/IP disconnected on
restart, two fresh attachments confirmed `2e715951`. Restored the latest
VIA keymap, macros and RGB settings and verified two matching reads.
The owner confirmed Bluetooth re-pairing. The emulator checks the pairing
request for all four channels, not the over-the-air exchange.

## 2026-12-28 — USB sender candidate (offline)

On v1.3.3, releasing A from the matrix while the USB sender was copying A+B
could leave A held at the host. The report in RAM already contained just B,
but the sender cleared the dirty flag for the new state. The regression test
uses the OEM FIFO loop at `0x2000cc30`, with the matrix dispatch requested
after each byte. The eight cases failed on v1.3.3 and passed on the candidate.

Six fixed sections reuse the call/ack blocks and old retry tails in
`0x1b624..0x1b77e`. The guard saves MIE in the spare word at `0(sp)` and
restores it after a single endpoint attempt and conditional acknowledgement.
The endpoint has no wait loop. Busy reports stay pending. Mouse movement is
consumed only on success. The longest observed masked path was 154 modeled
instructions (NKRO); hardware latency has not been measured. The scanner,
wireless senders, reset hooks, startup and OTA paths are unchanged.

Candidate `build/Crush80-RGB-0108-NativeHeld-USBGuard-20261228.bin`:
CRC `4e7f69d4`, SHA-256
`aa32607a1846d0ea50088cccadebe224c333e28e13e28bed9526d858faae2d1e`.
`build/usb-check/payload.elf` SHA-256
`61855d99d7dd65f65b5c7c8bd33fe53f530f73600f820ab2c0eaa3c40636f4fd`.
Two builds agreed. The new sections use 136 of 158 bytes inside the sender;
the original 8102 payload bytes are identical. Offline sweeps covered 1013
instruction boundaries across five report types with ready/busy endpoints
and 1024 no-IRQ comparisons against v1.3.3. The live Tap-Hold test now
finishes the current loop iteration before synchronous input and lets the
main loop handle timeouts, avoiding re-entry into a paused `check_pending`.
Release fixtures remain pinned to v1.3.3.

## 2026-12-28 — USBGuard installed

Owner approved `4e7f69d4` and backup/restore. The local flasher allows this
exact candidate from v1.3.3 and a return to v1.3.3. The wired OTA from
`2e715951` succeeded once. USB/IP detached during reboot; two fresh USB
connections reported `4e7f69d4`. The post-OTA keymap matched factory 0108.
Restored the current VIA macros, layout (20 changed chunks) and RGB settings.
Two readbacks matched the pre-OTA backup. Detached to Windows. Physical
typing and latency still need checking; the IRQ race was modeled offline.

## 2026-12-28 — BLE and 2.4 GHz report queue

Owner reported normal operation so far on USBGuard. In the model both
wireless senders still lost the A release when interrupted between copying
A+B into the queue and clearing the pending bit. The queued reports stopped
at A+B despite the live buffer showing B alone. This is a producer-side
reproduction; the emulator does not model radio delivery or host reception.

ReportGuard keeps the tested USB code byte-identical. Ten HID call sites
share a guard around enqueue (`0xc794`) and acknowledgement. The producer
leaves flags and mouse movement pending on a full queue. It restores the
previous MIE before the activity update (`0x9240`). Keepalives, consumers
and radio service are unchanged. The wrapper uses 16 extra stack bytes.
The new sections use 184 of 216 bytes in the existing sender code.
Observed masked intervals: 63–132 instructions on success, 21–25 on full.

`build/Crush80-RGB-0108-NativeHeld-ReportGuard-20261228.bin`: CRC `94381247`,
SHA-256 `21adda8ce3c2e8affb2322f95d2e54e25b34361332e183d757dca9d6237811bf`.
`build/report-check/payload.elf`: SHA-256
`d2c260c78156a1262d35eefaf784c424e97117fefd74f35112683d521aa8567e`.
Two builds matched. Both senders now queue A, A+B, B. Offline checks covered
1858 interrupt positions, 3072 no-interrupt comparisons against USBGuard,
full queue retries, producer index wrap and four cold-start RAM fills.
The candidate flasher only permits this image from USBGuard and supports
rollback to USBGuard. Physical radio testing and release packaging pending.

## 2026-12-28 — ReportGuard installed

Owner approved the backed-up upgrade from `4e7f69d4` to `94381247`.
The single wired transfer returned OTA success. USB/IP disconnected on
reboot; two fresh connections confirmed `94381247`. Factory keymap matched
the 0108 baseline. Restored macros, 20 changed keymap chunks and the latest
RGB settings. Two reads matched the pre-OTA backup. Returned to Windows.
The owner confirmed simultaneous wireless input without noticeable added
latency. No separate result was reported for each wireless transport.
The v1.3.4 files use the installed image and matching ELF. The public
flasher omits the intermediate build and permits rollback to v1.3.3, RC2
or official 0108.

## 2026-12-28 — experimental per-key USB lighting (offline)

`feat/per-key-rgb` starts at v1.3.4. See `docs/PER-KEY-RGB.ru.md` for
the SignalRGB plugin, C8 v1 protocol, memory ownership and model limits.
`src/build_perkey.py` overlays the pinned v1.3.4 binary. Two builds of
`build/perkey/emulator.bin` matched: 124436 bytes, CRC `ac97b4fa`, SHA-256
`f69774642c196a2479f4e62a1304d2fdb23d74f10f6ca3e4a0912eadc6ebadea`.
Both palette readers, all 19 effect IDs, the USB receive and reply paths,
recovery from incomplete frames and the LED driver's GRB symbols were
checked in emulation. A separate model run handled 32 frames with concurrent
key events in about 1.08 simulated seconds, then timed out to hardware
control. This is not a physical throughput measurement. No hardware tests,
OTA allowlist changes or release approval for this build.

## 2026-12-28 — C8 v1 installed on the owner's board

The owner approved the exact `ac97b4fa` image, plugin installation and
settings restore. Closing SignalRGB freed USB for WSL. Backed up v1.3.4
twice with identical reads. A local flasher copy allowed only this image
from `94381247` and the reverse rollback. The single OTA transfer returned
success; USB/IP dropped on reboot. Fresh connections confirmed `ac97b4fa`
and the stock 0108 keymap. Restored macros, 20 keymap chunks and RGB;
two reads matched the backup. The keyboard answered the C8 v1 capability
probe on wired USB with the exact expected 32 bytes. Returned the board
to Windows, installed `signalrgb/Crush80.js` and restarted SignalRGB 2.5.86.
The owner confirmed working presets and desktop capture. The SignalRGB graph
showed about 20–30 FPS, most recently 23 FPS. Physical LED refresh rate and
input latency were not measured. Closing SignalRGB restored onboard effects.

Added a plugin-only Lighting Control selector (SignalRGB / Keyboard) and
installed it with SignalRGB closed. The mock checks startup in Keyboard
mode, negotiation on entry into SignalRGB, and a single release followed by
silence on return to Keyboard. All 31 tests passed. The owner confirmed
that switching control in both directions works while SignalRGB stays
open in Windows. Firmware remains `ac97b4fa`.

## 2026-12-28 — SignalRGB Performance Mode

The owner's pre-Turbo inspector screenshot for Neon Shift shows 21 current
FPS, 13 ms mean frame time and 32 ms mean delay, 92 named LEDs and no
active conflicts. The plugin now offers Normal (default) and Turbo. Turbo
requests `setFrameRateTarget(60)` only after negotiation. Reverting to
Normal, releasing control or losing acknowledgments restores a ~30 ms wait
with target 33. Installed the plugin update with a backup. The 31 tests
passed, including mock checks of timing changes and packet continuity.
The owner's Turbo screenshot on the same Neon Shift effect shows 33 current
FPS, 13 ms mean frame time and 15 ms mean delay. The 60-second plot stays
near 33 FPS. These are plugin readings; simultaneous typing under Turbo and
physical LED timing remain unverified.

Added and installed the optional Extreme target (120 FPS) in the plugin
only. Normal remains the default. All 31 tests passed, including transitions
between targets, packet sequence continuity and continued streaming if the
host throws on the requested target. The owner typed for a minute in
Extreme with Neon Shift. Inspector plugin CRC `3f481f1e` matches the
installed Extreme-capable JS. The graph stayed near 33 FPS with 13 ms mean
frame time and 15 ms mean delay, matching Turbo. The cause of the unchanged
wait is undetermined. The owner reported that typing felt the same as with
SignalRGB off. No input latency or key loss measurements were taken.

## 2026-12-28 — NativeHeld v1.4.0-preview.1

The local `feat/per-key-rgb` preview packages the installed `ac97b4fa`
image unchanged. `firmware/nativeheld/manifest-perkey.json` records the
v1.3.4 base, preview, overlay ELF and plugin. `src/build_perkey.py --verify`
reconstructs it offline. A fixed object basename removes GCC temporary
filenames from the ELF string table. Independent builds matched for both
the binary and ELF. The v1.3.4 manifest and payload remain unchanged.

The plugin defaults to Turbo, retains Normal and maps stale test selections
to Turbo. The Windows copy was updated and verified on disk (plugin CRC
`c4972319`). The earlier hardware runs tested both lighting controls and
the 60 FPS target; loading this final plugin revision still needs confirmation.
Only the exact v1.3.4 ↔ preview pair was added to the flasher. Each dry run
generated 2595 reports. The downgrade has not been performed on hardware.
All 33 tests passed with GCC and QuickJS. A separate run of 13 NativeHeld
behavior tests against the preview also passed.

## 2026-12-28 — Windows Dynamic Lighting, emulator experiment

`feat/windows-dynamic-lighting` starts at `v1.4.0-preview.1`. The initial
experiment built in a temporary directory, returned bytes to rc2emu, and
deliberately left the old CRC invalid. The first hardware candidate below
changes the interface assignment and produces a pinned OTA image.

Separate LTO size probes of the NativeHeld payload measured 8422 bytes
as shipped, 8212 without text, 8066 without text and delay parsing, and
6892 without playback. These are code size estimates; the 8066-byte
variant exceeds one fixed region and would require relocation. Shortening
the 512-byte VIA macro bank would mainly save data space. In the emulator
only, `cm_step`, the playback portion of `cdb_macro_poll` and `macro_emit`
provide 1364 bytes; the new code occupies 1044 of those bytes. The poll
still handles pending tap/hold decisions, IRQ restoration and watchdog.
Macro playback is disabled. The VIA storage paths remain; the inactive
engine/cache holds temporary EP0 data. A VIA upload invalidates an
incomplete transfer. A 512-byte VIA upload and readback during lighting
updates matched with the flash read/program routines stubbed in rc2emu.

`src/lamparray.S` and `src/lamparray.py` compact the sparse OEM 0x5cxx
dispatch table and extend the interface 2 report descriptor from 193 to
497 bytes. Feature IDs 7–12 implement HID Lighting and Illumination
(USB HUTRR84). The 92 key LEDs use estimated positions. USB LampArray
control takes precedence over C8 until autonomous mode or disconnect.
Staged RGBI changes become visible on UpdateComplete. The existing
status indicator path remains. Physical LED positions, host acceptance,
USB transfer timing, Windows suspend/resume and the behavior of the
Windows HID/OTA interfaces require further validation.

41 tests passed including eight EP0/overlay tests; a separate run of
16 existing behavior tests against the experiment also passed. The
cold-start chord test now reaches a main-loop boundary before checking
MIE; the simulated time slice could end inside the guarded poll at
0x20013e4a. Two builds matched. The preview.1 verifier still reports
`ac97b4fa`.

## 2026-12-28 — LampArray hardware candidate, awaiting authorization

`python3 -B src/lamparray.py` with RISC-V GCC builds
`build/lamparray/Crush80-RGB-0108-NativeHeld-LampArray-20261228.bin`
(124436 bytes, CRC `0f7ea785`, SHA-256
`02ed7090e7a901120d1b55b01a03ffbfee45df20d07cc2de04fe7950ef567f2e`).
Two builds matched including `lamparray.elf`. The local flasher allows
only the exact preview.1 ↔ candidate transition. Both directions require
working USB/OTA and reset settings. No device access or installation yet.

The new LampArray collection is now on interface 3 to keep the entire
interface 2 report descriptor (OTA, keyboard, system, consumer and mouse)
identical to preview.1. Interface 3 retains its original 37-byte report
descriptor prefix and gains 304 bytes. The HID descriptor length is updated
at RAM configuration offsets 107–108. Lighting uses EP0 Feature reports
only, with no writes to the vendor interrupt OUT endpoint. The emulator
checks the original OTA feature response, interrupt OUT isolation, exact
and padded feature requests, and transport gates. No Windows host or USB
timing validation yet. Switching off autonomous mode gives Windows priority
over SignalRGB; reselect software lighting in the plugin after releasing
Windows control. VIA macro storage remains available; playback is disabled.

### 2026-12-28 — LampArray USB installation and Windows discovery

With owner approval, backed up preview.1 (`ac97b4fa`) and installed
`0f7ea785` once. OTA acknowledged success. USB/IP disconnected at reboot;
two fresh connections verified the candidate CRC. The first post-OTA map
matched the factory map. Restored the owner's VIA map, macro data and RGB
settings, and verified two matching reads. Returned the board to Windows.
All nine HID collections reported OK, including `MI_03&Col02` with
`HID_DEVICE_UP:0059_U:0001`. Windows `LampArray.GetDeviceSelector()` and
`DeviceInformation.FindAllAsync` found one enabled array, `Crush 80`.
The owner then confirmed that Windows Dynamic Lighting controls the physical
keyboard over USB. Windows Settings showed `Crush 80` with Dynamic Lighting
enabled and Rainbow selected. The owner reported no issues in follow-up
use. Settings also showed Solid Color and a background priority list with
Windows above SignalRGB. In a follow-up test with the plugin set to
`Keyboard` (direct C8 streaming off), the Windows effect remained active
even with SignalRGB prioritized. No SignalRGB effect via LampArray was
observed in this setup. Keep the direct plugin for SignalRGB. Individual
LED positions and timing remain unverified.

### 2026-12-28 — v1.4.0-preview.2 packaging

The preview.2 image is byte-identical to the tested `0f7ea785` candidate.
`src/lamparray.py --verify` reconstructs both previews without GCC. The
preview.1 firmware is unchanged; its manifest in this tree references the
shared, updated C8 plugin. `Keyboard / Windows` stops direct streaming and
the previous `Keyboard` setting is still accepted. The plugin declares the
keyboard category and links to original 1024×1024 PNG artwork at the tag.
The controller table, macro playback limitation, upgrade and rollback are
documented in `docs/DYNAMIC-LIGHTING.md` and `docs/DYNAMIC-LIGHTING.ru.md`.

### 2026-12-28 — NativeHeld v1.4.0

One release target: Windows Dynamic Lighting + SignalRGB, identical to
preview.2 (`0f7ea785`, 124436 bytes). No reflash is needed for preview.2.
The versioned plugin artwork URL now points to the stable tag. The supported
path remains v1.3.4 → preview.1 → v1.4.0 and the reverse for rollback.
VIA macro playback is unavailable on v1.4.0; preview.1 remains the option
for users needing both SignalRGB and macro playback. No additional hardware
tests or changes to the firmware were made for this release.

### 2026-12-28 — VIA / SignalRGB conflict (offline candidate)

On v1.4.0, usevia.app received `f4 80 4b ... 43 38 01 5a` on EP4 while
waiting for GET_PROTOCOL_VERSION. Reproduced in rc2emu using the last
fragment of a C8 frame. There is a second collision after a valid handshake:
`gp+812 & 8` makes the USB main loop poll only `0x2000d968`, bypassing the
C8 handler at `0x2000d664` and sending VIA fallback replies for RGB data.

The candidate appends a vendor collection (FF38:0080, report 13) on USB
interface 3 alongside the existing OEM and Windows collections. Six 64-byte
EP5 OUT packets carry 46 RGB bytes each. Probes and complete frames get
an 8-byte echo of the header on EP3. VIA stays on interface 1, EP6/EP4.
The USB version request stays in the normal main loop; radio flags are
unchanged. The candidate drops legacy C8 packets on EP6, including probes.
Use `signalrgb/c8usb/Crush80.js` only with this candidate. The normal
`signalrgb/Crush80.js` remains the plugin for v1.4.0 and preview.1.

`src/c8usb.py` builds `build/c8usb/c8usb.bin`, CRC `29740187`, SHA-256
`01a12c2b856abe08be0db95afb7e6b9f65f2e458fca0d260f259df418b62c622`.
Allowlisted locally only from `0f7ea785`, with rollback to that image.
Tests cover simultaneous OUT packets, separate replies, keymap and macro
reads, keymap writes, Windows priority and a replay of plugin output.

### 2026-12-28 — C8 USB hardware check

The owner authorized the `29740187` image and plugin update. Two matching
backups preceded the OTA. The keyboard reported OTA success, then USB/IP
disconnected at restart. Two fresh attachments confirmed the new CRC.
Restored the keymap, macro storage and lighting settings; two full reads
matched the backup. Eight C8 v2 probes were sent with the reply still
pending when issuing GET_PROTOCOL_VERSION. All eight VIA replies began
`01 00 0b` and each separate C8 response echoed the expected serial.
Windows reported ten healthy HID collections, including FF60:0061,
FF38:0080 and 0059:0001. Installed the candidate plugin (CRC32 `e8c90c75`)
after backing up the previous version. The probe check did not stream
colors. SignalRGB loaded the new plugin and the owner confirmed that
usevia.app opened the keyboard normally while SignalRGB was running.
Concurrent layout writes during live effects have only been tested in
the emulator.

### 2026-12-28 — NativeHeld v1.4.1

Packaged the tested `29740187` binary and matching C8 v2 plugin unchanged.
`python3 src/c8usb.py --verify` reconstructs the image offline using the
preview.1 base and the v1.4.1 ELF. The flasher accepts only v1.4.0/preview.2
(`0f7ea785`) as the source and only that same image as the rollback target.
The older C8 v1 plugin stays in the archive for those earlier images.
All 53 local tests passed with GCC and QuickJS; both OTA dry runs produced
2,595 reports of 64 bytes each. No additional device writes.

### 2026-12-29 — Full-board RGB (emulator only)

`src/fullboard.py:prototype()` links an in-memory overlay on the same base
as v1.4.1. No flasher changes. The LED driver at `0x158ec` consumes 327 RGB
bytes and expands 109 pixels to GRB. The two side groups are IDs 92–97 and
98–103; the badge lookup is 108 down to 104. Left/right assignment, ordering
and physical positions are provisional. LampArray uses Accent and Branding
purposes, keeping the first 92 lamp attributes unchanged.

`signalrgb/fullboard/Crush80.js` uses C8 v3: six 64-byte EP5 reports with
four header bytes (ID 13, command, little-endian serial), 56 bytes of data
and `43 38 03 5a`. Each color plane holds 109 values and three padding
bytes. EP3 echoes eight bytes on probe and completion. Firmware limits
the extras to 63 per channel, matching `0x94e0`. Only ordinary logo/side
effects are bypassed while streaming (`0xb868`, `0xb300`). Status flashes
can override the logo and the last published color returns afterwards.

The overlay uses 2,442 of 2,596 bytes across the fixed slots. The first
scratch bank now uses bytes 92–111 for frame data/padding and 112–126
for a copy of the displayed badge. No OEM accesses to that gap were seen
in boot or effect traces. This is an inference about unused RAM; check
other paths before any hardware trial. No physical timing or power tests.

57 local tests passed including GCC and QuickJS; five additional LampArray
regressions passed against the prototype. Compared three frames for each
of 500 stock effect combinations to v1.4.1. Verified 35 streaming frames
with typing, 210 concurrent VIA version requests, and timeout. No device,
Windows plugin installation, or release changes.

### 2026-12-29 — Full-board RGB hardware candidate (offline checks)

The local candidate is 124,436 bytes, CRC `a69137ca`, SHA-256
`90da91062651ee0a42d9977a25598d8965da9599c5178ea458e9365db7100836`.
The overlay uses 2,446 of 2,596 bytes. Restoring the config pointer before
the decoration pass keeps the OEM fallback valid if a key event cancels
host ownership between passes. Both protected regions match v1.4.1.
The local flasher permits this exact image only from v1.4.1 (`29740187`)
and permits only v1.4.1 as its rollback. Both dry runs produced 2,595
64-byte packets each.

The two startup PC-relative address pairs at file offsets `0x276` and
`0x294` resolve to `0x8096a` and `0x80970` in the first ILM copy. Only
the startup BSS clear touched `0x81520..0x81543` in the stock boot trace.
Tests monitor accesses and guard bytes around the three color planes.
60 tests passed with GCC and QuickJS, plus 16 existing checks run against
this image. Verified 35 full frames alongside 210 VIA version replies
and 35 press/release pairs in the emulator.

The new plugin's LED Check setting defaults to Off. Zones assigns red
and green to the two sides and blue to the logo. Chase steps through the
17 LEDs every 500 ms. Physical order, timing, power and compatibility
with unobserved OEM RAM use remain unverified. No hardware changes yet.

### 2026-12-29 — Full-board RGB wired installation

With owner approval, saved two matching settings reads and the previous
plugin, then flashed the candidate once from v1.4.1 over wired USB.
The keyboard acknowledged OTA success. USB/IP detached on reboot;
two fresh connections confirmed CRC `a69137ca`. Verified the post-OTA
factory keymap, restored macros, 20 keymap chunks and RGB, and checked
two complete readbacks against the private backup.

The physical device reported 109 lamps in feature report 7. Four C8 v3
probes interleaved with VIA version queries returned the expected
independent replies. Windows reported all ten HID collections OK after
detach. Installed the matching 7,500-byte full-board plugin. The
SignalRGB log confirmed it loaded. The owner reported that the logo
and both side strips followed the expected screen colors on the layout.
Keep the current mapping. Individual LED order remains unverified.

### 2026-12-29 — Windows Dynamic Lighting purpose test

On `a69137ca` the owner saw only keys change between Windows solid blue
and rainbow; the badge stayed red and the sides stayed dark. Read-only
WinRT queries showed all 109 lamps with the advertised coordinates.
`GetIndicesForPurposes` returned 0–91 for Control, 92–103 for Accent,
104–108 for Branding. A host updating only Control reproduces the symptom
when acquiring a dark edge and red badge. The system effect's actual
outgoing reports have not been captured.

`src/fullboard.py --unified` builds a second local test, `fd280b1b`
(SHA-256 `85b401b26160960bb445f539f724485e6364180a3d7dc455e58e53fcfda10b9f`).
Only 16 bytes before the CRC differ, in the extra-lamp attribute handler.
All 109 lamps now report Control, with unchanged positions and no new
key bindings. Purpose-based apps lose the separate Accent and Branding
filters. The installed SignalRGB plugin is unchanged. 62 tests and 16
additional regressions passed, including an emulated Control-only host.
Allowed path: `a69137ca` to `fd280b1b`, rollback to v1.4.1.

With owner approval, took a fresh verified backup and flashed `fd280b1b`
once. OTA acknowledged success; USB/IP detached during the restart.
Two fresh connections confirmed the CRC. Verified the factory keymap,
restored macros, 20 keymap chunks and RGB, and verified two complete
readbacks. VIA returned `01 00 0b`. A subsequent C8 probe timed out.
Dynamic Lighting was enabled; the emulator confirms that the Windows
owner suppresses probe replies, but ownership during the physical probe
was not measured. The installed plugin was left unchanged and closed.

Back in Windows, all ten HID collections reported OK. WinRT returned
109 Control indices (0–108), zero Accent and zero Branding.

### 2026-12-29 — Windows effects depend on the port

On `fd280b1b` the built-in Windows effects still changed only the keys
on the original USB port. With permission, a foreground Windows app
tested `LampArray.SetColor` (all blue) and `SetColorsForIndices` (all
109 indices: yellow keys, red and green edges, magenta badge). Both
worked on that port, confirmed visually by the owner. No WSL color test
was necessary. On returning to Windows effects, the badge turned red
and the sides went dark again.

The owner confirmed that the Windows rainbow worked across all zones
on a second physical USB port with the same firmware. On returning to
the original port the problem persisted, even with WindowsLighting
first in background priority on both ports. Windows has distinct
per-port lighting profiles; stale state in the original port's Windows
controller is plausible but unproven. Neither a new firmware change
nor a driver or profile reset was made. The purpose change alone did
not solve the issue.

The owner confirmed that restarting Windows restored the built-in
effect across all zones on the original port with `fd280b1b`. Recommend
a Windows restart if an upgrade from 92 to 109 lamps leaves the sides
and badge out of the effect. The precise cause remains unconfirmed.

The owner also confirmed that SignalRGB desktop capture worked across
the keys, side strips and logo on `fd280b1b` after switching away from
Windows Dynamic Lighting. This was a visual check on one wired board;
the order of individual LEDs within each zone was not checked.

### 2026-12-29 — NativeHeld v1.5.0 Full Board RGB

The release uses the tested `fd280b1b` image, the unified Control ELF and
the same C8 v3 plugin. `src/fullboard.py --verify` reconstructs it offline.
The public flasher allows v1.4.1 (`29740187`) → v1.5.0 and the reverse.
Both direct transitions were checked offline; the test board reached
v1.5.0 through the intermediate image `a69137ca`, which is excluded from
the public allowlist. All 63 tests passed with GCC 14.2 and QuickJS.

### 2026-12-30 — Combined Windows LampPurposes, wired test

Built `d9059e31` (SHA-256 `3fadcedf7ce3c33ed1bf59a3e9c28bb25797de0e44c3af9f2546ee06211fdc05`).
Compared with v1.5.0 only 19 bytes in the Feature 9 handler and the OTA CRC
changed. Keys retain Control (1); edges add Accent (3), logo adds Branding
(5). The C8 v3 plugin and protocol are unchanged. All 66 tests passed with
GCC and QuickJS, plus six Full Board tests run on the candidate.

With approval, updated one keyboard from `fd280b1b`, verified the new CRC
on two fresh connections and restored the VIA map, macro storage and RGB
settings with two matching readbacks. Windows returned 109 Control indices,
Accent 92–103 and Branding 104–108 via GetIndicesForPurposes. The owner
confirmed the foreground test using only those selections (all blue, then
green sides, then red logo) and the Windows background effect on all zones
after exit. No SignalRGB hardware retest or hardware rollback in this run.

### 2026-12-30 — NativeHeld v1.5.1

Packaged the same `d9059e31` firmware and ELF with the unchanged v1.5.0
SignalRGB plugin. The flasher allows v1.5.0 ↔ v1.5.1. Run
`python3 src/lamp_purposes.py --verify` to reconstruct the image offline.
All 67 release tests passed with GCC and QuickJS, including a byte-for-byte
comparison of the rebuilt firmware and ELF with the packaged files.

### 2026-12-30 — SignalRGB via Windows Dynamic Lighting on v1.5.1

On the same wired board, SignalRGB 2.5.86 detected Crush 80 after restarting
with an empty custom plugins folder. Windows Dynamic Lighting was enabled,
SignalRGB had first background priority and Disable on Supported Devices
was off. Inspector explicitly reported Windows Dynamic Lighting, 109 named
LEDs and N/A for plugin, CRC, source and FPS. The owner confirmed Screen
Ambience on the keys, both strips and logo. No physical timing comparison
was made. Recommend this path on Windows 11; keep C8 v3 as an optional
direct USB path for LED Check and Performance Mode.

### 2026-12-30 — LampArray throughput experiment, offline

Windows and plugin-free SignalRGB animations stalled on v1.5.1. The owner
confirmed both working on the separate 66,667 µs candidate (`309c33fa`).
Keep that image available for rollback. The WinRT wave ran at 60 ms per
call and stalled at ~48 ms on v1.5.1. Actual Windows USB requests were
not captured. There is no measured hardware frame rate for this experiment.

`python3 -B src/lamp_fast.py` builds the 33,333 µs test image `89c29ded`
(SHA-256 `7fb45d7264a5252e48fd61126478119b9b5dce5a272ca6ff30bdf3292df1641a`).
Feature 10 carries up to 22 RGBI updates in 135 bytes. For a dense frame
the host can send 5 SET requests instead of 14, including the partial
21-lamp final batch. The OEM 8-byte FIFO still needs 95 setup/data/status
events versus 126. The ascending-ID fast path skips redundant comparisons
while arbitrary order and duplicate checks remain supported. Original
Feature 7 and 9 metadata matches v1.5.1. Control, Accent, Branding, VIA,
OTA, and the C8 v3 plugin protocol are retained.

The SET buffer occupies DLM `[0x82801,0x82888)` after the OEM static area
ending at `0x82800`; initial SP is `0xa0000`. Its bytes are consumed only
after the complete transfer. No other CPU users appeared in the startup
and workload traces. The emulator cannot rule out hardware DMA conflicts.
The OEM startup, protected regions and USB interfaces 0–2 are unchanged.

Offline: 100 frames with sequential, shuffled and descending IDs reached
the expected GRB output with 500 VIA replies and 100 key presses. Four
initial DLM fills reached READY. An ordered frame used 18,180 emulated
EP0 handler instructions vs 24,643; a separate run feeding queued events
through the main loop took ~61k vs ~81k instructions per frame. Neither
models host scheduling. Windows recognition of the larger Feature report,
batch size actually used, and sustained animation still require a board.
Only `309c33fa` ↔ `89c29ded` is allowed for the new test pair.

### 2026-12-30 — 22-slot candidate installed

After explicit owner approval, backed up the current settings and flashed
`89c29ded` once over wired USB from `309c33fa`. The keyboard acknowledged
the OTA. USB/IP detached during the reboot, so two new attachments verified
the CRC and the 33,333 µs Feature 7 value. Restored VIA macros, keymap and
RGB; two complete readbacks matched the backup. Windows reported ten
healthy HID collections and WinRT returned 109 Control, 12 Accent, 5
Branding and a minimum interval of 33.333 ms. The owner reported that
animations ran without freezing and appeared smoother. No physical refresh
rate measurement or separate timing results for each application.

### 2026-12-30 — NativeHeld v1.5.2

Packaged the hardware-tested `89c29ded` image and its original ELF as
v1.5.2. The public flasher permits v1.5.1 (`d9059e31`) ↔ v1.5.2 and
excludes the intermediate 15 Hz build. Both release transitions were
checked offline. The optional SignalRGB plugin is unchanged.

### 2026-12-30 — Indicator priority candidate (offline)

On v1.5.2 BATTST (0x7f0f) sets gp+808 bits 0/1, but the external renderer
skips the battery pass. Both key edges also restart the OEM effect, losing
a direct C8 stream. Win Lock can leave a white key on a static host frame
even after unlocking. Reproduced in rc2emu with the published binary.

`src/indicators.py` builds candidate `4b26232d` (SHA-256
`fb2df1869fd6c2dbe87ca93b13b34f6d9305f94be2512f9729bd408f88fcb317`).
Only the indicator paths and the CRC change from v1.5.2. The key handler
preserves active streams. Ordinary LED submission saves 44 bytes of the
committed frame on the stack, applies Scroll Lock, Win Lock, USB and the
battery gauge in that order, encodes the GRB frame, then restores the saved
pixels before DMA starts. The row takes precedence over the USB flash on 5.
Caps Lock and temporary logo colors retain their own OEM path. The charging
wave uses the existing OEM routine. No new persistent or global RAM fields.
Maximum simulated stack depth of the submission call increased from 32 to
80 bytes. Host scheduling, IRQ timing and physical LEDs remain unverified.

79 tests passed with GCC and QuickJS. Additional checks on this image:
24 applicable prior regression tests, four cold-start RAM patterns, 576
autonomous transport/lock combinations and 808 battery cases compared to
v1.5.2. Fifty shuffled LampArray frames with 250 VIA replies and 50 taps
preserved the committed pixels; encoded output matched the reference through
five holds including a transition to charging. C8 and LampArray can take
over and relinquish control during a hold. Checked offline OTA packetization
both ways. Local flasher only permits `89c29ded` ↔ `4b26232d` for this test.

### 2026-12-30 — Indicator priority installed for testing

With owner approval, backed up the v1.5.2 VIA state twice and flashed
`4b26232d` once. The keyboard acknowledged OTA success. USB/IP disconnected
on reboot; two fresh connections confirmed `4b26232d`. The reset map
matched the factory baseline. Restored macros, 20 keymap chunks and RGB
settings, saved and verified the complete state against the backup twice.
LampArray still reported 109 lights and a 33,333 µs minimum interval.
Returned the device to Windows. The owner confirmed the battery indication
fix on this board with external lighting active. No separate results were
reported for each controller or for the lock indicators.

Packaged the exact tested image and ELF as v1.5.3, CRC `4b26232d`. The
flasher permits v1.5.2 ↔ v1.5.3. Rollback was checked offline. The optional
USB plugin is unchanged. All 80 local tests passed with GCC and QuickJS.
