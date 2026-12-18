# SPDX-License-Identifier: MPL-2.0
bl_info = {
    "name": "DReX StageFlight 3.4", "author": "DReXWorks",
    "version": (0, 1, 0), "blender": (4, 2, 0),
    "location": "3D View > Sidebar > StageFlight", "category": "Animation",
    "description": "Send evaluated drone positions and colors to StageFlight over Art-Net",
}

import socket
import bpy
from bpy.app.handlers import persistent
from bpy.props import PointerProperty, EnumProperty, IntProperty, StringProperty, BoolProperty
from .mapping import packets

_output = None
_scene = None
_sequence = 1
_status = "Stopped"


class Settings(bpy.types.PropertyGroup):
    drones: PointerProperty(name="Drones", type=bpy.types.Collection)
    lighting: PointerProperty(name="Lighting data", type=bpy.types.Object)
    control: BoolProperty(name="Override drone controls", default=False)
    state: EnumProperty(name="Drone state", items=[
        ("0", "Barge", ""), ("1", "North stage", ""),
        ("2", "Side stage", ""), ("255", "Controllable", "")])
    speed: IntProperty(name="Speed", min=0, max=255)
    host: StringProperty(name="OBS IPv4", default="127.0.0.1")
    port: IntProperty(name="Port", min=1, max=65535, default=6454)
    rate: IntProperty(name="Updates / second", min=1, max=60, default=30)


def capture(scene, graph):
    s = scene.sf_output
    records = []
    if s.drones:
        for obj in s.drones.all_objects:
            if "drex_drone_index" not in obj:
                continue
            evaluated = obj.evaluated_get(graph)
            records.append((obj["drex_drone_index"], evaluated.matrix_world.translation.copy(),
                            tuple(evaluated.color)))
    lighting = b""
    if s.lighting:
        evaluated = s.lighting.evaluated_get(graph)
        if "drex_values" not in evaluated:
            raise ValueError("Lighting object needs drex_values")
        lighting = bytes(list(evaluated["drex_values"]))
    return packets(records, lighting, int(s.state) if s.control else None, s.speed, _sequence)


@persistent
def stop(_=None):
    global _output, _scene, _status
    if _output:
        _output.close()
    _output = _scene = None
    _status = "Stopped"
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)


def tick():
    global _sequence, _status, _output, _scene
    try:
        if bpy.context.scene != _scene:
            raise ValueError("Scene changed")
        s = _scene.sf_output
        frames = capture(_scene, bpy.context.evaluated_depsgraph_get())
        for frame in frames:
            _output.send(frame)
        _sequence = _sequence % 255 + 1
        return 1 / s.rate
    except Exception as exc:
        if _output:
            _output.close()
        _output = _scene = None
        _status = f"Stopped - {exc}"
        print("StageFlight", _status)
        return None


class Assign(bpy.types.Operator):
    bl_idname = "stageflight.assign"
    bl_label = "Number collection by name"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        collection = context.scene.sf_output.drones
        objects = sorted(collection.all_objects, key=lambda o: o.name) if collection else []
        if not 1 <= len(objects) <= 1000 or any(not o.is_editable for o in objects):
            self.report({"ERROR"}, "Choose a collection with 1 to 1,000 editable objects")
            return {"CANCELLED"}
        for i, obj in enumerate(objects):
            obj["drex_drone_index"] = i
        return {"FINISHED"}


class Toggle(bpy.types.Operator):
    bl_idname = "stageflight.toggle"
    bl_label = "Toggle StageFlight"

    def execute(self, context):
        global _output, _scene, _status
        if _output:
            stop()
            return {"FINISHED"}
        try:
            _scene = context.scene
            s = _scene.sf_output
            socket.inet_pton(socket.AF_INET, s.host)
            capture(_scene, context.evaluated_depsgraph_get())
            _output = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            _output.setblocking(False)
            _output.connect((s.host, s.port))
            _status = "Sending"
            bpy.app.timers.register(tick)
            return {"FINISHED"}
        except Exception as exc:
            stop()
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}


class Panel(bpy.types.Panel):
    bl_label = "DReX StageFlight 3.4"
    bl_idname = "VIEW3D_PT_stageflight"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "StageFlight"

    def draw(self, context):
        s = context.scene.sf_output
        col = self.layout.column()
        col.enabled = _output is None
        col.prop(s, "drones")
        col.operator(Assign.bl_idname)
        col.prop(s, "lighting")
        col.prop(s, "control")
        if s.control:
            col.prop(s, "state")
            col.prop(s, "speed")
        for field in ("host", "port", "rate"):
            col.prop(s, field)
        self.layout.label(text=_status)
        self.layout.operator(Toggle.bl_idname, text="Stop" if _output else "Start")


classes = (Settings, Assign, Toggle, Panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.sf_output = PointerProperty(type=Settings)
    bpy.app.handlers.load_pre.append(stop)


def unregister():
    stop()
    bpy.app.handlers.load_pre.remove(stop)
    del bpy.types.Scene.sf_output
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
