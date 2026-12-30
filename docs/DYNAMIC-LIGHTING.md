# Full Board RGB · Windows Dynamic Lighting + SignalRGB · v1.5.3

[Русский](DYNAMIC-LIGHTING.ru.md) · [Install](#install) · [Switch controllers](#switch-controllers) · [Rollback](#rollback)

Control the **WOBKEY Crush 80 Reboot Pro RGB** from Windows 11 Settings.
The keyboard exposes **109 USB HID LampArray addresses**: 92 in the key
field, six on each side and five in the logo.
Windows needs no plugin or vendor utility. You can also use SignalRGB
or the keyboard's built-in Fn effects.

**New in v1.5.3:** Hold **Fn + Space** to check the battery while Windows
or SignalRGB controls the lights. The keyboard temporarily uses **1–0**
for the gauge. Release Space to return to the latest complete frame, even
if the effect is a solid color. If you changed the shortcut in VIA, hold
**BATTERY STATUS** (`BATTST`, `0x7f0f`).

While charging, the keyboard shows its usual green wave. A full battery
lights all ten digits green. In level mode, each lit digit represents a
complete 10%: 1–3 red, 4–7 yellow, 8–10 green. Below 10% the row stays dark.
The gauge takes priority over the USB connection flash on **5**. Unlocking
Win also restores its previous color without waiting for a new host frame.

**v1.5.2 fixes animation freezes.** If Rainbow or SignalRGB via Windows stops
after a few frames while typing still works, upgrade from v1.5.1. The firmware
now accepts up to 22 LEDs per LampMultiUpdate report. A full 109-LED frame
fits in five reports instead of 14. Keep your existing SignalRGB settings.

**Windows lighting groups:** Apps can call `LampArray.GetIndicesForPurposes`
with a [LampPurposes flag](https://learn.microsoft.com/en-us/uwp/api/windows.devices.lights.lamppurposes).
**Control** selects all 109 LEDs. **Accent** selects both strips (92–103)
and **Branding** selects the logo (104–108). The groups overlap. For just the
92 key LEDs, exclude Accent and Branding from Control. Windows Settings
still applies one effect to the device.

**SignalRGB on Windows 11:** We recommend [Windows Dynamic Lighting](#signalrgb-via-windows-dynamic-lighting).
It works without `Crush80.js`. The [direct USB plugin](#direct-usb-plugin)
is optional. You can switch between these modes on v1.5.3 without flashing.
Both modes use HID collections separate from VIA, so you can leave VIA open
during normal use.

> [!WARNING]
> **Experimental. Wired USB `320f:5055` on the Reboot Pro RGB only.**
> LampArray uses the VIA macro player's space. VIA can read
> and write macro data, but assigned macros do not play. If you rely on
> them, use [preview.1](PER-KEY-RGB.md). Every flash resets settings.
> Rollback requires working USB and OTA; recovery is not guaranteed.

## Install

Use the extracted `Crush80-NativeHeld-v1.5.3.zip` throughout, including
rollback. It includes all intermediate images. Start at your current CRC.

1. Export your VIA layout and macros and note the RGB settings. Close VIA
   and exit SignalRGB from the system tray. Connect by cable and select
   wired mode. Do not flash over the receiver.
2. Install Python 3 and HIDAPI. Windows users can replace `python3` with
   `py -3` and set `CRUSH80_HIDAPI_LIBRARY` to the full path to `hidapi.dll`
   if needed. From the archive root:

   ```sh
   python3 src/indicators.py --verify
   python3 tools/crush80.py info
   ```

   `--verify` checks local files offline. Use the **device CRC** from `info`:

   | CRC | Installed firmware | Next step |
   |---|---|---|
   | `4b26232d` | v1.5.3 | Skip flashing. [Choose a controller](#switch-controllers). |
   | `89c29ded` | v1.5.2 | Go to step 8. |
   | `d9059e31` | v1.5.1 | Go to step 7. |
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

7. Only after `info` confirms `d9059e31`, install v1.5.2:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.2.bin --yes
   ```

8. Only after `info` confirms `89c29ded`, install v1.5.3:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.3.bin --yes
   ```

9. Confirm `4b26232d` with `info`, then restore settings in VIA. For **any** step,
   if OTA succeeds but the device disconnects during reboot, reconnect and
   run `info` again. Do not repeat a flash on a verification timeout.

## Switch controllers

| Desired lighting | Dynamic Lighting for Crush 80 | How to select it |
|---|---|---|
| SignalRGB via Windows (recommended) | On | Give SignalRGB first background priority. No custom plugin required. |
| Windows effects | On | Exit SignalRGB from the tray and choose a Windows effect. |
| SignalRGB via direct USB (C8 v3) | Off | Install the plugin and select **Lighting Control → SignalRGB**. |
| Built-in Fn effects | Off | Exit SignalRGB or set the direct plugin to **Keyboard / Windows**. |

### SignalRGB via Windows Dynamic Lighting

1. In SignalRGB, open **Settings → Conflicts → Windows Dynamic Lighting**.
   Turn off **Disable on Supported Devices** so SignalRGB leaves Dynamic
   Lighting enabled when it starts.
2. Exit SignalRGB from the tray. If you previously installed `Crush80.js`,
   move it outside `Documents\WhirlwindFX\Plugins` and keep it as a backup.
3. In Windows 11, open **Settings → Personalization → Dynamic Lighting**.
   Enable it globally and for **Crush 80**. Start SignalRGB. In the keyboard's
   **Background light control** list, move **SignalRGB** above **Windows**.
4. In SignalRGB, open **Devices → Crush 80 → Inspector**. Look for the
   **Windows Dynamic Lighting** banner and **109 named LEDs**. The plugin,
   CRC, source and frame rate can show **N/A**. The banner warns about
   features such as macros and battery indicators that this interface
   does not expose. The keyboard draws the **Fn + Space** gauge locally;
   SignalRGB does not need access to the battery level.
5. Try **Screen Ambience** and switch between bright and dark windows.
   Check that the keys, both strips and logo follow the screen.

To try Windows' own effects, exit SignalRGB from the tray and select
**Solid color** or **Rainbow** in the keyboard's Dynamic Lighting settings.

**Only the keys change after upgrading?** Leave the keyboard plugged in,
exit SignalRGB and choose **Start → Power → Restart** in Windows. Try Rainbow
again. This restored the sides and logo on the original USB port during
testing. A different USB port also worked. No reflash was needed.

### Direct USB plugin

Use this alternative for **LED Check**, **Performance Mode** or when
Dynamic Lighting is unavailable. Turn off Dynamic Lighting for Crush 80
and exit SignalRGB through the tray. Move any previous `Crush80.js` outside
the plugins folder. Copy only [signalrgb/fullboard/Crush80.js](../signalrgb/fullboard/Crush80.js) to
`Documents\WhirlwindFX\Plugins`, then restart SignalRGB. Under **Devices →
WOBKEY Crush 80 Reboot Pro RGB**, select **SignalRGB**. The plugin registers
as a keyboard and loads the [illustration](../signalrgb/Crush80.png) from
the release tag. Streaming works without the image. **Turbo** requests
60 FPS; **Normal** reduces the update rate. Keep only one copy installed.
The full-board plugin is unchanged from v1.5.0. Older 92-LED plugins are incompatible.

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
Confirm `4b26232d` with `info`. Use the **v1.5.3 flasher**:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.2.bin --yes
```

Verify `89c29ded`. If staying on v1.5.2, restore settings. External
lighting will hide the gauge again. To continue from `89c29ded` to v1.5.1:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.1.bin --yes
```

Verify `d9059e31`. If staying on v1.5.1, restore your settings. Fast
animations may freeze again. To continue from `d9059e31` to v1.5.0:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.0.bin --yes
```

Verify `fd280b1b`. If staying on v1.5.0, restore your settings. Direct USB
users can keep the same plugin. To continue from `fd280b1b` to v1.4.1:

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

- The owner upgraded one wired keyboard from v1.5.2 to v1.5.3 and confirmed
  the battery display with external lighting active. We checked the direct
  C8 plugin protocol, LampArray, charging, lock indicators and partial frames
  in the emulator. The hardware report did not distinguish between controllers.
- On one wired keyboard running v1.5.2, Windows reported 109 lamps and a
  minimum interval of 33.333 ms. The owner reported that animations ran
  without freezing and looked smoother. Actual frame rate and Windows
  batch size were not measured. The board received this image from an
  intermediate test build. The v1.5.1 ↔ v1.5.2 update paths were checked offline.
- `src/lamp_fast.S` expands Feature 10 to 135 bytes. In the emulator, a
  full frame in ascending LED order took 95 USB control events versus 126
  on v1.5.1. The direct C8 v3 protocol and the plugin remain unchanged.
- On one wired board upgraded directly from v1.5.0 to v1.5.1, Windows
  returned 109 Control, 12 Accent and 5 Branding indices. A foreground
  app set the board blue, then the strips green and the logo red using
  those selections. The Windows effect resumed on all zones after exit.
- On the same v1.5.1 board, SignalRGB 2.5.86 detected **Crush 80** through
  Windows Dynamic Lighting after a restart with the custom plugins folder
  empty. Inspector listed 109 LEDs. The owner confirmed **Screen Ambience**
  on all zones. The direct C8 v3 plugin was tested in emulation on v1.5.1.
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
  space. `src/fullboard_purposes.S` extends the direct USB plugin's HID
  collection (FF38:0080, report 13) with C8 v3. Six 64-byte OUT reports
  carry three color planes padded to 112 bytes each. Replies
  use EP3; VIA stays on interface 1 (EP6 OUT, EP4 IN).
  The [manifest](../firmware/nativeheld/manifest-indicators.json)
  identifies the exact firmware, overlay, plugin and artwork.
- `--verify` reconstructs v1.5.3 from the packaged ELFs. To build
  v1.5.3 from its assembly source and run the tests, use
  `riscv64-unknown-elf-gcc` (tested with GCC 14.2) and QuickJS or Node 22:

  ```sh
  python3 src/indicators.py
  python3 -B -m unittest discover -s tests -v
  ```

  The builder rejects images that differ from the tested binary.
  Flash only the `.bin` file.
