# Build the Windows x64 package

Work from the project root or the extracted `Source` folder. Keep the release's `demos` folder alongside `Source` when repackaging. Use an **x64 Native Tools Command Prompt for VS 2022** with MSVC, a Windows SDK and Python 3.12. No Rust toolchain or other DReX repositories are needed.

For the complete build, point the three OBS variables at a matching stock OBS development kit. The tested build used OBS 32.1.2 headers, generated configuration and x64 import library. The installed application alone may lack these files.

```bat
set "SF_BUILD_DIR=D:\DevBuild\DReX-PixelGrid-StageFlight"
set "OBS_INCLUDE=C:\sdk\obs\libobs"
set "OBS_CONFIG=C:\sdk\obs\generated"
set "OBS_LIB=C:\sdk\obs\obs.lib"
call build.cmd
py -3.12 -B tests\check.py
py -3.12 -B tests\obs.py "C:\Program Files\obs-studio\bin\64bit"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup --python-exit-code 1 --python tests\blender.py
py -3.12 -B package.py
```

Adjust the example paths. OBS_INCLUDE contains obs-module.h and OBS_CONFIG contains obsconfig.h. Stop on a failing command. For just the encoder and receiver tests, run `build.cmd grid` and `tests\check.py` through Python. The encoder test intentionally exercises two invalid inputs. The headless libobs test can emit graphics-context diagnostics during shutdown.

Binaries go in `%SF_BUILD_DIR%\bin`. The release ZIP and SHA-256 file go in `%SF_BUILD_DIR%\dist`. With no SF_BUILD_DIR, the scripts use the local build directory. Run a full successful build before packaging.

## Where the code came from

The starting points were local working copies, including uncommitted plugin changes. The commit IDs identify their base revisions.

| Project | Base | StageFlight subset |
| --- | --- | --- |
| [DReX-PixelGrid](https://github.com/DRexWorks/DReX-PixelGrid) | c5801b8837a8d4ac0424457281d6597d4fd8daa8 | Three original SF3.4 profiles, MDMX block geometry, CRC and Auto rules |
| [DReX-OBS-Plugins](https://github.com/DRexWorks/DReX-OBS-Plugins) | 7dd95406623bb02b52a49acbdff2977f943ef502 | Adapted stock OBS source, UDP loop and visibility controls |
| [DReX-Blender-Plugins](https://github.com/DRexWorks/DReX-Blender-Plugins) | 27228a4773d30ba439e2d8c6db169652825577bd | SyncTool drone encoding, object properties and ArtDmx packet construction |

The dedicated C++ DLL ports the relevant Rust encoder logic. It outputs OBS-ready top-down frames. Static profiles keep the last five unused channel lanes transparent and include zeros for them in the CRC. The JSON files are test references. The DLL needs no external catalog. The CLI is specific to this package and has its own arguments.

Blender uses a main-thread timer to sample the evaluated scene. StageFlight control addresses and the 1,000-record limit were cross-checked against the local DroneSync mapping. The add-on does not require DroneSync, Skybrush or a second executable.

The package excludes OBS and Blender host files, SDKs, unrelated codecs, swarm and benchmark tools, template browsers, fonts and artwork. Keep the source, license and notices together when sharing the archive.
