# SPDX-License-Identifier: MPL-2.0
"""Assemble the exact release contents without collecting build caches or local settings."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
demo = Path("demos/drone-demo.blend")
demo_file = root / demo
if not demo_file.exists() and root.name == "Source":
    demo_file = root.parent / demo
build = Path(os.environ.get("SF_BUILD_DIR", root / "build"))
dist = build / "dist"
dist.mkdir(parents=True, exist_ok=True)
addon = BytesIO()
with ZipFile(addon, "w", ZIP_DEFLATED) as z:
    for file in ("__init__.py", "mapping.py"):
        z.write(root / "blender/stageflight" / file, "stageflight/" + file)
    z.write(root / "LICENSE", "stageflight/LICENSE")

(dist / "StageFlight-Blender-0.1.3.zip").write_bytes(addon.getvalue())
release = dist / "DReX-PixelGrid-StageFlight-0.1.4-win64.zip"
with ZipFile(release, "w", ZIP_DEFLATED) as z:
    z.write(demo_file, demo.as_posix())
    z.writestr("Blender/StageFlight.zip", addon.getvalue())
    for folder, binary in (("OBS/obs-plugins/64bit", "drex-stageflight.dll"),
                           ("PixelGrid", "pixelgrid-stageflight.exe")):
        for name in (binary, "stageflight-grid.dll"):
            z.write(build / "bin" / name, folder + "/" + name)
    for name in ("README.md", "LICENSE", "BUILD.md", "notices/HNode.md",
                 "notices/Blender.md", "notices/OBS.md"):
        z.write(root / name, name)
    for name in ("build.cmd", "package.py", ".gitignore", "obs/receiver.hpp",
                 "obs/source.cpp", "pixelgrid/stageflight.cpp", "pixelgrid/stageflight.h",
                 "pixelgrid/main.cpp", "tests/receiver.cpp", "tests/obs.py", "tests/check.py",
                 "tests/blender.py", "blender/stageflight/__init__.py", "blender/stageflight/mapping.py",
                 "profiles/SF3.4_All.json", "profiles/SF3.4_Drones.json", "profiles/SF3.4_Lighting.json"):
        z.write(root / name, "Source/" + name)
    for name in ("README.md", "LICENSE", "BUILD.md", "notices/HNode.md",
                 "notices/Blender.md", "notices/OBS.md"):
        z.write(root / name, "Source/" + name)
with ZipFile(release) as z:
    assert z.testzip() is None
    with ZipFile(BytesIO(z.read("Blender/StageFlight.zip"))) as plugin:
        assert plugin.testzip() is None
        for name in plugin.namelist():
            if name.endswith(".py"):
                compile(plugin.read(name), name, "exec")
digest = sha256(release.read_bytes()).hexdigest()
release.with_suffix(".zip.sha256").write_text(f"{digest}  {release.name}\n", encoding="ascii")
print(release, digest)
