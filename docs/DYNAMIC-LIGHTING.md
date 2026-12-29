# Full Board RGB · Windows Dynamic Lighting + SignalRGB · v1.5.1

[Русский](DYNAMIC-LIGHTING.ru.md) · [Install](#install) · [Switch controllers](#switch-controllers) · [Rollback](#rollback)

Control the **WOBKEY Crush 80 Reboot Pro RGB** from Windows 11 Settings.
The keyboard exposes **109 USB HID LampArray addresses**: 92 in the key
field, six on each side and five in the logo.
Windows needs no plugin or vendor utility. You can also use SignalRGB
or the keyboard's built-in Fn effects.

**Windows lighting groups:** Apps can call `LampArray.GetIndicesForPurposes`
with a [LampPurposes flag](https://learn.microsoft.com/en-us/uwp/api/windows.devices.lights.lamppurposes).
**Control** selects all 109 LEDs. **Accent** selects both strips (92–103)
and **Branding** selects the logo (104–108). The groups overlap. For just the
92 key LEDs, exclude Accent and Branding from Control. Windows Settings
still applies one effect to the device.

**SignalRGB users:** Keep the v1.5.0 plugin. For a new installation, use
**[signalrgb/fullboard/Crush80.js](../signalrgb/fullboard/Crush80.js)**.
Earlier plugins cannot send the 109-LED frame. VIA and SignalRGB still
use separate HID collections, so VIA can stay open during normal use.

> [!WARNING]
> **Experimental. Wired USB `320f:5055` on the Reboot Pro RGB only.**
> LampArray uses the VIA macro player's space. VIA can read
> and write macro data, but assigned macros do not play. If you rely on
> them, use [preview.1](PER-KEY-RGB.md). Every flash resets settings.
> Rollback requires working USB and OTA; recovery is not guaranteed.

## Install

Use the extracted `Crush80-NativeHeld-v1.5.1.zip` throughout, including
rollback. It includes all intermediate images. Start at your current CRC.

1. Export your VIA layout and macros and note the RGB settings. Close VIA
   and exit SignalRGB from the system tray. Connect by cable and select
   wired mode. Do not flash over the receiver.
2. Install Python 3 and HIDAPI. Windows users can replace `python3` with
   `py -3` and set `CRUSH80_HIDAPI_LIBRARY` to the full path to `hidapi.dll`
   if needed. From the archive root:

   ```sh
   python3 src/lamp_purposes.py --verify
   python3 tools/crush80.py info
   ```

   `--verify` checks local files offline. Use the **device CRC** from `info`:

   | CRC | Installed firmware | Next step |
   |---|---|---|
   | `d9059e31` | v1.5.1 | Skip flashing. Check the plugin below. |
   | `fd280b1b` | v1.5.0 | Go to step 6. |
   | `29740187` | v1.4.1 | Go to step 5. |
   | `0f7ea785` | v1.4.0 or preview.2 | Skip to step 4. |
   | `ac97b4fa` | preview.1 | Continue to step 3. |
   | `94381247` | v1.3.4 | [Install preview.1](PER-KEY-RGB.md#install-from-nativeheld-v134) first. Verify `ac97b4fa`, then continue here. Restore settings after the final flash. |
   | Other | Different firmware | Stop. Check the [v1.3.4 upgrade guide](../README.md#install-v134-from-an-earlier-supported-firmware) before proceeding. |

3. Only from `ac97b4fa`, run:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0.bin --yes
   ```

4. Only after `info` confirms `0f7ea785`, install v1.4.1:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.1.bin --yes
   ```

5. Only after `info` confirms `29740187`, install v1.5.0:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.0.bin --yes
   ```

6. Only after `info` confirms `fd280b1b`, install v1.5.1:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.1.bin --yes
   ```

7. Confirm `d9059e31` with `info`, then restore settings in VIA. For **any** step,
   if OTA succeeds but the device disconnects during reboot, reconnect and
   run `info` again. Do not repeat a flash on a verification timeout.

## Switch controllers

| Desired lighting | Windows Dynamic Lighting for Crush 80 | SignalRGB → Lighting Control |
|---|---|---|
| Windows effects | On | **Keyboard / Windows** or exit SignalRGB |
| SignalRGB effects | Off | **SignalRGB** |
| Built-in Fn effects | Off | **Keyboard / Windows** or exit SignalRGB |

**Windows:** Open **Settings → Personalization → Dynamic Lighting → Crush 80**.
Enable Dynamic Lighting globally and for this keyboard. Try a solid color
or Rainbow. If SignalRGB switches Windows lighting off when it starts,
turn off **Disable on supported devices** in its conflict settings, then
enable Dynamic Lighting again for Crush 80.

**Only the keys change after upgrading?** Leave the keyboard plugged in,
exit SignalRGB and choose **Start → Power → Restart** in Windows. Try Rainbow
again. This restored the sides and logo on the original USB port during
testing. A different USB port also worked. No reflash was needed.

**SignalRGB:** Exit through the tray. Move any previous `Crush80.js` outside
the plugins folder. Copy only [signalrgb/fullboard/Crush80.js](../signalrgb/fullboard/Crush80.js) to
`Documents\WhirlwindFX\Plugins`, then restart SignalRGB. Under **Devices →
WOBKEY Crush 80 Reboot Pro RGB**, select **SignalRGB**. The plugin registers
as a keyboard and loads the [illustration](../signalrgb/Crush80.png) from
the release tag. Streaming works without the image. **Turbo** requests
60 FPS; **Normal** reduces the update rate. Keep only one copy installed.

**LED Check** temporarily turns off the key field. **Zones** shows red and
green side strips and a blue logo. **Chase** steps through the 17 extra
LEDs, one every half second. Select **Off** to resume the canvas.

**If Windows keeps control:** The background priority list applies to apps
using Windows lighting. Our plugin sends frames directly over USB. While
Windows owns the lights the firmware ignores these frames. Disable Dynamic
Lighting for Crush 80, then switch **Keyboard / Windows → SignalRGB** to
retry. Selecting **Keyboard / Windows** alone stops the plugin; it does
not change the Windows setting. Close both apps before flashing firmware.

## Rollback

Back up again, close both apps and disable Dynamic Lighting for the board.
Confirm `d9059e31` with `info`. Use the **v1.5.1 flasher**:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.0.bin --yes
```

Verify `fd280b1b`. If staying on v1.5.0, restore your settings and keep
the same plugin. To continue from `fd280b1b` to v1.4.1:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.1.bin --yes
```

Verify `29740187`. If staying on v1.4.1, restore your settings and install
[signalrgb/c8usb/Crush80.js](../signalrgb/c8usb/Crush80.js) for its 92 LEDs.
To continue from `29740187` to v1.4.0:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0.bin --yes
```

Verify `0f7ea785`. If staying on v1.4.0, restore settings and replace the
plugin with [signalrgb/Crush80.js](../signalrgb/Crush80.js). Exit SignalRGB
before using VIA on older firmware. To continue to preview.1 from `0f7ea785`:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0-preview.1.bin --yes
```

Verify `ac97b4fa`. This restores macro playback and removes LampArray.
Restore your settings or [continue to v1.3.4](PER-KEY-RGB.md#roll-back-to-v134)
before restoring. Downgrades were checked offline only.

## Verification and limits

- On one wired board upgraded directly from v1.5.0 to v1.5.1, Windows
  returned 109 Control, 12 Accent and 5 Branding indices. A foreground
  app set the board blue, then the strips green and the logo red using
  those selections. The Windows effect resumed on all zones after exit.
  SignalRGB was tested in emulation for this update.
- On one v1.5.0 board, Windows reported all 109 lamps as **Control**.
  The owner confirmed Windows Rainbow, direct Windows API color tests
  and SignalRGB desktop capture across the keys, both sides and logo.
  Individual positions within each zone were not checked on hardware.
  The direct v1.4.1 → v1.5.0 upgrade was tested offline. The board
  reached the same release image via an intermediate test build.
- On one v1.4.1 keyboard, VIA opened with SignalRGB 2.5.86 running. Eight
  interleaved VIA and C8 probe pairs returned separate responses. Concurrent
  layout writes during streaming were tested in emulation only.
- On v1.4.0, Windows detected `Crush 80` as an enabled LampArray and
  the owner confirmed lighting control. With direct streaming disabled,
  Windows retained control even when SignalRGB had background priority.
  SignalRGB presets and screen capture were tested on preview.1.
- Status flashes can temporarily override streamed colors. The sides and
  logo retain a lower brightness limit than the keys. USB streaming only;
  no Bluetooth or 2.4 GHz streaming. Positions
  include alternative switch footprints and are approximate. Physical
  refresh rate, latency and current draw have not been measured.
- `src/lamparray.S` adds six Feature reports (IDs 7–12) on USB interface 3
  via EP0. The OTA collection on interface 2 is unchanged. The overlay
  compacts the OEM keycode table and reuses macro playback code and scratch
  space. `src/fullboard_purposes.S` extends the separate SignalRGB
  collection (FF38:0080, report 13) with C8 v3. Six 64-byte OUT reports
  carry three color planes padded to 112 bytes each. Replies
  use EP3; VIA stays on interface 1 (EP6 OUT, EP4 IN).
  The [manifest](../firmware/nativeheld/manifest-lamp-purposes.json)
  identifies the exact firmware, overlay, plugin and artwork.
- `--verify` reconstructs v1.5.1 from the packaged ELFs. To build
  v1.5.1 from its assembly source and run the tests, use
  `riscv64-unknown-elf-gcc` (tested with GCC 14.2) and QuickJS or Node 22:

  ```sh
  python3 src/lamp_purposes.py
  python3 -B -m unittest discover -s tests -v
  ```

  The builder rejects images that differ from the tested binary.
  Flash only the `.bin` file.
