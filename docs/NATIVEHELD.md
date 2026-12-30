# NativeHeld — 2026-12-30 (`v1.5.3`)

For [Windows Dynamic Lighting and SignalRGB](DYNAMIC-LIGHTING.md), use
v1.5.3 (`4b26232d`). On Windows 11, SignalRGB can use the standard
LampArray interface without a custom plugin. The optional
`signalrgb/fullboard/Crush80.js` plugin uses C8 v3 directly. All 109 LED
addresses retain Control. The Feature 9 handler also sets Accent on the
side strips and Branding on the logo. LampArray, C8 v3 and VIA
use separate HID collections. The firmware builds on the v1.3.4
runtime below through [preview.1](PER-KEY-RGB.md). The LampArray overlay
replaces VIA macro playback; storage and editing remain available.

v1.5.3 keeps the host stream active on both edges of `BATTST` (`0x7f0f`).
`src/indicators.S` saves 44 bytes of the committed RGB buffer on the stack,
overlays Scroll Lock, Win Lock, USB status and the battery gauge for GRB
encoding, then restores the pixels before DMA starts. The gauge overrides
the USB flash on **5**. A partial host frame remains private until commit.
Caps Lock and the logo still use the OEM path. Reconstruct the tested
image offline with `python3 src/indicators.py --verify`.

v1.5.2 addressed stalled animations over LampArray. Feature 10 accepts up
to 22 lamps per 135-byte report. A dense 109-lamp frame fits in five
transfers. The 8-byte control FIFO needs 95 setup/data/status events,
down from 126 on v1.5.1. The firmware still advertises 33,333 µs.
`src/lamp_fast.S` stages the report in `[0x82801, 0x82888)` and validates
IDs before applying colors. `python3 src/lamp_fast.py --verify` reconstructs
the tested image offline.

This document covers the hardware-tested NativeHeld application images for the
WOBKEY Crush 80 Reboot Pro RGB, based on official USB release 0108. They add
full QMK/VIA layer operators (`MO`, `TG`, `TO`, `DF`, `OSL`, `TT`, `LM`,
`FN_MO13`/`FN_MO23` Tri-Layer, multi-layer `KC_TRNS`), Tap-Hold (`MT`/`LT`) with
Quick Tap auto-repeat and bidirectional rolling-safe Permissive Hold, Caps Word
(`Both Shifts` or `0x7C73` `CW_TOGG`), One-Shot Modifiers (`OSM`), Grave Escape
(`KC_GESC`), held `QK_MODS` bindings, dirty-layer flash persistence, and Telink
B91 hardware watchdog protection to RC2. This is an experimental,
hardware-tested firmware patch, not a full QMK port or a guarantee against
bricking.

- Base runtime (`v1.3.4`, 2026-12-28):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261228.elf`
  - Size: 124436 bytes (`8422 / 8506` payload bytes used)
  - SHA-256: `21adda8ce3c2e8affb2322f95d2e54e25b34361332e183d757dca9d6237811bf`
  - OTA CRC: `94381247`
- Wireless pairing fix (`v1.3.3`, 2026-12-18):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-PairHold-20261218.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261218.elf` (same payload as v1.3.2)
  - Size: 124436 bytes (`8102 / 8132` payload bytes used)
  - SHA-256: `4ac22516b72b93a33252f7a7e2e1c72a115c635e93e0192b70eac9d2d0fdc95f`
  - OTA CRC: `2e715951`
- Previous release (`v1.3.2`, 2026-12-18):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-20261218.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261218.elf`
  - Size: 124436 bytes (`8102 / 8132` payload bytes used)
  - SHA-256: `47b6da37c37bfc507846d2238c152b1868af8e1232642049065360cdcc589c90`
  - OTA CRC: `d852d17a`
- Earlier release (`v1.3.1`, 2026-12-17):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-20261217.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261217.elf`
  - Size: 124436 bytes (`8050 / 8132` payload bytes used)
  - SHA-256: `add4d16cddd9d1dc402ffbd9f76773073b3e020e8cba4bcbff6203772a223245`
  - OTA CRC: `0b43de9a`
- Quick Tap release (`v1.3.0`, 2026-11-01):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-20261101.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261101.elf`
  - Size: 124436 bytes (`8044 / 8132` payload bytes used)
  - SHA-256: `3b6c6755b1a3b263d6e55c2a4415d7e91689ac43f897b3be970b236ef970de3a`
  - OTA CRC: `2f4f4974`
- Refactored preview (`preview.2`, 2026-10-31):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-20261031.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261031.elf`
  - Size: 124436 bytes (`7563 / 7716` payload bytes used)
  - SHA-256: `46c51d50748dcef47c0e1bf2b0460bf2441e626ed8f4cf73eec2498ce6c363d0`
  - OTA CRC: `239d8875`
- Initial preview (`preview.1`, 2026-10-21):
  - File: `firmware/patched/Crush80-RGB-0108-NativeHeld-20261021.bin`
  - Reference ELF: `firmware/nativeheld/NativeHeld-20261021.elf`
  - Size: 124436 bytes (`7613 / 7716` payload bytes used)
  - SHA-256: `7d154c51564138a5e2307d5da40b66a432452628b826592a73795d078ed49e35`
  - OTA CRC: `350ad5c5`

## Behavior

- Explicit layers are searched highest first, then the effective base (`0` on
  Windows, `2` on Mac, or the `DF` layer), then layer 0. `KC_TRNS` continues
  lookup; `KC_NO` stops it. The base still counts toward Tri-Layer activation.
- On factory 0108, Fn is `MO(1)` in both modes. In v1.2.0 and v1.3.0 the Mac
  base took priority over held layer 1, hiding even Fn+M to switch back.
  The keyboard saves the OS mode independently of the VIA layout, so the
  symptom can survive a restart with `MO(1)` still visible in VIA. v1.3.1
  fixes lookup without remapping Fn or changing persistence. Custom `MO(3)`
  on layer 2 still selects a separate Mac Fn layer.
- QMK/VIA layer operators: `MO`, `TG`, `TO`, `DF`, `OSL` (One-Shot Layer),
  `TT` (Tap-Toggle Layer), `LM(layer, mod)` (`0x5000..0x507F`), and
  `FN_MO13` / `FN_MO23` Tri-Layer (`0x7700..0x7701`, `0x5F10..0x5F11`).
- Tap-Hold `MT(mod, kc)` (`0x2000..0x3FFF`) and `LT(layer, kc)` (`0x4000..0x43FF`)
  use a 200 ms tapping term (`3 200 000` ticks of the 16 MHz timer `0x80140200`),
  **Quick Tap** auto-repeat (`Tap -> Hold` within 200 ms holds `kc`),
  `HOLD_ON_OTHER_KEY_PRESS` for `LT`, and bidirectional rolling-safe
  **Permissive Hold** for `MT`.
- **Caps Word** (`Both Shifts` `KC_LSFT + KC_RSFT` or `0x7C73` `CW_TOGG`)
  automatically shifts `A..Z` and `-` (`_`), preserves mode on digits `1..0`,
  `Backspace` and `Delete`, and deactivates on `Space` or other keys.
- One-Shot Modifiers `OSM(mod)` (`0x52A0..0x52BF`) latch modifiers for the next
  non-modifier key on a quick tap (stacking multiple `OSM` taps), or act as a
  held modifier when held across another key or past 200 ms.
- Grave Escape `KC_GESC` (`0x7C16` / `0x5C16`) emits `KC_GRV` (`0x35`) when
  `Shift` or `GUI` is active (including `OSM`), and `KC_ESC` (`0x29`) otherwise.
- `QK_MODS` presses its modifiers and basic usage until the physical key is
  released. Release uses the latched action, including when Fn is released first.
- Independent owners retain shared modifiers/usages until the last owner releases.
- Telink B91 hardware watchdog (`0x8014014C = 0x0B700000` ~4.0 s at 48 MHz PCLK,
  `0x80140142 = 0x80`) is armed and cleared (`0x80140143 = 0x0C`) on every
  main-loop pass once `READY == 8`.
- Replacing the stock layer handler in v1.2.0 stopped setting `gp+804 & 0x20`.
  Channel selection still worked, but the OEM pairing timer at `gp+918`
  reset on every tick. In v1.3.3 the instructions at `0x1AFBC` and `0x1AFC0`
  check the four NativeHeld layer hold counts as one aligned word. The OEM
  timer still checks the channel key, transport and selected Bluetooth slot.
  At `0x1B0A8`, bit 7 of `gp+806` cancels the timer so the unrelated reset
  path remains disabled. No other users of the old Fn flag are re-enabled.
- The stock layer handler (`0x12F18..0x130B4`) also scheduled RGB saves on
  Fn release. NativeHeld v1.2.0 through v1.3.1 lost that step. v1.3.2 restores
  it: RGB hotkeys set `gp+805 & 0x20`; releasing the momentary layer clears
  that bit and sets `gp+805 & 1`. The OEM main loop then appends the 64-byte
  configuration to `0x83000`. The `gp+804` flag and `0x8A000` journal are
  separate from this path. Releasing Fn without an RGB change does not
  request a save. The VIA save command uses its own timer.
- A separate stock USB bug cleared animation state *after* effect selection.
  VIA still reported FLOWERS_OPEN (11) or RAIN (15), but the keys looked
  like COLOUR_CLOUD (2) or pulsed red together. At the next frame for either
  affected effect, v1.3.2 checks the first four animation phases. If all
  four are zero, it calls the OEM initializer (`0x2000CD88`) before rendering.
  Normal animation never reaches that state. The check runs in the renderer
  because USB can clear the phases again after startup.
- The command handler supports VIA keymap, encoder, RGB and 16 macro slots.
  The macro buffer is 512 bytes. The final 28-byte read starting at offset 504
  is accepted, matching the request made by usevia.app.
- Macro uploads preserve byte 511. Playback uses a bounded 32-byte streaming
  cache; physical, builtin and macro keyboard actions share ownership state.

Examples used in the tested Mac layout: `0x0A22` (Shift+GUI+5), `0x0914`
(Ctrl+GUI+Q), `0x0814` (GUI+Q), `0x0152` (Ctrl+Up), `0x082C` (GUI+Space), as
well as `MT`, `LT`, `OSL` and `OSM` bindings.

## Reproduce from C and assembly

Python 3 and an RV32-capable `riscv64-unknown-elf-gcc` toolchain are required.
The v1.3.4 build used GCC 14.2.0 and binutils
2.45.50.20251209-1ubuntu1+7build1 on Ubuntu amd64 (WSL2). The original
ARM64 package hashes are in `src/nativeheld/toolchain.json`. Compiler versions can change
code generation. The builder rejects any section or final SHA that differs
from the tested image.

```bash
# Verify v1.3.4 (94381247) from its reference ELF without a compiler:
python3 src/build_nativeheld.py --verify

# Build the current refactored source tree against src/nativeheld/plan.json:
python3 src/build_nativeheld.py --cc /path/to/riscv64-unknown-elf-gcc

# Re-pack sections and refresh layout.ld / plan.json after C/ASM changes:
python3 src/build_nativeheld.py --cc /path/to/riscv64-unknown-elf-gcc --repack
```

The builder derives the pinned transparent-layer base from RC2, compiles the
published modules into the fixed placement in `src/nativeheld/layout.ld`, and
applies 20 hooks and three in-place pairing instructions. It checks the
original bytes at all three sites and every compiled section against
`plan.json`, audits `gp` register usage and symbol resolution, preserves
application startup and initializer sources, and requires the original image
length and tested CRC/SHA. It never opens a keyboard.

`firmware/nativeheld/manifest.json` describes v1.3.4. The preview.1 placement
and original source hashes are archived in `manifest-20261021.json`.
`--repack` updates the development placement only. Release metadata and
checksums stay pinned until a new image has been validated.

The original vendor firmware remains proprietary; this is a binary patch with
source for the replacement components, not the manufacturer's firmware source.

## Report delivery in v1.3.4

With low-latency scanning enabled, the timer interrupt can change the report
while the main loop copies it. For example, releasing A while A+B is being
copied can leave B alone in RAM. The old sender then clears the pending flag
for that newer state, leaving the host with A+B.

The sender now masks interrupts for one bounded copy and the corresponding
flag update. USB (`0x1B624`) writes to the endpoint; BLE (`0x10CBC`) and
2.4 GHz (`0x125E4`) enqueue through `0xC794`. A busy endpoint or full queue
leaves the report pending. Mouse movement is consumed only on success.
The guard restores the previous interrupt state before further processing.
It does not wait for the USB host or radio. The additional 320 payload bytes
reuse existing sender code: 136 bytes in USB and 184 in the wireless paths.

## Validation

The owner reported normal USB operation on an intermediate build with the
same USB sender. After the wired update to `94381247`, two fresh connections
confirmed the CRC and two settings reads matched the pre-update backup.
The owner reported responsive overlapping key presses over wireless with
no noticeable increase in latency. No instrumented latency measurements or
separate hardware results for each wireless transport are available.

Instruction emulation reproduced the lost release on all three paths before
the fix. The regression tests check the sequence A → A+B → B at the USB
FIFO and in both wireless queues, including deferred interrupts. They also
cover busy endpoints, full queues, queue index wrap and restoration of the
interrupt-enable bit. Radio delivery beyond the queue is outside the model.

The owner confirmed Bluetooth re-pairing on v1.3.3 after a wired update from
v1.3.2. Two reads matched the pre-update VIA keymap, macros and RGB settings.
Emulation covers all three Bluetooth channels and 2.4 GHz, both `MO(1)` and
`MO(3)`, early release of either key and a single pairing request at tick 60.
Pairing with a physical 2.4 GHz receiver has not been verified on v1.3.3.

On v1.3.2 the owner confirmed correct RAIN and Fn-selected FLOWERS_OPEN
animations after unplugging and reconnecting USB, and confirmed RGB operation
over Bluetooth and 2.4 GHz on the same keyboard. Two reads after restoring
the VIA layout, macros and RGB settings matched the backup.

The regression tests run the OEM configuration writer and loader with
emulated flash. Several RGB changes within one Fn hold produce one record
for both release orders on all three transport selectors. The USB test
compares rendered frames after the main loop clears the phases with frames
after manual effect selection. A separate 195-frame comparison for both
effects matched through animation wraparound.

On v1.3.1 the owner tested Fn+Backspace at each step of a Win → Mac → Win
round trip using Fn+M over wired USB. This passed on the factory 0108 layout
and again after restoring a custom `MO(1)` / `MO(3)` layout. Read-back matched
the original keymap, macros and RGB settings. Fn+Tab dispatch was checked in
emulation.

The development and public checks (`tests/rc2emu/`, `tests/test_nativeheld.py`,
`tests/nativeheld_check.c`) execute actual RV32IMC/XAndes instructions across
cold start (`PC = 0` to `MAIN_LOOP`), source ownership/release ordering, VIA
keymap/macro commands, dirty-layer flash persistence, macro streaming with
re-entrancy guards, atomic reset scopes, ELF `gp` auditing, and malformed ELF
rejection. These models stub flash, time, endpoints or radio operations as
appropriate. They do not prove hardware timing, every computed callback or all
nested interrupt paths.

Not confirmed on hardware: every overflow/reconnect/sleep case and the
byte-511 fix using a fresh `0xFF` tail.
The latter is covered offline; the hardware backup already contained `0x00`.

## Known limitations

- The sender fix covers the modeled copy/acknowledgement race. It cannot
  guarantee delivery through disconnects, sleep or radio packet loss.
- OTA resets settings. Export the VIA layout/macros and record RGB settings
  before an update, then restore them and check after reconnecting.
- Recovery with the official Windows updater requires a working OTA interface.
  Preserving startup/OTA bytes does not guarantee software recovery if the
  application stops enumerating.

## Flasher policy

For the [SignalRGB preview](PER-KEY-RGB.md), use the **preview** copy of
`tools/crush80.py` for both directions. It adds only `94381247` → `ac97b4fa`
and `ac97b4fa` → `94381247`. The following policy describes the stable release.

Use `tools/crush80.py` from v1.3.4. It accepts the exact v1.3.4 image from
official 0108, RC2, NativeHeld preview.1, preview.2, v1.2.0, v1.3.0, v1.3.1,
v1.3.2, v1.3.3 or v1.3.4. Rollback targets are official 0108, RC2 and v1.3.3.
The hardware test used an intermediate USB build. Direct transitions from
published versions and rollback policies were checked offline.
If the restart disconnects USB/IP after OTA reports success, reattach and
check `info` for `94381247` before considering another flash.

After saving settings, a deliberate update uses:

```bash
python3 tools/crush80.py info
python3 tools/crush80.py flash \
  firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin --yes
```

Flashing is optional and carries the limitations above. This repository update
does not perform an update on any connected device.
