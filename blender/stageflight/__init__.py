# SPDX-License-Identifier: MPL-2.0
bl_info = {
    "name": "DReX StageFlight 3.4", "author": "DReXWorks",
    "version": (0, 1, 3), "blender": (4, 2, 0),
    "location": "3D View > Sidebar > StageFlight", "category": "Animation",
    "description": "Send evaluated drone positions and colors to StageFlight over Art-Net",
}

import math
import socket
import bpy
from bpy.app.handlers import persistent
from bpy.props import (PointerProperty, EnumProperty, IntProperty, StringProperty,
                       BoolProperty, FloatVectorProperty, FloatProperty)
from mathutils import Vector
from .mapping import packets

_output = None
_scene = None
_sequence = 1
_status = "Stopped"
_clipped = 0


class Settings(bpy.types.PropertyGroup):
    drones: PointerProperty(name="Drones", type=bpy.types.Collection)
    clockwise: FloatProperty(
        name="Clockwise (°)", default=0, min=-360, max=360, precision=1, step=100, options=set(),
        description="Rotate around Blender's vertical axis through the origin, viewed from above, before shifting")
    offset: FloatVectorProperty(
        name="Drone offset", size=3, default=(0, 0, 0), options=set(),
        soft_min=-800, soft_max=800, precision=2, step=100,
        description="Add Blender world units to all transmitted drones. The scene stays in place")
    lighting: PointerProperty(name="Lighting data", type=bpy.types.Object)
    qlc: BoolProperty(name="QLC+ controls drones via OBS", default=False, options=set(),
                      description="Use a separate OBS Drones only source. QLC+ sends lighting and enable commands directly to OBS")
    drone_port: IntProperty(name="Drone port", min=1, max=65535, default=6455, options=set())
    control: BoolProperty(name="Override drone controls", default=False)
    enabled: BoolProperty(name="Drones on", default=True,
                          description="Send the local enable and state values. Off clears both enable channels and state")
    state: EnumProperty(name="Drone state", items=[
        ("0", "Barge", ""), ("1", "North stage", ""),
        ("2", "Side stage", ""), ("255", "Controllable", "")])
    speed: IntProperty(name="Speed", min=0, max=255)
    host: StringProperty(name="OBS IPv4", default="127.0.0.1")
    port: IntProperty(name="Port", min=1, max=65535, default=6454)
    rate: IntProperty(name="Updates / second", min=1, max=60, default=30)


def capture(scene, graph):
    global _clipped
    s = scene.sf_output
    records = []
    offset = Vector(s.offset)
    angle = math.radians(s.clockwise)
    cosine, sine = round(math.cos(angle), 15), round(math.sin(angle), 15)
    clipped = 0
    if s.drones:
        for obj in s.drones.all_objects:
            if "drex_drone_index" not in obj:
                continue
            evaluated = obj.evaluated_get(graph)
            position = evaluated.matrix_world.translation
            if angle:
                x, y, z = position
                position = Vector((cosine*x + sine*y, cosine*y - sine*x, z))
            position = position + offset
            if max(abs(position.x), abs(position.y), abs(position.z)) > 800:
                clipped += 1
            records.append((obj["drex_drone_index"], position, tuple(evaluated.color)))
    _clipped = clipped
    lighting = b""
    if s.lighting and not s.qlc:
        evaluated = s.lighting.evaluated_get(graph)
        if "drex_values" not in evaluated:
            raise ValueError("Lighting object needs drex_values")
        lighting = bytes(list(evaluated["drex_values"]))
    if s.qlc:
        # ArtDmx always starts at slot 1. OBS masks U6.1–320 in Drones only.
        return packets(records, b"", None, s.speed, _sequence, drones_only=True)
    return packets(records, lighting, int(s.state) if s.control else None, s.speed,
                   _sequence, enabled=s.enabled)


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
        previous = _clipped
        frames = capture(_scene, bpy.context.evaluated_depsgraph_get())
        if previous != _clipped:
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    if area.type == "VIEW_3D":
                        area.tag_redraw()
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


class ResetOffset(bpy.types.Operator):
    bl_idname = "stageflight.reset_offset"
    bl_label = "Reset offsets"
    bl_description = "Clear X, Y and Z shifts while keeping rotation"
    bl_options = {"UNDO"}

    def execute(self, context):
        context.scene.sf_output.offset = (0, 0, 0)
        return {"FINISHED"}


class StageFront(bpy.types.Operator):
    bl_idname = "stageflight.stage_front"
    bl_label = "Front of stage"
    bl_description = "Restore the calibrated stage position, accounting for the aligned demo"
    bl_options = {"UNDO"}

    def execute(self, context):
        s = context.scene.sf_output
        aligned = context.scene.get("sf_front_aligned", False)
        s.offset = (0, 0, 0) if aligned else (125, 0, -40)
        s.clockwise = 0 if aligned else 90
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
            _output.connect((s.host, s.drone_port if s.qlc else s.port))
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
        col.prop(s, "qlc")
        if s.qlc:
            col.label(text="OBS input: Drones only")
            col.label(text="Use a separate QLC+ Lighting source")
        else:
            col.prop(s, "lighting")
            col.prop(s, "control")
        for field in ("host", "drone_port" if s.qlc else "port", "rate"):
            col.prop(s, field)
        if s.control and not s.qlc:
            self.layout.prop(s, "enabled", toggle=True, text="Drones ON" if s.enabled else "Drones OFF")
            if s.enabled:
                self.layout.prop(s, "state")
        if s.qlc or s.control:
            self.layout.prop(s, "speed")
        box = self.layout.box()
        box.label(text="Drone placement · output only")
        box.prop(s, "clockwise")
        axes = box.column(align=True)
        for i, label in enumerate(("X → Stage Z", "Y → Stage −X", "Z → Height")):
            axes.prop(s, "offset", index=i, text=label)
        box.operator(ResetOffset.bl_idname, icon="LOOP_BACK")
        box.operator(StageFront.bl_idname)
        if _output and _clipped:
            box.label(text=f"{_clipped} clipped at ±800", icon="ERROR")
        self.layout.label(text=_status)
        self.layout.operator(Toggle.bl_idname, text="Stop" if _output else "Start")


classes = (Settings, Assign, ResetOffset, StageFront, Toggle, Panel)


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
