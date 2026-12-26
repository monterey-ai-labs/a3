# Render with Blender 5.3. Keep source models and plates in the private working directory.
import bpy as b
import os
import random
import time
import json
from pathlib import Path
from math import pi, sin
from mathutils import Vector as V, Euler, Quaternion
from bpy_extras.object_utils import world_to_camera_view as w2c

base = Path(".local/a3call").resolve()
os.chdir(base)
b.ops.wm.read_factory_settings(use_empty=True)
S = b.context.scene
r = S.render
opts = os.environ
fps = 24
width = int(opts.get("W", 1280))
out = Path(opts.get("OUT", "frames"))
out.mkdir(exist_ok=True)
S.render.engine = "CYCLES"
p = b.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"
p.refresh_devices()
for d in p.devices:
    d.use = d.type == "METAL"
S.cycles.device = "GPU"
S.cycles.samples = int(opts.get("SPP", 5))
S.cycles.use_adaptive_sampling = False
S.cycles.use_denoising = True
S.cycles.denoiser = "OPENIMAGEDENOISE"
S.cycles.max_bounces = 3
S.cycles.diffuse_bounces = 1
S.cycles.glossy_bounces = 1
S.cycles.transparent_max_bounces = 4
S.cycles.sample_clamp_indirect = 1.8
S.cycles.blur_glossy = 1.3
r.resolution_x = width
r.resolution_y = int(width * 9 / 16)
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.color_depth = "8"
r.image_settings.compression = 10
r.use_persistent_data = True
r.film_transparent = False
r.fps = fps
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = -0.15
S.world = b.data.worlds.new("Environment")
S.world.use_nodes = True


def node(t, n):
    return t.node_tree.nodes.new("ShaderNode" + n)


def connect(t, a, x, c, y):
    t.node_tree.links.new(a.outputs[x], c.inputs[y])


def make(name, color, rough=0.4, metal=0.0, e=0):
    m = b.data.materials.new(name)
    m.use_nodes = True
    sh = m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value = (*color, 1)
    sh.inputs["Metallic"].default_value = metal
    sh.inputs["Roughness"].default_value = rough
    if e:
        sh.inputs["Emission Color"].default_value = (*color, 1)
        sh.inputs["Emission Strength"].default_value = e
    return m


def rough(m, scale, amount=0.14, dist=0.0002):
    tex = node(m, "TexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 3.0
    uv = node(m, "TexCoord")
    connect(m, uv, "Object", tex, "Vector")
    bump = node(m, "Bump")
    bump.inputs["Strength"].default_value = amount
    bump.inputs["Distance"].default_value = dist
    connect(m, tex, "Fac", bump, "Height")
    connect(m, bump, "Normal", m.node_tree.nodes["Principled BSDF"], "Normal")


def empty(n):
    o = b.data.objects.new(n, None)
    S.collection.objects.link(o)
    return o


def apply(o, m=None, parent=None):
    if m:
        o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def cube(pos, dim, m=None, parent=None, bevel=0):
    b.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = b.context.object
    o.dimensions = dim
    if bevel:
        b.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mod = o.modifiers.new("radius", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    return apply(o, m, parent)


def cyl(pos, r, h, m=None, parent=None, n=64, bevel=0.00025):
    b.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=pos)
    o = b.context.object
    if bevel:
        mod = o.modifiers.new("rolled edge", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    for v in o.data.polygons:
        v.use_smooth = len(v.vertices) < 5
    return apply(o, m, parent)


def ball(pos, dim, m=None, parent=None):
    b.ops.mesh.primitive_uv_sphere_add(
        segments=32, ring_count=16, radius=1, location=pos
    )
    o = b.context.object
    o.scale = dim
    for v in o.data.polygons:
        v.use_smooth = True
    return apply(o, m, parent)


def aim(o, t):
    o.rotation_euler = (V(t) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(pos, target, energy, color, w, h=None, kind="AREA"):
    lamp = b.data.lights.new("practical", kind)
    lamp.energy = energy
    lamp.color = color
    if kind == "AREA":
        lamp.shape = "RECTANGLE"
        lamp.size = w
        lamp.size_y = h or w
    else:
        lamp.shadow_soft_size = w
    o = b.data.objects.new("light", lamp)
    S.collection.objects.link(o)
    o.location = pos
    aim(o, target)
    return o


def ease(t, a=0, c=1):
    t = max(0, min(1, (t - a) / (c - a)))
    return t * t * t * (10 + t * (6 * t - 15))


world = S.world
t = node(world, "TexEnvironment")
t.image = b.data.images.load(str(base.parent / "a3film/room.hdr"))
bg = node(world, "Background")
connect(world, t, 0, bg, 0)
bg.inputs[1].default_value = 0.10
connect(world, bg, 0, node(world, "OutputWorld"), 0)
b.ops.object.camera_add()
cam = b.context.object
S.camera = cam
cam.data.clip_start = 0.025
cam.data.lens = 43
cam.data.sensor_width = 36
cam.data.dof.use_dof = False


def camera(pos, target, lens, dof=0, ap=4):
    cam.location = pos
    aim(cam, target)
    cam.data.lens = lens
    cam.data.dof.use_dof = dof > 0
    if dof:
        cam.data.dof.focus_distance = dof
        cam.data.dof.aperture_fstop = ap


b.ops.import_scene.gltf(filepath=str(base.parent / "a3film/open-a3.glb"))
obj = b.data.objects
robot = obj["A3"]


def setq(o, q):
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q


robotQ = robot.matrix_local.to_quaternion()
axis = Quaternion((1, 0, 0), pi / 2)


def joint(name, value):
    x = obj[name + "_joint"]
    ax = "X" if "roll" in name else "Z" if "yaw" in name else "Y"
    setq(x, Quaternion(axis @ V([float(a == ax) for a in "XYZ"]), value))


def arm(side, sp, ep, sr=pi / 2, fy=0, wp=0, g=0.31, by=0):
    sign = 1 if side == "left" else -1
    for k, a in zip(
        [
            "shoulder_pitch",
            "shoulder_roll",
            "bicep_yaw",
            "elbow_pitch",
            "forearm_yaw",
            "wrist_pitch",
            "gripper",
            "gripper_idler",
        ],
        [sp, sr * sign, by * sign, ep, fy * sign, wp, g, -g],
    ):
        joint(side + "_" + k, a)


for m in list(b.data.materials):
    if m.name in ["pearl", "porcelain", "ink", "ash", "alloy"]:
        rough(m, 2700, 0.11, 0.00009)
    if m.name == "glass":
        sh = m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Coat Weight"].default_value = 0.72
        sh.inputs["Coat Roughness"].default_value = 0.10
headQ = obj["head_joint"].matrix_local.to_quaternion()
eyes = {name: obj[name].scale.copy() for name in ["Eye.L", "Eye.R"]}
lens = make("DLP light", (0.38, 0.74, 1.0), 0.1, e=0.0)
lensBs = lens.node_tree.nodes["Principled BSDF"]
lensBs.inputs["Emission Color"].default_value = (0.51, 0.83, 1.0, 1.0)
lensBs.inputs["Base Color"].default_value = (0.018, 0.038, 0.065, 1)
bulb = ball(
    (0.1016, -0.028, 0), (0.0008, 0.0088, 0.0088), lens, obj["torso_shell_link"]
)


# Rig and lighting utilities above adapted from tools/a3film/film.py. All
# distances below are in metres, including the tracked performer's marks.
def prop(n, loc, scale=1, angle=0):
    b.ops.import_scene.gltf(filepath=str(base.parent / "a3film" / "obj" / f"{n}.gltf"))
    group = empty(n)
    for part in b.context.selected_objects:
        if part.parent is None:
            part.parent = group
    group.scale = (scale,) * 3
    group.rotation_euler.z = angle
    group.location = loc
    return group


def plate(n, m, w, h, file):
    verts = [(-w / 2, 0, h), (w / 2, 0, h), (w / 2, 0, 0), (-w / 2, 0, 0)]
    mesh = b.data.meshes.new(n)
    mesh.from_pydata(verts, [], [(0, 3, 2, 1)])
    mesh.update()
    uv = mesh.uv_layers.new()
    for i, at in enumerate([(0, 1), (0, 0), (1, 0), (1, 1)]):
        uv.data[i].uv = at
    panel = b.data.objects.new(n, mesh)
    S.collection.objects.link(panel)
    apply(panel, m)
    tex = node(m, "TexImage")
    tex.image = b.data.images.load(str(base / file))
    tex.image.source = "SEQUENCE"
    tex.image_user.frame_duration = 225
    tex.image_user.frame_start = 1
    tex.image_user.use_auto_refresh = True
    return panel, tex, m.node_tree.nodes["Principled BSDF"]


plaster = make("Limewashed gypsum", (0.238, 0.220, 0.219), 0.82)
rough(plaster, 200, 0.33, 0.003)
cube((4.5, 2.085, 1.75), (24, 0.165, 3.5), plaster)
oak = make("Walnut", (0.115, 0.058, 0.033), 0.34)
rough(oak, 120, 0.09, 0.001)
bronze = make("Burnished bronze", (0.123, 0.064, 0.021), 0.36, 0.8)
glow = make("Cove", (0.96, 0.49, 0.19), 0.2, e=3.8)
random.seed(302)
cube((4.5, 0, -0.048), (24, 9, 0.069), oak)
boards = [
    make(
        "Floor%02d" % k,
        (0.102 + k * 0.012, 0.060 + k * 0.0085, 0.037 + k * 0.004),
        0.37,
    )
    for k in range(5)
]
for m in boards:
    rough(m, 240, 0.2, 0.001)
for k in range(16):
    start = -4.2 + random.uniform(-1.78, 0.0)
    for n in range(8):
        cube(
            (start + 2.47 * n, 1.99 - 0.236 * k, -0.009),
            (2.468, 0.234, 0.018),
            random.choice(boards),
            bevel=0.0009,
        )
cube((4.5, 1.967, 0.053), (22, 0.05, 0.106), oak, bevel=0.003)
cube((4.5, 1.97, 0.113), (22, 0.029, 0.012), bronze)
cube((4.5, 1.975, 2.66), (22, 0.04, 0.047), oak)
cube((4.5, 1.96, 2.68), (22, 0.04, 0.015), glow)
for k in range(6):
    x = -2.4 + k * 2.67
    # Inset timber panels and floor-wash lighting run below the image area.
    cube((x, 1.951, 0.343), (2.657, 0.094, 0.442), oak, bevel=0.006)
    cube((x, 1.926, 0.567), (2.658, 0.159, 0.04), oak, bevel=0.004)
    cube((x, 1.89, 0.136), (2.65, 0.013, 0.008), bronze)
    for n in range(7):
        cube((x - 1.16 + n * 0.39, 1.898, 0.339), (0.012, 0.012, 0.415), bronze)
    light((x, 1.78, 0.143), (x, 1.40, 0), 1.9, (1.0, 0.48, 0.16), 2.27, 0.045)
    light((x, 1.79, 2.80), (x, 1.86, 2.12), 4.2, (1.0, 0.48, 0.19), 2.51, 0.1)
cube((-4.0, -1.0, 1.6), (0.2, 6.2, 3.21), oak)
cube(
    (-3.86, -0.35, 1.7),
    (0.11, 3.27, 2.96),
    make("Morning", (0.48, 0.66, 0.88), 0.71, e=0.59),
)
for y in [-1.98, -1.16, -0.34, 0.48, 1.30]:
    cube((-3.79, y, 1.7), (0.101, 0.055, 3.1), oak)
cube((-3.79, -0.34, 2.37), (0.101, 3.28, 0.055), oak)
for side, x in [(1, -2.87), (-1, 14.94)]:
    prop("potted_plant_01", (x + side * 1.58, 1.52, 0), 1.42, 0.61 * side)
    prop("modern_wooden_cabinet", (x, 1.55, 0), 0.78)
    prop("book_encyclopedia_set_01", (x - side * 0.8, 1.52, 0.531), 0.86)
    prop("ceramic_vase_03", (x + side * 0.37, 1.46, 0.531), 0.94)
    cyl((x, 1.41, 0.543), 0.092, 0.023, bronze)
    cyl((x, 1.41, 0.642), 0.013, 0.213, bronze)
    ball((x, 1.41, 0.828), (0.131, 0.131, 0.132), glow)
    light((x, 1.406, 0.986), (x, 2.0, 1.0), 6.1, (1.0, 0.43, 0.13), 0.13, kind="POINT")
for x in [1.6, 5.8, 10.0]:
    light((x, -2.55, 2.49), (x - 1.4, 0.19, 0.95), 64, (0.67, 0.81, 1.0), 1.87, 2.3)
# Direct legibility is combined with light emitted from the wall into the room.
projection = plaster.copy()
screen, signal, shader = plate(
    "Projected call", projection, 2.36, 1.77, "transparent/0001.png"
)
connect(projection, signal, 0, shader, "Emission Color")
shader.inputs["Emission Strength"].default_value = 2.75
# The background has zero emission and shares the wall material.
screen.visible_shadow = False
spill = light((0, 1.98, 1.6), (0, 0, 0.99), 12, (0.51, 0.69, 1.0), 2.02, 1.49)
# A moving camera plate with tracked feet casts actual contact shadows and
# reflections into Cycles. The hand gesture is part of the original performance.
person = make("Foreground performance", (0.24, 0.24, 0.24), 0.82)
walker, source, surface = plate("Walker", person, 1.51, 2.02, "person/0001.png")
connect(person, source, 0, surface, "Base Color")
connect(person, source, 0, surface, "Emission Color")
connect(person, source, 1, surface, "Alpha")
surface.inputs["Emission Strength"].default_value = 0.89
surface.inputs["Specular IOR Level"].default_value = 0.06
keylight = light(
    (0.4, -1.12, 1.81), (-0.1, 0.3, 0.85), 14, (1.0, 0.71, 0.51), 1.22, 1.9
)
rim = light((-1.4, 0.865, 1.69), (-0.1, 0.3, 0.85), 18, (0.48, 0.67, 1.0), 0.42, 1.18)


def topixel(pos):
    v = w2c(S, cam, V(pos))
    return [round(v.x, 6), round(1.0 - v.y, 6)]


def frame(f):
    S.frame_set(f)
    t = (f - 1) / 24
    d = 1.105 * t
    walker.location = (d - 1.025, 0, -0.068)
    walker.visible_camera = not 98 <= f <= 143
    rx = d - 0.015 + 0.059 * sin(t * 1.73)
    robot.location = (rx, 0.299, 0)
    setq(robot, robotQ)
    lift = 0.478 + 0.02 * sin(t * 1.028) + 0.012 * sin(t * 2.6)
    obj["lift_extension_joint"].location.y = -lift
    obj["lift_middle_joint"].location.y = -lift * 0.5
    yaw = 0.868 + 0.043 * sin(2.07 * t)
    # A3 travels parallel to the wall. A swivel below the shoulders keeps
    # the offset projector aimed at the same point relative to the walker.
    setq(
        obj["lift_extension_joint"],
        axis @ Euler((0, 0, yaw), "XYZ").to_quaternion() @ axis.inverted(),
    )
    arm("left", 0.04 + 0.05 * sin(t * 2.36), 0.78, 1.4, 0.63, 0.39, 0.23)
    arm(
        "right",
        0.04 + 0.05 * sin(t * 1.82),
        0.81 + 0.12 * sin(t * 2.12),
        1.36,
        0.59,
        0.35,
        0.19,
    )
    for side in ["left", "right"]:
        joint(side + "_wheel", rx / 0.0762)
        joint(side + "_caster_wheel", rx / 0.033)
    look = (
        -1.69
        - 0.39 * sin(1.66 * t)
        + 0.68 * ease(f, 95, 131) * (1 - ease(f, 131, 154))
        - 0.42 * ease(f, 140, 176)
    )
    setq(
        obj["head_joint"],
        headQ
        @ axis
        @ Euler(
            (0.04 * sin(2.05 * t), -0.15 + 0.08 * sin(3.3 * t), look), "XYZ"
        ).to_quaternion()
        @ axis.inverted(),
    )
    for n, v in eyes.items():
        k = min(1, min(abs(f - a) for a in [25, 82, 124, 179, 212]) / 2.55)
        obj[n].scale = (v.x, v.y * max(k, 0.12), v.z)
    lensBs.inputs["Emission Strength"].default_value = 46.0
    b.context.view_layer.update()
    screen.location = (
        rx + 1.39 + 0.035 * sin(1.47 * t),
        2.0,
        0.722 + 0.014 * sin(1.21 * t),
    )
    spill.location.x = screen.location.x
    keylight.location.x = d + 0.86
    rim.location.x = d - 1.1
    if f <= 97:
        k = ease(f, -24, 123)
        camera(
            (d + 0.36 - 0.55 * k, -3.65 + 0.295 * k, 0.966 + 0.183 * k),
            (d - 0.042 + 0.14 * k, 0.53, 1.024 - 0.037 * k),
            30.4 + 0.35 * k,
        )
    elif f <= 143:
        k = ease(f, 90, 153)
        camera(
            (d + 1.25 + 0.35 * k, -0.455 + 0.28 * k, 1.03 + 0.22 * k),
            (d + 0.082, 0.26, 1.055),
            46.5,
            1.55,
            7.0,
        )
    else:
        k = ease(f, 127, 252)
        camera(
            (d - 0.39 + 0.9 * k, -3.35 - 0.415 * k, 1.15 - 0.286 * k),
            (d + 0.09 - 0.14 * k, 0.73, 1.008 - 0.012 * k),
            30.4 - 0.36 * k,
        )
    b.context.view_layer.update()
    info = {
        "tip": topixel(bulb.matrix_world.translation),
        "corners": [topixel(screen.matrix_world @ v.co) for v in screen.data.vertices],
    }
    info["walker"] = [topixel(walker.matrix_world @ v.co) for v in walker.data.vertices]
    info["base"] = topixel((rx - 0.13, 0.289, 0))
    (out / f"{f:04}.json").write_text(json.dumps(info))
    r.filepath = str(out / f"{f:04}.png")
    ts = time.time()
    b.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - ts, 3), info, flush=True)


for chunk in opts.get("FRAMES", "21").split(","):
    if "-" in chunk:
        a, c = map(int, chunk.split("-"))
        for f in range(a, c + 1):
            frame(f)
    else:
        frame(int(chunk))
