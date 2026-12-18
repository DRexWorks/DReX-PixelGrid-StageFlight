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
    assert bpy.ops.stageflight.toggle() == {"FINISHED"}
addon.unregister()
assert not bpy.app.timers.is_registered(addon.tick)
print("PASS Blender registration, assignment, evaluation, loopback and shutdown")
