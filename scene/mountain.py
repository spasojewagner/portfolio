"""Renders the mountain in "Experience and education" (transparent background) from the height map of mountain.c.
python mountain.py <mountain.f32> <out.png> <night|dawn> [width] [samples] [use every n-th point]"""
import sys, math, numpy as np, bpy
from mathutils import Vector
SRC, OUT, MOOD = sys.argv[1:4]; WIDTH, SAMPLES, STEP = (int(a) for a in (sys.argv[4:] + ['2400', '96', '1'][len(sys.argv) - 4:]))
SPAN, TOP, LOW, TILT = 3.45, 1.10, -.50, math.radians(9)                           # sizes in chart heights; the camera looks down a little
h = np.fromfile(SRC, np.float32).reshape(2048, 2048)[200:2040:STEP, ::STEP]; ny, nx = h.shape; cell = SPAN / 2047 * STEP
x, y = np.meshgrid(np.arange(nx) * cell, 1.05 - (200 + np.arange(ny) * STEP) * SPAN / 2047)

# --- colour: rock on the steep faces, snow where it can lie and in the gullies, dark forest at the foot
def blur(a, r):
    for ax in (0, 1):
        k = max(1, int(r)); p = [(0, 0), (0, 0)]; p[ax] = (k + 1, k); c = np.cumsum(np.pad(a, p, 'edge'), ax); n = a.shape[ax]
        a = (np.take(c, np.arange(2 * k + 1, n + 2 * k + 1), ax) - np.take(c, np.arange(n), ax)) / (2 * k + 1)
    return a
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
gy, gx = np.gradient(h, cell); steep = np.hypot(gx, gy); hollow = np.clip((blur(blur(h, 10 / STEP), 10 / STEP) - h) * 26, -1, 1)
rng = np.random.default_rng(4); grain = blur(rng.standard_normal(h.shape), 1) * 1.6; patch = blur(blur(rng.standard_normal(h.shape), 26 / STEP), 26 / STEP); patch /= patch.std()
snow = ss(.34, .62, h + .10 * hollow + .035 * patch) * ss(1.72, 1.02, steep - .75 * hollow + .10 * grain)
wood = ss(.34, .20, h + .03 * patch) * ss(1.25, .85, steep)
canopy = blur(blur(rng.standard_normal(h.shape), 2 / STEP), 2 / STEP); canopy /= canopy.std(); h = h + wood * .0020 * np.clip(canopy + .6, 0, 3)
mix = lambda a, b, t: a + (b - a) * t[..., None]
c = np.array([.155, .150, .145]) * (1 + .16 * grain + .10 * patch)[..., None]
c = mix(c, np.array([.014, .034, .030]) * (1 + .3 * grain)[..., None], wood); c = mix(c, np.array([.80, .83, .86]), snow); c = np.clip(c, .012, .9)

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
me = bpy.data.meshes.new('mountain'); i = np.arange(ny * nx, dtype=np.int32).reshape(ny, nx)
f = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
me.vertices.add(ny * nx); me.vertices.foreach_set('co', np.stack([x, y, h], -1).astype(np.float32).ravel())
me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([c, np.ones((ny, nx, 1))], -1).astype(np.float32).ravel())
m = bpy.data.materials.new('m'); m.use_nodes = True; n = m.node_tree.nodes; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .85; at = n.new('ShaderNodeVertexColor'); at.layer_name = 'c'; m.node_tree.links.new(at.outputs[0], b.inputs['Base Color'])
me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('mountain', me))

# --- light: at night only the sky, at dawn the sun comes in low from the right
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.075, .165, .205, 1); bg.inputs[1].default_value = 1.05
def sun(to, power, color, angle):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = color; l.angle = angle; o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = Vector(to).to_track_quat('-Z', 'Y').to_euler()
sun((.55, 1, -.75), .55, (.45, .72, .95), .3)
if MOOD == 'dawn': sun((-1, .62, -.30), 7, (1, .50, .33), .02)

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.type = 'ORTHO'; cam.ortho_scale = SPAN; cam.clip_end = 50
mid = (TOP + LOW) / 2; co.rotation_euler = (math.pi / 2 - TILT, 0, 0); co.location = Vector((SPAN / 2, 0, 0)) + Vector((0, -math.cos(TILT), math.sin(TILT))) * 12 + Vector((0, math.sin(TILT), math.cos(TILT))) * mid
rd = sc.render; rd.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; rd.film_transparent = True; rd.resolution_x, rd.resolution_y = WIDTH, round(WIDTH * (TOP - LOW) / SPAN)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; rd.image_settings.file_format = 'PNG'; rd.image_settings.color_mode = 'RGBA'; rd.filepath = OUT
bpy.ops.render.render(write_still=True)
