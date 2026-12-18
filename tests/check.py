# SPDX-License-Identifier: MPL-2.0
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
build = Path(os.environ.get("SF_BUILD_DIR", root / "build"))
sys.path.insert(0, str(root / "blender/stageflight"))
from mapping import packets

subprocess.run([build / "bin/receiver-test.exe"], check=True)
drone = (999, (800, 800, 0), (1, 0, 0))
try:
    packets([drone, drone], b"", None, 0, 1)
    raise AssertionError("duplicate accepted")
except ValueError:
    pass
sweep = packets([drone], bytes([1, 2, 4, 8, 16, 32]), 255, 42, 1)
data = bytearray(b"".join(p[18:] for p in sweep))
assert data[11871:11881] == bytes.fromhex("0000 ffff 8000 ff0000 2a")


def reference(region):
    result = bytearray(1920 * 1080 * 4)
    start = region["source_channel"]
    end = start + region["channel_count"]
    for i in range(start, end, 6):
        group = region["destination_group"] + (i - start) // 6
        strip, col = divmod(group, 480)
        chunk = data[i:min(end, i+6)]
        bits = "".join(f"{b:08b}" for b in chunk)
        crc = 0
        for bit in bits.ljust(48, "0"):
            crc = (crc * 2 + int(bit)) ^ (19 if crc >= 8 else 0)
        if i == 0:
            assert crc == 11  # PixelGrid mdmx.rs reference vector
        for j, bit in enumerate(bits.ljust(48) + f"{crc:04b}"):
            if bit == " ":
                continue
            row = (bytes([255 if bit == "1" else 0])*3 + b"\xff") * 4
            for y in range(4):
                offset = ((strip*208 + j*4 + y)*1920 + col*4)*4
                result[offset:offset+16] = row
    return result


with TemporaryDirectory(dir=build) as tmp:
    src, dst = Path(tmp)/"frame.dmx", Path(tmp)/"out.rgba"
    def encode(mode, expected=0):
        src.write_bytes(data)
        rc = subprocess.run([build/"bin/pixelgrid-stageflight.exe", mode, src, dst]).returncode
        assert rc == expected, (mode, rc)
        if not rc:
            return dst.read_bytes()
    for mode in ("Lighting", "Drones", "All"):
        profile = json.loads((root / f"profiles/SF3.4_{mode}.json").read_text())
        assert encode(mode.lower()) == reference(profile["regions"][0]), mode
    # Two independent OBS inputs. Only Blender owns U6.321 through U24.105.
    original = data[:]
    motion = [(0, (0, 0, 100), (0, 1, 0)), drone]
    stream = packets(motion, bytes([255])*2880, 255, 42, 1, drones_only=True)
    data[:] = bytes(5*512) + b"".join(p[18:] for p in stream)
    assert not any(data[:2880])
    drones = encode("drones")
    boundary = 1920 * 208 * 4
    assert not any(drones[:boundary])
    for command in (b"\xff\x00\xff", bytes(3), b"\xff\x00\x02"):
        data[2802:2805] = command
        data[2844] = 17
        data[2879] = 99
        lighting = encode("lighting")
        assert not any(lighting[boundary:])
        assert lighting[:boundary] + drones[boundary:] == encode("all")
    data[:] = original
    assert encode("auto") == encode("all")
    data[2804] = 3
    encode("auto", 2)
    data[2804] = 0
    del data[3072:]
    assert encode("auto") == encode("lighting")
    encode("all", 2)
print("PASS receiver, drone boundaries, full-frame RGBA, CRC and Auto")
