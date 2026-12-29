# SignalRGB over USB for Crush 80 Reboot Pro RGB — v1.4.0-preview.1

[Русский](PER-KEY-RGB.ru.md)

For SignalRGB without a custom plugin on Windows 11, see [v1.5.1](DYNAMIC-LIGHTING.md).
Stay on preview.1 if you need VIA macro playback. Use `signalrgb/Crush80.js`
for preview.1. For direct USB control, use `c8usb` on v1.4.1 and `fullboard`
on v1.5.1. On preview.1, **Keyboard / Windows** means onboard effects only.
The original preview.1 plugin labels this option **Keyboard**.

This preview requires **both the firmware and the [SignalRGB plugin](../signalrgb/Crush80.js)**.
The owner tested presets, desktop capture and switching between software
and onboard effects on one keyboard with SignalRGB 2.5.86 on Windows.

**WOBKEY Crush 80 Reboot Pro RGB only, wired USB `320f:5055`.**
Both installation and rollback reset settings. Rollback requires a working
OTA interface. Recovery is not guaranteed if the keyboard stops enumerating.

## What changes

SignalRGB sends RGB values to 92 LED addresses in the main key field.
The coordinates come from the VIA layout and the controller's mapping.
Some correspond to alternate switch positions and two Caps Lock addresses.
Individual physical positions still need verification. The keyboard retains
control of the logo, side lights and status indicators.

Streaming requires wired USB. Bluetooth, the 2.4 GHz receiver and Windows
Dynamic Lighting are outside the scope of this preview.

## Install from NativeHeld v1.3.4

1. Export your VIA layout and macros and record RGB settings. Close VIA
   and exit SignalRGB from the system tray. Connect the keyboard by cable
   and select wired mode.
2. Extract the **v1.5.1** ZIP. Use its `tools/crush80.py` for both
   installation and rollback. Install Python 3 and HIDAPI. On Windows
   you can use `py -3` in place of `python3`. If needed, set the environment
   variable `CRUSH80_HIDAPI_LIBRARY` to the full path to `hidapi.dll`.
   From the root of the extracted archive:

   ```sh
   python3 src/build_perkey.py --verify
   python3 tools/crush80.py info
   ```

3. `--verify` checks local files offline. Check the **device** CRC from
   `info` before proceeding. Only `94381247` (v1.3.4) can upgrade to this
   preview. If you already have `ac97b4fa`, skip to plugin installation.
   For other versions, consult the [v1.3.4 guide](../README.md) first.
   When ready to reset your settings, run:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0-preview.1.bin --yes
   ```

4. Wait for confirmation of CRC `ac97b4fa`. If the device disconnects
   during reboot after OTA success, reconnect and check `info` before
   considering another flash. **Upgrading to v1.5.1?** Return to
   [step 3](DYNAMIC-LIGHTING.md#install) now. Otherwise restore settings in VIA and close VIA.
5. Copy `signalrgb/Crush80.js` to **Documents → WhirlwindFX → Plugins**.
   Back up any previous copy outside the plugin folder. Start SignalRGB.
   Under **Devices → WOBKEY Crush 80 Reboot Pro RGB → Inspector**, look for
   `Crush80.js`, source `User` and 92 named LEDs. This plugin overrides the
   built-in handler for this USB ID.

## Roll back to v1.3.4

Back up settings again and close both applications. Move `Crush80.js` out of
the plugin folder. Confirm `ac97b4fa` with `info`. Use the **v1.5.1**
flasher and the v1.3.4 image:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin --yes
```

After verifying CRC `94381247`, restore your VIA settings. Both transition
rules were tested offline. The hardware test covered the upgrade only.

## Lighting Control

In the device settings, select **SignalRGB** (default) for streaming or
**Keyboard** to use the onboard Fn effects while SignalRGB stays open.
Switching back to SignalRGB probes the device again. Exit SignalRGB fully
before using VIA: both applications use the same HID interface.

On normal shutdown the plugin releases the keyboard. If complete frames
stop arriving, the firmware restarts the onboard effect on the next render
pass after about 1.05 seconds. Streaming leaves saved RGB settings intact.

## Performance Mode

- **Turbo** (default) requests 60 FPS from SignalRGB. Actual throughput
  includes the time to send 12 reports and wait for the reply.
- **Normal** uses SignalRGB's standard wait of about 30 ms.

Switching modes keeps the frame sequence running. Returning to Normal
or releasing control restores the wait with `setFrameRateTarget(33)`.
Changing the rate sends no additional HID commands.

Inspector readings on one system with Neon Shift:

| Mode | Current FPS | Mean frame time | Mean wait |
|---|---:|---:|---:|
| Original default before Turbo | 21 | 13 ms | 32 ms |
| Turbo | 33 | 13 ms | 15 ms |
| Experimental 120 FPS target while typing | 33 | 13 ms | 15 ms |

FPS is the engine status at capture time. The 120 FPS target did not shorten
the wait and was dropped. During that one-minute test the owner reported
that typing felt the same as with SignalRGB off. Physical LED refresh,
input latency, key loss and current draw were not measured.

## Offline verification and build

`python3 src/build_perkey.py --verify` reconstructs the preview using
v1.3.4 and the reference overlay ELF and checks the [manifest](../firmware/nativeheld/manifest-perkey.json)
without a compiler. Only `.bin` files are flashable.

To rebuild, use `riscv64-unknown-elf-gcc` (tested with GCC 14.2.0). The
end-to-end plugin test needs `qjs` or Node.js with `--experimental-default-type=module`.

```sh
python3 src/build_perkey.py
python3 -B -m unittest discover -s tests -v
```

The builder checks the base and output hashes, section placement, protected
ranges, size and CRC. Output in `build/perkey-preview/` must match the tested
image byte for byte. The JS test runs the plugin against a mock SignalRGB
API. The emulator then replays its reports through the main loop and checks
USB replies and the GRB symbols delivered to the LED driver.

Open hardware checks include individual LED positions, brightness and power,
USB unplugging, application crashes, return to VIA and extended typing with
several keys held down.

## C8 v1 protocol

USB interface 1, usage `ff60:0061`, OUT EP6, IN EP4. Reports are 32 bytes.
Only the host HID API adds a leading zero report ID.

| Bytes | Meaning |
|---|---|
| 0–1 | `f3 80` request, `f4 80` reply |
| 2 | `fe` probe, `ff` release, otherwise frame number in the high nibble and fragment index 0–11 in the low nibble |
| 3–25 | 23 consecutive bytes of `R0 G0 B0 ... R91 G91 B91` |
| 26–27 | Reserved; the plugin sends zeros |
| 28–31 | `43 38 01 5a` |

The device echoes the probe and the last accepted fragment with byte 0
changed to `f4`. If EP4 is busy, the firmware skips the reply. The plugin
waits up to 25 ms and stops after three consecutive failed frames. Switch
to Keyboard and back to retry. Fragment 0 starts a new frame. Remaining
fragments must match the expected sequence. Only complete frames update
the LED buffer. Each channel is scaled to `floor(3 * value / 4)` (0–191).

## Firmware layout

`src/perkey.S` stores one variable channel per OEM palette entry. It derives
the rest from the hue sector, with black at index 255. The palette shrinks
from 768 to 256 bytes. The decoder and streaming code occupy 492 of the 512
freed bytes. Tests exercise both readers at every hue.

During streaming, three effect arrays (`gp+3268`, `+3396`, `+3524`) each
hold 92 bytes. Key presses skip reactive writes to these arrays while
scanning and HID reporting continue. The interrupt guard covers the token
check and a 23-byte copy. The expected fragment and timestamp occupy reserved
`cl_state` bytes (`gp+1498`, `+1500`), preserved on runtime matrix reset.
OEM effect initialization cancels a partial frame. The stock driver encodes
the RGB buffer at `gp+4928` in GRB order.
