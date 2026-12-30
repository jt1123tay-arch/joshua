"""Studio environment, camera and render settings shared by all shots."""
import math
import bpy
from mathutils import Vector
import product
from product import S, mat

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def render_setup(sc, res=(1280, 720), samples=24, fps=24):
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = False
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    try: c.denoising_prefilter = "FAST"; c.denoising_quality = "FAST"
    except Exception: pass
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 6
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.blur_glossy = 0.6
    c.use_light_tree = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.compression = 15
    sc.view_settings.view_transform = "AgX"
    try: sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception: pass

def world(sc, col=(0.80, 0.86, 0.94), strength=0.55):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
    return bg

def area(sc, loc, target, size, power, col=(1, 1, 1), size_y=None, name="area", cam_vis=False):
    l = bpy.data.lights.new(name, "AREA"); l.energy = power; l.color = col; l.size = size
    if size_y: l.shape = "RECTANGLE"; l.size_y = size_y
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = cam_vis
    return o

def cyclorama(sc, col=(0.60, 0.66, 0.74), z=0.0, depth=9.0, rough=0.55, y0=-14):
    """Seamless floor-to-wall sweep."""
    pts = [(y0, z), (depth - 3, z)]
    for i in range(1, 13):
        a = math.radians(90 * i / 12); pts.append((depth - 3 + 3 * math.sin(a), z + 3 - 3 * math.cos(a)))
    pts.append((depth, z + 14))
    vs, fs = [], []
    for i, (y, zz) in enumerate(pts):
        vs += [(-22, y, zz), (22, y, zz)]
        if i: fs.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    me = bpy.data.meshes.new("cyc"); me.from_pydata(vs, [], fs)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat("cyc", col, rough=rough, spec=0.35))
    o = bpy.data.objects.new("cyc", me); sc.collection.objects.link(o)
    return o

def camera(sc, lens=60, fstop=None):
    cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.01; cd.clip_end = 200
    co = bpy.data.objects.new("cam", cd); sc.collection.objects.link(co); sc.camera = co
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    return co

def aim(co, loc, target, roll=0.0, focus=None):
    co.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    co.rotation_euler = q.to_euler()
    if roll: co.rotation_euler.rotate_axis("Z", roll)
    if co.data.dof.use_dof: co.data.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length

def studio_lights(sc, k=1.0):
    """Big key softbox, long strips for the metal, soft fill."""
    area(sc, (-3.2, -4.2, 5.2), (0, .6, .3), 3.2, 260 * k, (1, .985, .96), 2.4, "key")
    area(sc, (4.6, -1.0, 3.4), (0, .7, .3), 0.8, 150 * k, (.90, .95, 1), 4.0, "strip_r")
    area(sc, (0.6, 5.2, 4.6), (0, .7, .4), 4.2, 230 * k, (.88, .94, 1), 1.2, "rim")
    area(sc, (0, -6.5, 1.4), (0, 0, .3), 5.0, 60 * k, (1, 1, 1), 1.6, "front_fill")
