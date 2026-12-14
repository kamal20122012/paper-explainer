"""Blender-side helpers for paper-explainer 3D shots (runs inside Blender's Python).

Usage at the top of scenes/<stem>_3d.py:

    import sys; sys.path.insert(0, sys.argv[sys.argv.index("--bkit") + 1])
    import bkit
    T = bkit.setup()            # clean scene, theme look, render settings, timing
    ... build objects ...
    T.frame(beat=2, frac=0.5)   # frame number halfway through beat 3 (0-based beats)
    bkit.on_frame(update)       # per-frame procedural animation: update(frame, seconds)
    bkit.render()               # writes f_00001.png ... into the output folder

Conventions:
- Background is the explainer BG color, so footage and Manim scenes match.
- Colors: bkit.C["blue"] etc. are the same palette as explainer_kit.theme.
- Keep the lower ~15% of the frame free of important detail; captions go there.
- Never hard-code seconds; derive from T (the narration timing).
"""

from __future__ import annotations

import json
import math
import sys

import bpy

PALETTE = {
    "bg": "#0F1117", "ink": "#E8E6E3", "muted": "#8A8F98", "blue": "#58C4DD",
    "yellow": "#F4D35E", "green": "#83C167", "red": "#FC6255", "purple": "#A98BF5",
    "orange": "#FF9F43", "teal": "#5CD0B3", "pink": "#F28CB1", "sand": "#C8A27A",
}


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(hex_: str, a: float = 1.0) -> tuple:
    h = PALETTE.get(hex_, hex_).lstrip("#")
    return tuple(_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)


C = {k: rgba(k) for k in PALETTE}


class Timing:
    def __init__(self, d: dict):
        self.d = d
        self.fps = d["fps"]
        self.beats = d["beats"]
        self.duration = d["duration"]
        self.shot = d.get("blender", {})
        self.quality = d["quality"]
        self.n_frames = max(1, math.ceil(self.duration * self.fps))

    def t(self, beat: int, frac: float = 0.0, speech: bool = False) -> float:
        b = self.beats[beat]
        end = b["speech_end"] if speech else b["end"]
        return b["start"] + frac * (end - b["start"])

    def frame(self, beat: int, frac: float = 0.0, speech: bool = False) -> int:
        return 1 + round(self.t(beat, frac, speech) * self.fps)

    def seconds(self, frame: int) -> float:
        return (frame - 1) / self.fps


_T: Timing | None = None


def args() -> dict:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {}
    for k, v in zip(argv[::2], argv[1::2]):
        out[k.lstrip("-")] = v
    return out


def setup(engine: str = "BLENDER_EEVEE") -> Timing:
    global _T
    a = args()
    _T = Timing(json.load(open(a["timing"])))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = _T.d["width"], _T.d["height"]
    sc.render.resolution_percentage = 100
    sc.render.fps = _T.fps
    sc.frame_start, sc.frame_end = 1, _T.n_frames
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = _T.d["out"] + "/f_"
    sc.view_settings.view_transform = "Standard"  # palette colors come out as specified
    sc.view_settings.look = "None"
    try:
        sc.eevee.taa_render_samples = _T.d["samples"]
    except AttributeError:
        pass
    for attr, val in (("use_raytracing", _T.quality != "l"), ("use_shadows", True)):
        try:
            setattr(sc.eevee, attr, val)
        except AttributeError:
            pass
    world = bpy.data.worlds.new("bg")
    world.use_nodes = True
    bgn = world.node_tree.nodes["Background"]
    bgn.inputs[0].default_value = C["bg"]
    bgn.inputs[1].default_value = 1.0
    sc.world = world
    return _T


def material(name: str, color, roughness: float = 0.4, metallic: float = 0.0,
             emission: float = 0.0, alpha: float = 1.0, coat: float = 0.0):
    color = rgba(color) if isinstance(color, str) else color
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = color
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in p.inputs:
        p.inputs["Coat Weight"].default_value = coat
    if emission:
        p.inputs["Emission Color"].default_value = color
        p.inputs["Emission Strength"].default_value = emission
    if alpha < 1:
        p.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            m.blend_method = "BLEND"
    return m


def camera(location, target=(0, 0, 0), lens: float = 50.0):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    tgt = bpy.data.objects.new("cam_target", None)
    tgt.location = target
    bpy.context.scene.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    cam.location = location
    return cam, tgt


def key(obj, frame: int, **props):
    """Keyframe properties, e.g. key(cam, 120, location=(0, -8, 5))."""
    for k, v in props.items():
        setattr(obj, k, v)
        obj.keyframe_insert(data_path=k, frame=frame)


def smooth_keys(obj):
    ad = obj.animation_data
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.easing = "AUTO"
        except AttributeError:  # layered actions (Blender 5): bezier is the default
            pass


def three_point_lights(strength: float = 1.0, target=(0, 0, 0)):
    def area(name, loc, energy, size, color="#FFFFFF"):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size = energy * strength, size
        d.color = rgba(color)[:3]
        o = bpy.data.objects.new(name, d)
        o.location = loc
        bpy.context.scene.collection.objects.link(o)
        c = o.constraints.new("TRACK_TO")
        t = bpy.data.objects.new(name + "_t", None)
        t.location = target
        bpy.context.scene.collection.objects.link(t)
        c.target, c.track_axis, c.up_axis = t, "TRACK_NEGATIVE_Z", "UP_Y"
        return o

    area("key", (5, -5, 7), 380, 5)
    area("fill", (-6, -3, 4), 110, 6, "#9FC9FF")
    area("rim", (0, 7, 5), 260, 4)


_handlers = []


def on_frame(fn):
    """fn(frame:int, seconds:float) runs before each frame renders."""
    def h(scene, *_):
        fn(scene.frame_current, _T.seconds(scene.frame_current))
    _handlers.append(h)
    bpy.app.handlers.frame_change_pre.append(h)


def render(frames: str | None = None):
    """Render all frames (or 'a-b' from --frames / timing.json) to f_00001.png..."""
    sc = bpy.context.scene
    rng = frames or _T.d.get("frames")
    if rng:
        a, b = (int(x) for x in str(rng).split("-"))
        sc.frame_start, sc.frame_end = a, b
    bpy.ops.render.render(animation=True)
