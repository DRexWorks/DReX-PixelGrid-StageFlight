# SPDX-License-Identifier: MPL-2.0
"""StageFlight 3.4 channel mapping and ArtDmx framing."""
import math

def drone_record(location, color):
    values = tuple(location) + tuple(color[:3])
    if len(values) != 6 or not all(math.isfinite(v) for v in values):
        raise ValueError("drone values must be finite XYZ/RGB")
    result = bytearray()
    # Preserved historical nine-slot mapping: world X,Z,Y = -Blender Y,X,Z.
    for value in (-location[1], location[0], location[2]):
        value = round((max(-800., min(800., value)) + 800.) * 65535. / 1600.)
        result.extend(value.to_bytes(2, "big"))
    result.extend(max(0, min(255, round(v*255.))) for v in color[:3])
    return bytes(result)


def packets(records, lighting, state, speed, sequence, *, enabled=True, drones_only=False):
    """An entire StageFlight sweep, in Art-Net Port-Address order."""
    if len(lighting) > 2880:
        raise ValueError("Lighting exceeds 2,880 slots")
    if not records and (drones_only or not lighting):
        raise ValueError("Number drones or choose a lighting object first")
    data = bytearray(24 * 512)
    if not drones_only:
        data[:len(lighting)] = lighting
    if drones_only:
        data[11880] = speed
    elif state is not None:
        data[5*512 + 242:5*512 + 245] = bytes((255, 0, state)) if enabled else bytes(3)
        data[5*512 + 284] = 0
        data[11880] = speed
    seen = set()
    for index, location, color in records:
        if type(index) is not int or not 0 <= index < 1000 or index in seen:
            raise ValueError("Drone indices must be unique integers from 0 to 999")
        seen.add(index)
        start = 2880 + index * 9
        data[start:start + 9] = drone_record(location, color)
    return [packet(u + 1, data[u*512:(u+1)*512], sequence)
            for u in range(5 if drones_only else 0, 24)]

def packet(universe,values,sequence):
    if not 1<=universe<=32768 or len(values)!=512: raise ValueError("invalid universe")
    return b"Art-Net\0\x00\x50\x00\x0e"+bytes((sequence,0))+(universe-1).to_bytes(2,"little")+b"\x02\x00"+bytes(values)
