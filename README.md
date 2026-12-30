# WOBKEY Crush 80 Reboot Pro RGB — NativeHeld firmware

[Русский](README.ru.md)

Reproducible patches for the **WOBKEY Crush 80 Reboot Pro RGB**, based on
official WOBLAB firmware dated 2026-06-18 (USB release **0108**).

**[Download NativeHeld v1.5.3](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.3)** ·
[Install, switch controllers and roll back](docs/DYNAMIC-LIGHTING.md)

**Full Board RGB:** Control all 109 LED addresses over USB, including the
12 side LEDs and five in the logo. On Windows 11, we recommend
[SignalRGB via Windows Dynamic Lighting](docs/DYNAMIC-LIGHTING.md#signalrgb-via-windows-dynamic-lighting).
No `Crush80.js` is required. In SignalRGB, turn off **Disable on Supported
Devices** under **Settings → Conflicts → Windows Dynamic Lighting**.
Enable Dynamic Lighting for Crush 80 in Windows and give SignalRGB first
priority under **Background light control**.

The optional [direct USB plugin](docs/DYNAMIC-LIGHTING.md#direct-usb-plugin)
adds **LED Check** and **Performance Mode**. Switch modes without reflashing.

**New in v1.5.3:** Hold **Fn + Space** to see the battery gauge on **1–0**
while Windows Dynamic Lighting or SignalRGB controls the keyboard. Release
Space to restore the current effect. If you remapped the shortcut in VIA,
hold **BATTERY STATUS** (`BATTST`). The optional USB plugin is unchanged.

> **VIA macro playback is disabled in v1.5.3.** If you rely on it, use
> [preview.1 with SignalRGB](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.4.0-preview.1)
> or v1.3.4. Every flash resets settings. **Already on v1.5.2
> (`89c29ded`)?** Install v1.5.3 directly.

[**NativeHeld v1.3.4**](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/tree/v1.3.4)
fixes a race that could lose a key release during overlapping presses on
**USB, Bluetooth and 2.4 GHz**. No layout changes are needed.

**Pairing:** In Bluetooth mode, select a slot
with **Fn + 1/2/3**, then hold **Fn** and the same number for about three
seconds until the indicator flashes rapidly. In 2.4 GHz mode, hold **Fn + 4**.

**Experimental, hardware-tested on one keyboard. This is not a full QMK port.**
Read the [validation scope and known limitations](docs/NATIVEHELD.md) before use.

## What NativeHeld changes

The stock firmware applies hard-coded modifier and F-row translations in
macOS mode, overriding custom VIA assignments. The patches make VIA bindings
control the resulting keys:

- The Windows base is **0** and the Mac base is **2**. The factory Fn key
  activates **1** in both modes. You can assign `MO(3)` on **2** for a separate Mac Fn layer.
  The [factory Fn fix](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/issues/1)
  from v1.3.1 is included.
- Explicitly active layers take priority, highest first. `KC_TRNS` continues
  through those layers, then the OS or `DF` base, then layer 0. `KC_NO` stops lookup.
- Full QMK/VIA layer operators: `MO`, `TG`, `TO`, `DF`, `OSL` (One-Shot Layer),
  `TT` (Tap-Toggle Layer), `LM(layer, mod)` and `FN_MO13` / `FN_MO23` Tri-Layer.
- Tap-Hold keys `MT(mod, kc)` (`0x2000..0x3FFF`) and `LT(layer, kc)` (`0x4000..0x43FF`)
  with a 200 ms tapping term, **Quick Tap** auto-repeat (`Tap -> Hold` within
  200 ms repeats `kc`), `HOLD_ON_OTHER_KEY_PRESS` for `LT`, and bidirectional
  rolling-safe **Permissive Hold** for `MT` (nested tap or timeout promotes to
  modifier; fast overlapping rolls emit both tap keys cleanly).
- **Caps Word** (`Both Shifts` `KC_LSFT + KC_RSFT` or `0x7C73` `CW_TOGG`):
  automatically shifts `A..Z` and `-` (`_`), preserves mode on digits `1..0`,
  `Backspace` and `Delete`, and deactivates on `Space` or other keys.
- One-Shot Modifiers `OSM(mod)` (`0x52A0..0x52BF`) with multi-modifier stacking
  and hold fallback, plus Grave Escape `KC_GESC` (`0x7C16`: `Esc` normally,
  `~` / `` ` `` with `Shift` / `GUI`).
- Native `QK_MODS` combinations hold modifiers and the basic key until physical
  release. Releasing Fn first still releases the action selected on key-down.
- Shared modifiers and key usages remain held until their last owner releases.
- Hardware watchdog (`0x8014014C = 0x0B700000` ~4.0 s, `0x80140142 = 0x80`) is
  enabled and serviced on each main-loop pass.
- Cycling through several RGB effects while holding Fn schedules one save on release.
- VIA keymap, encoder, RGB and storage for 16 macros are supported.
  You can edit and export macros in v1.5.3, but assigned macros do not play.

Examples from the tested Mac layout include Shift+GUI+5, Ctrl+GUI+Q, GUI+Q,
Ctrl+Up and GUI+Space, as well as `MT`, `LT`, `OSL` and `OSM` bindings.

## Choose a release

| Release | Scope |
|---|---|
| [NativeHeld v1.5.3](docs/DYNAMIC-LIGHTING.md) | Battery and lock indicators take priority over external lighting. No VIA macro playback. |
| [NativeHeld v1.5.2](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.2) | Fixes animation freezes in Windows Dynamic Lighting. Required before v1.5.3. |
| [NativeHeld v1.5.1](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.1) | Windows lighting groups for the side strips and logo. SignalRGB via Windows or the optional USB plugin. No VIA macro playback. |
| [NativeHeld v1.5.0](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.0) | Full Board RGB. Required before installing v1.5.1. |
| [NativeHeld v1.4.1](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.4.1) | Key field only. Required intermediate step for v1.5.3. |
| [v1.4.0-preview.1](docs/PER-KEY-RGB.md) | SignalRGB and VIA macro playback. Required intermediate step for v1.4.0. |
| [NativeHeld v1.3.4](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/tree/v1.3.4) | VIA macro playback, key release, wireless pairing, RGB and factory Fn fixes, QMK/VIA layers, Tap-Hold, Caps Word, held `QK_MODS` and hardware watchdog. |
| [NativeHeld preview](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.1.0-nativeheld-preview.2) | Earlier preview: macOS layers, transparent Fn-layer keys, held `QK_MODS` and replacement VIA/macro handling. |
| [RC2](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.0.0-rc2) | Earlier macOS layer/F-row fix. Retains the OEM VIA handler; does not add native `QK_MODS` or `KC_TRNS`. |

The v1.5.3 ZIP includes the flasher, all three plugin versions, upgrade and rollback images,
reference ELFs, manifests and checksums. **Flash only `.bin` files.**
GitHub's source archives include the patch sources, build tools, tests and docs.
The original vendor firmware remains proprietary; these are sources for the
patch and replacement components, not the manufacturer's full firmware source.

## Install NativeHeld v1.5.3 over wired USB

Back up your settings and check the device CRC with `python3 tools/crush80.py info`.
Follow the [installation guide](docs/DYNAMIC-LIGHTING.md#install) in order:
**v1.3.4 → v1.4.0-preview.1 → v1.4.0 → v1.4.1 → v1.5.0 → v1.5.1 → v1.5.2 → v1.5.3**. Verify each step before proceeding.
If you are on an earlier supported firmware, start with v1.3.4 below.

### Install v1.3.4 from an earlier supported firmware

1. Export the VIA layout and macros, and record RGB settings. **OTA resets settings.**
2. Use the extracted v1.5.3 ZIP or clone its tag:

   ```bash
   git clone --branch v1.5.3 --depth 1 \
     https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware.git
   cd wobkey-crush80-reboot-pro-firmware
   ```

3. Install Python 3 and the system HIDAPI library. On macOS: `brew install hidapi`.
   The flasher uses HIDAPI directly; no Python packages are required. On Linux,
   your user also needs permission to access the keyboard's HID device.
4. Connect the keyboard by cable in wired mode and close VIA and other apps
   using its HID interfaces. From the extracted/cloned repository, run:

   ```bash
   python3 tools/crush80.py info
   python3 tools/crush80.py flash \
     firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin --yes
   ```

The flasher checks the exact image hash and permitted source CRC, waits for
OTA success, then verifies CRC **94381247** on a fresh connection. It refuses
unknown target images and unlisted source versions. See the
[transition policy and hardware-testing limits](docs/NATIVEHELD.md#flasher-policy).
Continue to the [v1.5.3 guide](docs/DYNAMIC-LIGHTING.md#install) or stop here.
Restore settings after the final update and check your bindings.
In [usevia.app](https://usevia.app/), load [`via/Crush80-RGB-USB.json`](via/Crush80-RGB-USB.json)
for wired USB (`0x320F:0x5055`) or [`via/Crush80-RGB-2.4G.json`](via/Crush80-RGB-2.4G.json)
for the 2.4 GHz receiver (`0x320F:0x5088`) on the **DESIGN** tab (`Use V2 definitions (deprecated)` **OFF**).

For an offline packet check that does not open the keyboard:

```bash
python3 tools/crush80.py dry-run \
  firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin
```

From v1.3.4 you can roll back to official 0108, RC2 or v1.3.3.
From v1.5.3 [roll back via v1.5.2, v1.5.1, v1.5.0, v1.4.1, v1.4.0 and preview.1](docs/DYNAMIC-LIGHTING.md#rollback).
Software rollback requires a working OTA interface; recovery is not guaranteed
if the application stops enumerating.

## Validation and known limitations

The owner confirmed the battery gauge with external lighting active on
one wired keyboard running v1.5.3. We tested both LampArray and the direct
USB plugin protocol in the emulator, including release over a static color.

On one wired keyboard running v1.5.2, animations continued without the
previous freeze. Windows reported a 33.333 ms minimum update interval.
Physical refresh rate was not measured.

On v1.5.1, SignalRGB 2.5.86 ran **Screen Ambience** through Windows Dynamic
Lighting across the keys, both strips and logo with no custom plugin installed.
A Windows app selected all 109 LEDs, then recolored the sides
and logo independently. The Windows effect resumed across the board on exit.
On the same keyboard with v1.5.0, Windows Rainbow and SignalRGB desktop capture both
covered the keys, sides and logo. On v1.4.1, VIA opened with SignalRGB running.
See [lighting limits](docs/DYNAMIC-LIGHTING.md#verification-and-limits).

The owner reported responsive simultaneous key presses over wireless on
v1.3.4, with no perceptible increase in latency. USB typing was checked on
an earlier build with identical USB sender code. The race and its fix were
reproduced in emulation. Hardware latency was not measured.

The owner confirmed **Bluetooth re-pairing** on one keyboard running v1.3.3.
The **2.4 GHz pairing** shortcut was tested in emulation only. The RGB fixes
from v1.3.2 were verified on the same keyboard over USB, Bluetooth and 2.4 GHz.

- Not every sleep, overflow or nested-interrupt case is hardware-verified.
- Macro byte 511 is fixed and checked offline. The hardware backup already
  contained zero there, so hardware read-back did not independently verify it.

Full details: [NativeHeld behavior, build and validation](docs/NATIVEHELD.md).

## Firmware identity

| Image | SHA-256 | OTA CRC |
|---|---|---|
| [NativeHeld v1.5.3](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.3.bin) | `fb2df1869fd6c2dbe87ca93b13b34f6d9305f94be2512f9729bd408f88fcb317` | `4b26232d` |
| [NativeHeld v1.5.2](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.2.bin) | `7fb45d7264a5252e48fd61126478119b9b5dce5a272ca6ff30bdf3292df1641a` | `89c29ded` |
| [NativeHeld v1.5.1](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.1.bin) | `3fadcedf7ce3c33ed1bf59a3e9c28bb25797de0e44c3af9f2546ee06211fdc05` | `d9059e31` |
| [NativeHeld v1.5.0](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.0.bin) | `85b401b26160960bb445f539f724485e6364180a3d7dc455e58e53fcfda10b9f` | `fd280b1b` |
| [NativeHeld v1.4.1](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.1.bin) | `01a12c2b856abe08be0db95afb7e6b9f65f2e458fca0d260f259df418b62c622` | `29740187` |
| [LampArray v1.4.0](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0.bin) | `02ed7090e7a901120d1b55b01a03ffbfee45df20d07cc2de04fe7950ef567f2e` | `0f7ea785` |
| [SignalRGB v1.4.0-preview.1](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0-preview.1.bin) | `f69774642c196a2479f4e62a1304d2fdb23d74f10f6ca3e4a0912eadc6ebadea` | `ac97b4fa` |
| [NativeHeld v1.3.4 (2026-12-28)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin) | `21adda8ce3c2e8affb2322f95d2e54e25b34361332e183d757dca9d6237811bf` | `94381247` |
| [NativeHeld v1.3.3 (2026-12-18)](firmware/patched/Crush80-RGB-0108-NativeHeld-PairHold-20261218.bin) | `4ac22516b72b93a33252f7a7e2e1c72a115c635e93e0192b70eac9d2d0fdc95f` | `2e715951` |
| [NativeHeld v1.3.2 (2026-12-18)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261218.bin) | `47b6da37c37bfc507846d2238c152b1868af8e1232642049065360cdcc589c90` | `d852d17a` |
| [NativeHeld v1.3.1 (2026-12-17)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261217.bin) | `add4d16cddd9d1dc402ffbd9f76773073b3e020e8cba4bcbff6203772a223245` | `0b43de9a` |
| [NativeHeld v1.3.0 (2026-11-01)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261101.bin) | `3b6c6755b1a3b263d6e55c2a4415d7e91689ac43f897b3be970b236ef970de3a` | `2f4f4974` |
| [NativeHeld preview.2 (2026-10-31)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261031.bin) | `46c51d50748dcef47c0e1bf2b0460bf2441e626ed8f4cf73eec2498ce6c363d0` | `239d8875` |
| [NativeHeld preview.1 (2026-10-21)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261021.bin) | `7d154c51564138a5e2307d5da40b66a432452628b826592a73795d078ed49e35` | `350ad5c5` |
| [RC2](firmware/patched/Crush80-RGB-20260618-MacLayers-RC2.bin) | `7663f2fc7357ce3f4ae7f1331577c8e0f2a1bd0f7b1c038a89a6efab31ce7d88` | `fe1aa4c2` |
| [Official 0108](firmware/official/Crush80-RGB-20260618-official.bin) | `b1dcb56d42c0a2fad1006d572392630a5d4c15f92b63f1701784f732426886da` | `ca2d85dc` |

## Reproduce and test

Verify v1.5.3 offline with `python3 src/indicators.py --verify`.
To compile the v1.3.4 base and all lighting overlays with the reference RISC-V GCC
toolchain on `PATH`:

```bash
python3 src/build_nativeheld.py
python3 src/build_perkey.py
python3 src/lamparray.py
python3 src/c8usb.py
python3 src/fullboard.py
python3 src/lamp_purposes.py
python3 src/indicators.py
```

The builder requires the exact tested section hashes and final image hash.
Toolchain details and fixed placement are documented in
[NATIVEHELD.md](docs/NATIVEHELD.md#reproduce-from-c-and-assembly).

Reproduce the earlier RC2 patch:

```bash
python3 src/build_firmware.py \
  firmware/official/Crush80-RGB-20260618-official.bin \
  /tmp/Crush80-RGB-20260618-MacLayers-RC2.bin
```

Run the public artifact and host-C tests:

```bash
python3 -m unittest discover -s tests -v
```

See the [RC2 technical report (Russian)](docs/TECHNICAL.ru.md),
[development roadmap (Russian)](docs/VIA-ROADMAP.ru.md) and
[project context](CONTEXT.md) for implementation details and milestones.
