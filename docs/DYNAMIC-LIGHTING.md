# Windows Dynamic Lighting + SignalRGB · v1.4.0

[Русский](DYNAMIC-LIGHTING.ru.md) · [Install](#install) · [Switch controllers](#switch-controllers) · [Rollback](#rollback)

Control the **WOBKEY Crush 80 Reboot Pro RGB** from Windows 11 Settings.
The keyboard exposes a standard USB HID LampArray with 92 LED addresses.
Windows needs no plugin or vendor utility. You can also use SignalRGB
or the keyboard's built-in Fn effects.

> [!WARNING]
> **Experimental. Wired USB `320f:5055` on the Reboot Pro RGB only.**
> v1.4.0 uses the VIA macro player's space for LampArray. VIA can read
> and write macro data, but assigned macros do not play. If you rely on
> them, use [preview.1](PER-KEY-RGB.md). Every flash resets settings.
> Rollback requires working USB and OTA; recovery is not guaranteed.

## Install

Use the extracted `Crush80-NativeHeld-v1.4.0.zip` for the entire
procedure, including rollback. It contains v1.4.0, the flasher, the optional
plugin and two earlier images for upgrades and rollback (preview.1 and v1.3.4).
The v1.4.0 firmware is byte-identical to v1.4.0-preview.2.

1. Export your VIA layout and macros and note the RGB settings. Close VIA
   and exit SignalRGB from the system tray. Connect by cable and select
   wired mode. Do not flash over the receiver.
2. Install Python 3 and HIDAPI. Windows users can replace `python3` with
   `py -3` and set `CRUSH80_HIDAPI_LIBRARY` to the full path to `hidapi.dll`
   if needed. From the archive root:

   ```sh
   python3 src/lamparray.py --verify
   python3 tools/crush80.py info
   ```

   `--verify` checks local files offline. Use the **device CRC** from `info`:

   | CRC | Installed firmware | Next step |
   |---|---|---|
   | `0f7ea785` | v1.4.0 or preview.2 | Skip flashing. Choose a controller below. |
   | `ac97b4fa` | preview.1 | Continue to step 3. |
   | `94381247` | v1.3.4 | [Install preview.1](PER-KEY-RGB.md#install-from-nativeheld-v134) first. Verify `ac97b4fa`, then continue here. Restore settings after the final flash. |
   | Other | Different firmware | Stop. Check the [v1.3.4 upgrade guide](../README.md#install-v134-from-an-earlier-supported-firmware) before proceeding. |

3. Only from `ac97b4fa`, run:

   ```sh
   python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0.bin --yes
   ```

4. Wait for `0f7ea785`. If the updater reports OTA success but loses the
   device during reboot, reconnect and run `info` again. Do not repeat the
   flash on a verification timeout. Once verified, restore settings in VIA
   and close VIA.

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

**SignalRGB:** Exit through the tray. Move any previous `Crush80.js` outside
the plugins folder. Copy only [Crush80.js](../signalrgb/Crush80.js) to
`Documents\WhirlwindFX\Plugins`, then restart SignalRGB. Under **Devices →
WOBKEY Crush 80 Reboot Pro RGB**, select **SignalRGB**. The plugin registers
as a keyboard and loads the [illustration](../signalrgb/Crush80.png) from
the release tag. Streaming works without the image. **Turbo** requests
60 FPS; **Normal** reduces the update rate. [Preview.1 measurements](PER-KEY-RGB.md#performance-mode)
apply to direct SignalRGB streaming only.

**If Windows keeps control:** The background priority list applies to apps
using Windows lighting. Our plugin sends frames directly over USB. While
Windows owns the lights the firmware ignores these frames. Disable Dynamic
Lighting for Crush 80, then switch **Keyboard / Windows → SignalRGB** to
retry. Selecting **Keyboard / Windows** alone stops the plugin; it does
not change the Windows setting. Exit SignalRGB before using VIA because
they share a HID interface.

## Rollback

Back up again, close both apps and disable Dynamic Lighting for the board.
Confirm `0f7ea785` with `info`. Use the **v1.4.0 flasher**:

```sh
python3 tools/crush80.py flash firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0-preview.1.bin --yes
```

Verify `ac97b4fa`. This restores macro playback and removes LampArray.
Restore your settings or [continue to v1.3.4](PER-KEY-RGB.md#roll-back-to-v134)
before restoring. Both downgrade steps were checked offline only.

## Verification and limits

- On one keyboard, Windows detected `Crush 80` as an enabled LampArray and
  the owner confirmed lighting control. With direct streaming disabled,
  Windows retained control even when SignalRGB had background priority.
  SignalRGB presets and screen capture were tested on preview.1.
- Only the main key field streams over USB. The keyboard controls the logo,
  side lights and indicators. No Bluetooth or 2.4 GHz streaming. Positions
  include alternative switch footprints and are approximate. Physical
  refresh rate, latency and current draw have not been measured.
- `src/lamparray.S` adds six Feature reports (IDs 7–12) on USB interface 3
  via EP0. The OTA collection on interface 2 is unchanged. The overlay
  compacts the OEM keycode table and reuses macro playback code and scratch
  space. The [manifest](../firmware/nativeheld/manifest-lamparray.json)
  identifies the exact firmware, overlay, plugin and artwork.
- `--verify` reconstructs preview.1 and v1.4.0 from the packaged ELFs. To build
  v1.4.0 from its assembly source and run the tests, use
  `riscv64-unknown-elf-gcc` (tested with GCC 14.2) and QuickJS or Node 22:

  ```sh
  python3 src/lamparray.py
  python3 -B -m unittest discover -s tests -v
  ```

  The builder rejects images that differ from the tested binary.
  Flash only the `.bin` file.
