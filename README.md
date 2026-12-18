# DReX PixelGrid for StageFlight 3.4

Send Blender animation or Art-Net lighting to OBS as a headerless 1920 × 1080 MDMX_Std overlay. The [Windows x64 release](https://github.com/DRexWorks/DReX-PixelGrid-StageFlight/releases/latest) includes a Blender add-on, an OBS input source, a standalone PixelGrid encoder and a 1,000-drone show.

## Preview the drone show

![1,000 animated drones form Saturn and its rings, a double helix, a butterfly and the DReX logo](demos/drone-demo.gif)

*This 19-second preview speeds up the full 32-second Blender animation.*

Open [drone-demo.blend](demos/drone-demo.blend) in Blender 5.3 and press **Spacebar**. The 32-second loop runs at 30 fps. Jump to frame 1 for Saturn, 241 for the double helix, 481 for the butterfly or 796 to check the DReX lettering. Playback works without an add-on.

To send the show to OBS, follow steps 1–3 below. The demo is already numbered and aligned. Leave rotation and offsets at zero. Press **N** in the 3D View, open **StageFlight** and click **Start** for standalone output. For a console-controlled show, set up [QLC+ and Blender](#who-switches-the-drones-on-and-off) before starting.

## Try one drone

1. Extract the release. Close OBS. Copy **both DLLs** from `OBS/obs-plugins/64bit` into the `obs-plugins/64bit` directory under your OBS Studio installation. Keep the two files together. Restart OBS.
2. In OBS, add **DReX StageFlight 3.4** under Sources. Leave **All**, **127.0.0.1** and **6454** selected. Use a 1920 × 1080 canvas and output. Reset the source transform, place it above your video and avoid scaling, cropping or filtering the grid. It stays blank until input arrives.
3. In Blender, open **Edit → Preferences → Add-ons → Install from Disk** from the menu. Choose `Blender/StageFlight.zip` without extracting it and enable **DReX StageFlight 3.4**.
4. Put a cube in a collection of its own. Set its **Object Properties → Viewport Display → Color** to red. In the 3D View press **N**, open **StageFlight**, choose that collection and click **Number collection by name** once. This writes or replaces each object's `drex_drone_index` in alphabetical order.
5. For a local preview, enable **Override drone controls**, choose **Controllable** and click **Start**. Move the cube. The black and white grid in OBS should change. Click **Stop** when finished. With the default All profile, output clears after three seconds without packets.

## Choose an OBS mode

| Mode | Encoded logical addresses |
| --- | --- |
| Lighting | U1.1 through U6.320 |
| Drones only | U6.321 through U24.105. The lighting strip and enable controls stay transparent. |
| All | Both ranges. Use this for the Blender example. |
| Auto | U6.245 values 0–2 select Lighting and 129–255 select All. Missing U6 or values 3–128 suppress output. Values 129–254 are provisional. |

An external Art-Net console can feed OBS directly. Art-Net port-address 0 maps to logical U1. Use one sender per input. For two computers set the Blender destination and OBS bind address to the OBS computer's LAN IPv4 address. Check for another listener on the same port if the grid stays blank.

## Who switches the drones on and off?

**Blender alone** — Use one OBS source in **All** mode on UDP 6454. Leave **QLC+ controls drones via OBS** unchecked. Enable **Override drone controls**, select **Controllable**, and use **Drones ON / OFF** during playback. Off sends zero on U6.243–245 while positions and colors keep streaming. Stop ends packet transmission.

**QLC+ and Blender together** — Both send directly to OBS. Stop the Blender sender before changing routing. In OBS, change the existing StageFlight source to **Lighting** and add a second **DReX StageFlight 3.4** source using **Create new**. Give them distinct names. On one computer use these settings.

| Sender | OBS source mode | Destination | Channels shown |
| --- | --- | --- | --- |
| QLC+ | Lighting | 127.0.0.1 port 6454 | U1.1–U6.320 including drone enable, park and state |
| Blender | Drones only | 127.0.0.1 port 6455 | U6.321–U24.104 positions and colors, U24.105 speed |

1. Keep both sources visible, aligned at the canvas origin at native 1920 × 1080 above the video. Use normal blending. Disable any old **All** or **Auto** source in this scene. The transparent parts of the two grids let the other source show through.
2. In [QLC+ Art-Net settings](https://docs.qlcplus.org/v4/plugins/art-net), send logical U6 to Art-Net universe **5**. Use **Standard** or **Full** transmission. Standard can leave two seconds between updates. On older StageFlight builds without the timeout setting, use **Full** to prevent blinking.
3. In Blender check **QLC+ controls drones via OBS**, confirm **Drone port** is 6455, then click **Start**. This bypasses Blender lighting and local enable settings. Save the scene to remember the choice.
4. Try U6.243–245 values **255, 0, 255** for controllable and **0, 0, 0** to clear the enable command. Check the result in the map. The Blender data grid continues moving during an off cue.

Art-Net packets start at channel 1. Blender pads the start of U6 with zeros. **Drones only** makes those slots transparent in OBS. Two senders on one port or Blender in **All** mode will not provide this separation.

## Art-Net input timeout

In OBS source properties, leave **Input timeout** at **0** for automatic timing. Lighting, All and Auto hold each universe for three seconds without a refresh. Drones only uses one second. Enter 1–10 to override the timeout in seconds. If you use All for Blender alone and want faster clearing after Stop, select 1.

A received zero turns the corresponding channel off immediately. The timeout only applies to silence. A held cue blinking at roughly one second on and one second off can indicate that the timeout is shorter than the sender refresh interval. See the [QLC+ Art-Net controller](https://github.com/mcallegari/qlcplus/blob/master/plugins/artnet/src/artnetcontroller.cpp).

## OBS streaming settings

In **Settings → Output**, set **Output Mode** to **Advanced** and open **Streaming**. Use the settings for your streaming encoder.

- **AMD hardware H.264** — Disable B-frames for StageFlight by setting **Max B-frames** to **0** when available.
- **x264 (CPU)** — Start with **veryfast** and enter `bframes=0` in **x264 Options (separated by space)**. Keep other options separated by spaces and replace any previous `bframes` value. Keep the stream service's required bitrate and keyframe interval.

The installed OBS x264 library accepted this option. A separate 120-frame libx264 test produced zero B-frames. Check motion and lettering in the actual map before relying on these settings for a show. See the [OBS x264 encoder](https://github.com/obsproject/obs-studio/blob/master/plugins/obs-x264/obs-x264.c) and [x264 option parser](https://github.com/mirror/x264/blob/master/common/base.c).

## Blender mapping

The aligned 1,000-drone demo includes the final **X +125, Y 0, Z −40** and **90° clockwise** placement in the scene. Leave all four plugin fields at zero. **Front of stage** restores zero in this demo and applies the calibrated values in unaligned scenes. Use frame **796** to check the DReX lettering.

Adjust **Clockwise (°)** while sending. Positive angles turn clockwise as seen from above in Blender. The add-on rotates around the vertical axis at the Blender origin before applying the offsets. For the opposite direction enter **−90**. Set the angle to **0** to remove rotation.

X shifts Stage Z and Y shifts negative Stage X. Increase Z to raise the show or decrease it to lower it. Drag a field or type a signed value. **Reset offsets** zeros all three axes and keeps the current angle.

Placement affects the outgoing positions only. The viewport and original animation stay unchanged. Save the scene to keep the settings. A warning counts drones clipped at the ±800 coordinate limit while sending. Reduce the offset if the formation starts to flatten.

- Use up to 1,000 objects. Existing integer indices 0–999 work without renumbering. Unnumbered objects are skipped. Duplicate or invalid indices stop output.
- Each drone sends evaluated world coordinates in −Y, X, Z order, clamped to ±800, then RGB from the object display color. Materials do not drive this color.
- Optional **Lighting data** reads an object's `drex_values` integer array, up to 2,880 values from 0 to 255. Standalone output sends all 24 universes. QLC+ mode sends only U6–U24 from Blender.
- **Override drone controls** sets U6.243–245 to 255, 0 and the selected state, clears U6.285 and writes speed to U24.105. Speed 0 is normal. Leave overrides off when supplying those lighting controls yourself.

## Standalone PixelGrid

From the extracted PixelGrid directory run `pixelgrid-stageflight.exe all input.dmx output.rgba`. Keep the DLL alongside it. Input is 24 consecutive 512-byte universes starting at U1, without packet headers. Lighting and lighting-selected Auto also accept six universes. Modes are `lighting`, `drones`, `all` and `auto`. The destination is overwritten with one top-down RGBA8 frame of 8,294,400 bytes. OBS uses the same DLL directly.

## Verification and source

The v0.1.4 package includes Blender add-on v0.1.3. Local tests covered Blender 5.3.1, OBS 33.0.3 libobs, full-frame encoding, Art-Net loopback and the demo's 1,000 drone records. A live QLC+ test confirmed the timeout fix stopped blinking. The receiver uses the latest packet per universe, zeros missing or expired universes and can display parts of adjacent sweeps.

See [build instructions and provenance](BUILD.md). The release includes matching source in `Source`. DReXWorks source is provided under [MPL-2.0](LICENSE). See the [HNode MIT notice](notices/HNode.md) and [OBS](notices/OBS.md) and [Blender](notices/Blender.md) acknowledgements.
