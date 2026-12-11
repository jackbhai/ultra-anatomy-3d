"""Ultra Cinematic 3D Anatomy - procedural Blender scene (Kaggle GPU ready).
Run: blender -b --python ultra_anatomy_scene.py -- --frames 180 --samples 128 --out /kaggle/working/frames
Stylized medical-cinematic torso cutaway: ribcage, spine, lungs, beating heart,
vessels, dark studio, volumetric haze, DOF, motion blur, AgX, OIDN denoise.
"""
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
FRAMES = int(arg("--frames", "180")); SAMPLES = int(arg("--samples", "128"))
OUT = arg("--out", "/kaggle/working/frames"); PREVIEW = "--preview" in argv
SCALE = int(arg("--scale", "100")); FAST = "--fast" in argv; FSTART = int(arg("--start", "1")); FEND = int(arg("--end", "0"))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- render: ultra preset ----------
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend; prefs.get_devices()
            for d in prefs.devices: d.use = (d.type != "CPU")
            if any(d.use for d in prefs.devices): break
        except Exception: pass
except Exception: pass
scene.cycles.samples = 8 if PREVIEW else SAMPLES
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.01
scene.cycles.max_bounces = 4 if FAST else 12
scene.cycles.transparent_max_bounces = 4 if FAST else 12
scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = True
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = 25 if PREVIEW else SCALE
scene.render.fps = 30
scene.frame_start, scene.frame_end = FSTART, (FEND or FRAMES)
scene.render.use_motion_blur = not FAST
scene.render.motion_blur_shutter = 0.35
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.15
scene.render.filepath = os.path.join(OUT, "frame_")
scene.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.006, 0.012, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

# ---------- materials ----------
def mat(name, color, rough=0.35, sss=0.0, metallic=0.0, emission=None, e_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = sss
    if sss and "Subsurface Radius" in b.inputs:
        b.inputs["Subsurface Radius"].default_value = (0.6, 0.15, 0.08)
    if emission and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = e_strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED" if hasattr(m, "surface_render_method") else m.blend_method
    return m

BONE   = mat("Bone",   (0.82, 0.76, 0.64), 0.42, sss=0.25)
MUSCLE = mat("Muscle", (0.38, 0.045, 0.05), 0.32, sss=0.7)
HEART  = mat("Heart",  (0.45, 0.03, 0.045), 0.18, sss=0.9)
LUNG   = mat("Lung",   (0.42, 0.13, 0.16), 0.28, sss=0.8)
ARTERY = mat("Artery", (0.55, 0.02, 0.03), 0.22, sss=0.5, emission=(0.5, 0.02, 0.02), e_strength=0.12)
VEIN   = mat("Vein",   (0.05, 0.10, 0.38), 0.22, sss=0.5, emission=(0.03, 0.08, 0.45), e_strength=0.35)
GLASS  = mat("XrayGlass", (0.35, 0.75, 0.9), 0.05, alpha=0.10)
FLOOR  = mat("Floor",  (0.015, 0.018, 0.025), 0.18, metallic=0.35)

def smooth(obj):
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def ellipsoid(name, loc, scale, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale
    o.data.materials.append(material); return smooth(o)

def tube(name, points, radius, material, taper=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = 6; cu.resolution_u = 24
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for bp, co in zip(sp.bezier_points, points):
        bp.co = co; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    cu.materials.append(material); return o

# ---------- anatomy (stylized, cinematic) ----------
# Spine: stacked vertebrae
for i in range(11):
    z = 0.55 + i * 0.185
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.16 - i * 0.004, depth=0.11,
                                        location=(0, 0.42, z))
    v = bpy.context.object; v.name = f"Vertebra{i}"; v.data.materials.append(BONE); smooth(v)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.60, z))
    s = bpy.context.object; s.scale = (0.05, 0.14, 0.035); s.data.materials.append(BONE)
    bev = s.modifiers.new("bev", "BEVEL"); bev.width = 0.02; bev.segments = 3

# Ribcage: paired curved ribs sweeping from spine around to sternum
for i in range(9):
    z = 2.42 - i * 0.20
    w = 0.78 + 0.30 * math.sin(math.pi * (i + 1) / 10)   # widest mid-cage
    for side in (-1, 1):
        pts = [(side * 0.14, 0.40, z + 0.06), (side * w, 0.34, z),
               (side * (w + 0.06), -0.05, z - 0.10), (side * w * 0.62, -0.52, z - 0.20),
               (side * 0.13, -0.60, z - 0.26)]
        tube(f"Rib{i}_{side}", pts, 0.05, BONE)
# Sternum
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.60, 1.72))
st = bpy.context.object; st.scale = (0.055, 0.035, 0.62); st.data.materials.append(BONE)
bev = st.modifiers.new("bev", "BEVEL"); bev.width = 0.04; bev.segments = 4

# Lungs (breathing scale animation)
lungs = []
for side in (-1, 1):
    lung = ellipsoid(f"Lung{side}", (side * 0.52, 0.02, 1.72), (0.42, 0.40, 0.78), LUNG,
                     rot=(0, side * 0.10, side * -0.06))
    lungs.append(lung)
    # bronchi tree hint
    tube(f"Bronchus{side}", [(side * 0.05, 0.05, 2.55), (side * 0.30, 0.02, 2.25),
                             (side * 0.50, 0.0, 1.95)], 0.045, VEIN)

# Heart: lathe-like profile via scaled sphere + apex cone, beating
heart = ellipsoid("Heart", (-0.10, -0.42, 1.62), (0.34, 0.32, 0.42), HEART, rot=(0.25, 0, 0.28))
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.26, radius2=0.02, depth=0.55,
                                location=(-0.24, -0.34, 1.28), rotation=(0.35, 0, 0.45))
apex = bpy.context.object; apex.name = "HeartApex"; apex.data.materials.append(HEART); smooth(apex)
apex.parent = heart
# Aorta arch + vena cava
tube("Aorta", [(-0.05, -0.25, 1.95), (-0.02, -0.18, 2.30), (0.16, 0.05, 2.42),
               (0.10, 0.30, 2.05), (0.06, 0.34, 1.45)], 0.085, ARTERY)
tube("VenaCava", [(0.18, -0.20, 1.90), (0.20, -0.12, 2.45)], 0.07, VEIN)
tube("Pulmonary", [(-0.18, -0.30, 1.95), (-0.38, -0.05, 2.20), (-0.52, 0.02, 2.05)], 0.055, VEIN)
# Coronary vessels wrapping the heart
for k, ph in enumerate((0.0, 2.1, 4.2)):
    pts = []
    for t in range(9):
        a = ph + t * 0.55; zz = 1.92 - t * 0.075
        pts.append((-0.10 + 0.33 * math.cos(a), -0.28 + 0.31 * math.sin(a), zz))
    tube(f"Coronary{k}", pts, 0.018, ARTERY if k % 2 == 0 else VEIN)
# Trachea
tube("Trachea", [(0, 0.05, 2.95), (0, 0.04, 2.55)], 0.075, BONE)

# X-ray glass shell hint around torso
shell = ellipsoid("XrayShell", (0, -0.02, 1.72), (1.02, 0.72, 1.12), GLASS)

# Floor + backdrop glow disc
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0.32))
fl = bpy.context.object; fl.data.materials.append(FLOOR)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.55, fill_type="NGON", location=(0, 0, 0.335))
disc = bpy.context.object
disc.data.materials.append(mat("GlowDisc", (0.0, 0.05, 0.08), 0.4,
                               emission=(0.0, 0.45, 0.65), e_strength=1.6))

# Volumetric haze cube
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.8))
haze = bpy.context.object; haze.scale = (4.5, 4.5, 2.6)
hm = bpy.data.materials.new("Haze"); hm.use_nodes = True
nt = hm.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = 0.0 if FAST else 0.012
vol.inputs["Color"].default_value = (0.55, 0.75, 0.95, 1)
vol.inputs["Anisotropy"].default_value = 0.6
nt.links.new(vol.outputs[0], out.inputs["Volume"])
haze.data.materials.append(hm)

# ---------- cinematic lighting: key / rim / fill / practical ----------
def area_light(name, loc, energy, color, size, target=(0, 0, 1.7)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy
    ld.color = color; ld.shape = "DISK"; ld.size = size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
area_light("Key",  (-3.2, -3.4, 4.2), 900, (1.0, 0.92, 0.82), 2.2)
area_light("Rim",  (3.4, 2.6, 3.6),  1400, (0.35, 0.65, 1.0), 1.6)
area_light("Fill", (3.0, -2.8, 1.4),  260, (0.75, 0.85, 1.0), 2.6)
area_light("Top",  (0.0, -0.6, 5.4),  500, (1.0, 1.0, 1.0), 1.4)

# ---------- camera: slow orbit + push-in, DOF on heart ----------
target = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(target)
target.location = (0, -0.1, 1.72)
cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 55
cam_data.dof.use_dof = True; cam_data.dof.focus_object = heart
cam_data.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("Cam", cam_data); scene.collection.objects.link(cam)
scene.camera = cam
con = cam.constraints.new("TRACK_TO"); con.target = target
con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
for f in range(1, FRAMES + 1, 10):
    t = (f - 1) / max(FRAMES - 1, 1)
    ang = math.radians(-32 + 64 * t)                 # -32deg -> +32deg orbit
    dist = 7.4 - 1.9 * (t * t * (3 - 2 * t))         # smooth push-in
    cam.location = (dist * math.sin(ang), -dist * math.cos(ang), 2.05 - 0.35 * t)
    cam.keyframe_insert("location", frame=f)

# ---------- life animation: heartbeat + breathing ----------
for f in range(1, FRAMES + 1):
    beat = 1.0 + 0.055 * max(0.0, math.sin((f / 30.0) * math.pi * 2 * 1.15)) ** 3
    heart.scale = (0.34 * beat, 0.32 * beat, 0.42 * beat)
    heart.keyframe_insert("scale", frame=f)
    breath = 1.0 + 0.028 * math.sin((f / 30.0) * math.pi * 2 * 0.22)
    for lung in lungs:
        lung.scale = (0.42 * breath, 0.40 * breath, 0.78)
        lung.keyframe_insert("scale", frame=f)

# compositor: gentle glare (Blender 4.x/5.x node names guarded)
try:
    scene.use_nodes = True
    nt = scene.node_tree; nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    gl = nt.nodes.new("CompositorNodeGlare")
    gl.glare_type = "FOG_GLOW"; gl.quality = "HIGH"; gl.threshold = 0.85; gl.size = 7
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
except Exception as e:
    print("compositor skipped:", e)

if PREVIEW:
    for f in (FRAMES // 2,):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, f"preview_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.render.filepath = os.path.join(OUT, "frame_")
    bpy.ops.render.render(animation=True)
print("DONE", OUT)
