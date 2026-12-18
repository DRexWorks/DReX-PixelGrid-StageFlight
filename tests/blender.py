# SPDX-License-Identifier: MPL-2.0
import sys
import bpy
import socket
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
import stageflight as addon

addon.register()
scene = bpy.context.scene
settings = scene.sf_output
collection = bpy.data.collections.new("StageFlight test")
scene.collection.children.link(collection)
settings.drones = collection
obj = bpy.data.objects.new("001", None)
collection.objects.link(obj)
obj.location = (800, 800, 0)
obj.color = (1, 0, 0, 1)
settings.control = True
settings.state = "255"
settings.speed = 42
assert bpy.ops.stageflight.assign() == {"FINISHED"}
bpy.context.view_layer.update()
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as listener:
    listener.bind(("127.0.0.1", 0))
    listener.settimeout(2)
    settings.port = listener.getsockname()[1]
    assert bpy.ops.stageflight.toggle() == {"FINISHED"}
    assert addon.tick() > 0
    packets = [listener.recv(531) for _ in range(24)]
    assert all(len(p) == 530 and p[14] == i for i, p in enumerate(packets))
    data = b"".join(p[18:] for p in packets)
    assert data[2802:2805] == bytes([255, 0, 255])
    assert data[2880:2889] == bytes.fromhex("0000 ffff 8000 ff0000")
    assert data[11880] == 42
    assert tuple(settings.offset) == (0, 0, 0)
    settings.offset = (-800, -1600, 400)
    assert addon.tick() > 0
    shifted = b"".join(listener.recv(531)[18:] for _ in range(24))
    assert shifted[2880:2886] == bytes.fromhex("ffff 8000 bfff")
    assert shifted[:2880] == data[:2880] and shifted[2886:] == data[2886:]
    assert tuple(obj.location) == (800, 800, 0) and addon._clipped == 0
    settings.offset = (1, 0, 0)
    addon.capture(scene, bpy.context.evaluated_depsgraph_get())
    assert addon._clipped == 1
    assert bpy.ops.stageflight.reset_offset() == {"FINISHED"}
    assert addon.tick() > 0
    assert b"".join(listener.recv(531)[18:] for _ in range(24)) == data
    assert addon._clipped == 0
    obj.location = (10, 20, 100)
    bpy.context.view_layer.update()
    assert bpy.ops.stageflight.stage_front() == {"FINISHED"}
    assert settings.clockwise == 90 and tuple(settings.offset) == (125, 0, -40)
    assert addon.tick() > 0
    front = b"".join(listener.recv(531)[18:] for _ in range(24))
    expected = addon.mapping.drone_record((145, -10, 60), obj.color)
    assert front[2880:2889] == expected
    assert front[:2880] == data[:2880] and front[2889:] == data[2889:]
    assert tuple(obj.location) == (10, 20, 100)
    settings.enabled = False
    assert addon.tick() > 0
    off = b"".join(listener.recv(531)[18:] for _ in range(24))
    assert off[2802:2805] == bytes(3) and off[2880:] == front[2880:]
    settings.enabled = True
    assert addon.tick() > 0
    assert b"".join(listener.recv(531)[18:] for _ in range(24)) == front
    assert bpy.ops.stageflight.toggle() == {"FINISHED"}
    settings.qlc = True
    settings.drone_port = listener.getsockname()[1]
    settings.port = 1
    settings.lighting = obj  # No lighting data needed when QLC+ owns lighting.
    assert bpy.ops.stageflight.toggle() == {"FINISHED"}
    assert addon.tick() > 0
    sweep = [listener.recv(531) for _ in range(19)]
    assert [p[14] for p in sweep] == list(range(5, 24))
    body = b"".join(p[18:] for p in sweep)
    assert body[:320] == bytes(320) and body[320:] == front[2880:]
    assert bpy.ops.stageflight.reset_offset() == {"FINISHED"}
    assert settings.clockwise == 90
    assert bpy.ops.stageflight.toggle() == {"FINISHED"}
addon.unregister()
assert not bpy.app.timers.is_registered(addon.tick)
print("PASS Blender registration, assignment, evaluation, loopback and shutdown")
