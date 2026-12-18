# DReX PixelGrid for StageFlight 3.4

Send Blender animation or Art-Net lighting to OBS as a headerless 1920 × 1080 MDMX_Std overlay. This Windows x64 preview includes a Blender add-on, an OBS input source and a standalone PixelGrid encoder.

## Try one drone

1. Extract the release. Close OBS. Copy **both DLLs** from `OBS/obs-plugins/64bit` into the `obs-plugins/64bit` directory under your OBS Studio installation. Keep the two files together. Restart OBS.
2. In OBS, add **DReX StageFlight 3.4** under Sources. Leave **All**, **127.0.0.1** and **6454** selected. Use a 1920 × 1080 canvas and output. Reset the source transform, place it above your video and avoid scaling, cropping or filtering the grid. It stays blank until input arrives.
3. In Blender, open **Edit → Preferences → Add-ons → Install from Disk** from the menu. Choose `Blender/StageFlight.zip` without extracting it and enable **DReX StageFlight 3.4**.
4. Put a cube in a collection of its own. Set its **Object Properties → Viewport Display → Color** to red. In the 3D View press **N**, open **StageFlight**, choose that collection and click **Number collection by name** once. This writes or replaces each object's `drex_drone_index` in alphabetical order.
5. For a local preview, enable **Override drone controls**, choose **Controllable** and click **Start**. Move the cube. The black and white grid in OBS should change. Click **Stop** when finished. Output clears after about one second without packets.

## Choose an OBS mode

| Mode | Encoded logical addresses |
| --- | --- |
| Lighting | U1.1 through U6.320 |
| Drones only | U6.321 through U24.105. The lighting strip and enable controls stay transparent. |
| All | Both ranges. Use this for the Blender example. |
| Auto | U6.245 values 0–2 select Lighting and 129–255 select All. Missing U6 or values 3–128 suppress output. Values 129–254 are provisional. |

An external Art-Net console can feed OBS directly. Art-Net port-address 0 maps to logical U1. Use one sender per input. For two computers set the Blender destination and OBS bind address to the OBS computer's LAN IPv4 address. Check for another listener on the same port if the grid stays blank.

## Blender mapping

- Use up to 1,000 objects. Existing integer indices 0–999 work without renumbering. Unnumbered objects are skipped. Duplicate or invalid indices stop output.
- Each drone sends evaluated world coordinates in −Y, X, Z order, clamped to ±800, then RGB from the object display color. Materials do not drive this color.
- Optional **Lighting data** reads an object's `drex_values` integer array, up to 2,880 values from 0 to 255. Blender sends all 24 universes and fills unused slots with zero. It does not merge a separate console feed.
- **Override drone controls** sets U6.243–245 to 255, 0 and the selected state, clears U6.285 and writes speed to U24.105. Speed 0 is normal. Leave overrides off when supplying those lighting controls yourself.

## Standalone PixelGrid

From the extracted PixelGrid directory run `pixelgrid-stageflight.exe all input.dmx output.rgba`. Keep the DLL alongside it. Input is 24 consecutive 512-byte universes starting at U1, without packet headers. Lighting and lighting-selected Auto also accept six universes. Modes are `lighting`, `drones`, `all` and `auto`. The destination is overwritten with one top-down RGBA8 frame of 8,294,400 bytes. OBS uses the same DLL directly.

## Verification and source

Tested locally with Blender 5.2.3 and OBS 33.0.3 libobs. Full-frame encoder tests, Blender loopback and headless OBS registration and port binding passed. Visible OBS output, stream compression and in-world reception still need a live check. The receiver uses the latest packet per universe, zeros missing or stale universes after one second and can display parts of adjacent sweeps.

See [build instructions and provenance](BUILD.md). The release includes matching source in `Source`. DReXWorks source is provided under [MPL-2.0](LICENSE). See the [HNode MIT notice](notices/HNode.md) and [OBS](notices/OBS.md) and [Blender](notices/Blender.md) acknowledgements.
