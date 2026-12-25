"""Renders the hiker and the rock he stands on (transparent background), or one step of him walking uphill.
python figure.py <makehuman checkout> <out.png> [dawn|sunrise|walk] [scale] [samples] [how far into the step, 0 to 1, or -1 for standing]
Body: MakeHuman base mesh (CC0). Clothes, backpack, rock and grass are built here."""
import os, sys, json, math, time, numpy as np, bpy, bmesh
from mathutils import Matrix, Vector, noise as mn
MH, OUT = sys.argv[1], sys.argv[2]
MOOD = sys.argv[3] if len(sys.argv) > 3 else 'dawn'
SCALE = float(sys.argv[4]) if len(sys.argv) > 4 else 1
SAMPLES = int(sys.argv[5]) if len(sys.argv) > 5 else 128
WALK = MOOD == 'walk'; PHASE = float(sys.argv[6]) if len(sys.argv) > 6 else 0; STAND = WALK and PHASE < 0
T0 = time.time(); tick = lambda n: print(f'{n}: {time.time() - T0:.1f}s', flush=True)
rng = np.random.default_rng(3); D = MH + '/makehuman/data/'

# --- body: base mesh + targets, then plain linear blend skinning into the pose
V, F, G = [], {}, None
for l in open(D + '3dobjs/base.obj'):
    if l.startswith('v '): V.append([float(a) for a in l.split()[1:4]])
    elif l.startswith('g '): G = l.split()[1]
    elif l.startswith('f '): F.setdefault(G, []).append([int(a.split('/')[0]) - 1 for a in l.split()[1:]])
V = np.array(V)
def target(name, w):
    for l in open(D + 'targets/macrodetails/' + name + '.target'):
        if l[0] not in '#\n\r"' and len(l.split()) == 4: i, *d = l.split(); V[int(i)] += w * np.array([float(a) for a in d])
target('caucasian-male-young', 1)
target('universal-male-young-maxmuscle-averageweight', .70); target('universal-male-young-maxmuscle-maxweight', .30)
target('proportions/male-young-maxmuscle-averageweight-idealproportions', .5)
rig = json.load(open(D + 'rigs/default.mhskel')); weights = json.load(open(D + 'rigs/default_weights.mhw'))['weights']
joint = lambda n: V[rig['joints'][n]].mean(0)
R = lambda axis, deg: np.array(Matrix.Rotation(math.radians(deg), 3, axis if isinstance(axis, str) else Vector(axis)))
pose = {}
for s, S in ((1, 'L'), (-1, 'R')):                                               # hands on the shoulder straps
    d = joint(f'lowerarm01.{S}____head') - joint(f'upperarm01.{S}____head'); d /= np.linalg.norm(d); hang = math.degrees(math.atan2(abs(d[0]), -d[1]))
    pose[f'clavicle.{S}'] = R('Z', -s * 4)
    pose[f'upperarm01.{S}'] = R('X', 20) @ R('Z', -s * (hang - 19))
    pose[f'lowerarm01.{S}'] = R(d, s * 38) @ R(np.cross(d, (0, 0, 1)), 106 if s > 0 else 101)
pose['upperleg01.L'] = R('Z', -1.5); pose['upperleg01.R'] = R('X', -8) @ R('Z', 2); pose['lowerleg01.R'] = R('X', 10)
pose['spine03'] = R('Y', 3); pose['neck01'] = R('Y', -8) @ R('X', 2); pose['head'] = R('Y', -11) @ R('Z', 2)
# walking: each ankle follows a path (metres ahead of the hip, metres above the ground, toes down in degrees) and the knee bends to reach it
STEP = [(0, .33, .012, -16), (.1, .213, 0, 0), (.25, .038, 0, 0), (.42, -.16, .006, 6), (.52, -.277, .035, 22), (.6, -.37, .085, 44), (.72, -.20, .21, 52), (.85, .16, .20, 8), (.95, .33, .07, -14)]
def along(keys, t):                                                              # periodic Catmull-Rom through the keys
    n = len(keys); t %= 1; i = max(k for k in range(n) if keys[k][0] <= t); q = [np.array(keys[(i + k) % n], float) + np.r_[(i + k) // n, 0, 0, 0] for k in (-1, 0, 1, 2)]
    h = q[2][0] - q[1][0]; u = (t - q[1][0]) / h; m1, m2 = (q[2] - q[0]) / (q[2][0] - q[0][0]) * h, (q[3] - q[1]) / (q[3][0] - q[1][0]) * h
    return ((2 * u**3 - 3 * u**2 + 1) * q[1] + (u**3 - 2 * u**2 + u) * m1 + (3 * u**2 - 2 * u**3) * q[2] + (u**3 - u**2) * m2)[1:]
toes, floor = {}, V[[i for f in F['body'] for i in f], 1].min()
if WALK:
    drop = .06 if STAND else .75 + .2 * math.cos(4 * math.pi * PHASE)
    for s, S in ((1, 'L'), (-1, 'R')):
        hipj, knee, ankle = (joint(f'{b}.{S}____head')[[2, 1]] for b in ('upperleg01', 'lowerleg01', 'foot')); a, b = np.linalg.norm(knee - hipj), np.linalg.norm(ankle - knee)
        z, up, pitch = (.03 * s, 0, 0) if STAND else along(STEP, PHASE + (.5 if S == 'L' else 0)); to = np.array([z * 10, ankle[1] + up * 10 + drop - hipj[1]]); r = min(np.linalg.norm(to), (a + b) * .998)
        ang = lambda v: math.degrees(math.atan2(v[0], -v[1])); bend = lambda p, q, o: math.degrees(math.acos((p * p + q * q - o * o) / (2 * p * q)))
        thigh = ang(to) + bend(a, r, b); shin = thigh - 180 + bend(a, b, r); th, sn = ang(knee - hipj) - thigh, ang(ankle - knee) - shin
        pose[f'upperleg01.{S}'] = R('X', th) @ R('Z', -s * 6); pose[f'lowerleg01.{S}'] = R('X', sn - th); pose[f'foot.{S}'] = R('X', pitch - sn); toes[S] = pitch
        for k in range(1, 6): pose[f'toe{k}-1.{S}'] = R('X', -max(0, pitch) * .7)
    # right hand on the pole, ahead of the body; it swings back while the tip is planted
    to = lambda a, b: np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
    S0, E0, W0 = (joint(n + '.R____head') for n in ('upperarm01', 'lowerarm01', 'wrist')); swing = -.6 if STAND else math.cos(2 * math.pi * (PHASE - .5)); hand = S0 + np.array([-1.3, -1.75 + .25 * swing, 4.1 + 1.0 * swing])
    a, b = np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0); d = hand - S0; r = min(np.linalg.norm(d), (a + b) * .99); d /= np.linalg.norm(d); k = (a * a + r * r - b * b) / (2 * r)
    out = np.array([-.35, -1, -.25]); out -= d * (out @ d); out /= np.linalg.norm(out); elbow = S0 + d * k + out * math.sqrt(a * a - k * k); hand = S0 + d * r
    pose['clavicle.R'] = np.eye(3); up = to(E0 - S0, elbow - S0); fore = to(W0 - E0, hand - elbow); pose['upperarm01.R'] = up; pose['lowerarm01.R'] = up.T @ fore
    knuckles = joint('finger2-1.R____head') - joint('finger5-1.R____head')
    for f in range(2, 6):
        for k in range(1, 4): pose[f'finger{f}-{k}.R'] = R(knuckles, 62)
    pose['head'] = pose['neck01'] = pose['spine03'] = np.eye(3)
M = {}
def world(n):
    if n not in M:
        b = rig['bones'][n]; h = joint(b['head']); T = np.eye(4)
        if n in pose: T[:3, :3] = pose[n]; T[:3, 3] = h - pose[n] @ h
        M[n] = (world(b['parent']) if b['parent'] else np.eye(4)) @ T
    return M[n]
W = np.zeros(len(V)); P = np.zeros_like(V); H = np.c_[V, np.ones(len(V))]
for n in rig['bones']:
    for part in [weights.get(n, [])]:
        if part: i = np.array([p[0] for p in part]); w = np.array([p[1] for p in part]); P[i] += w[:, None] * (H[i] @ world(n).T)[:, :3]; W[i] += w
P = np.where(W[:, None] > 0, P / np.maximum(W, 1e-9)[:, None], V)
P = np.c_[-P[:, 0], P[:, 2], P[:, 1]] * .1                                       # metres, facing +Y, Z up
ground = (floor + drop) * .1 if WALK else P[[i for f in F['body'] for i in f], 2].min(); P[:, 2] -= ground
J = lambda n: (lambda q: Vector((-q[0] * .1, q[2] * .1, q[1] * .1)))(P0[rig['joints'][n]].mean(0))
P0 = np.c_[-P[:, 0], P[:, 2], P[:, 1]] * 10                                      # same axes as V, posed
if WALK: J = lambda n: (lambda q: Vector((-q[0] * .1, q[2] * .1, q[1] * .1 - ground)))(world(n.split('____')[0]) @ np.r_[joint(n), 1])

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, color, rough=.85, bump=0, scale=60, sheen=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if bump:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 6
        u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .01
        m.node_tree.links.new(t.outputs[0], u.inputs['Height']); m.node_tree.links.new(u.outputs[0], b.inputs['Normal'])
    return m
def obj(name, verts, faces, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces]); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m)
    if smooth: me.shade_smooth()
    return o
def sub(P, faces):
    ids = sorted({i for f in faces for i in f}); k = {i: n for n, i in enumerate(ids)}
    return P[ids], [[k[i] for i in f] for f in faces]
def mod(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m

SKIN, HAIR = (.36, .20, .14), (.018, .013, .010)
skin = mat('skin', SKIN, .6)
body = obj('body', *sub(P, [f for f in F['body'] if not WALK or V[f].mean(0)[1] > joint('foot.L____head')[1]]), skin); mod(body, 'SUBSURF', levels=1, render_levels=2)
headz, neckz = J('head____head').z, J('neck01____head').z
# short fade: hair colour grows in above the nape
a = body.data.color_attributes.new('hair', 'FLOAT_COLOR', 'POINT'); ear = headz + .045
for v in body.data.vertices:
    c = v.co; k = np.clip((c.z - (ear - .035)) / .085, 0, 1) * (1 if c.y < J('head____head').y + .075 or c.z > ear + .11 else 0)
    a.data[v.index].color = (k, k, k, 1)
    if k > .55: v.co += v.normal * .008 * (k - .5) * 2
nt = skin.node_tree; at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'hair'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
mx.inputs[6].default_value = (*SKIN, 1); mx.inputs[7].default_value = (*HAIR, 1); nt.links.new(at.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color'])

# --- clothes: the tights helper, cut in two, pushed out and draped with a short cloth simulation
hip = J('upperleg01.L____head').z; tz = lambda f: P[f].mean(0)
tights = F['helper-tights']
wrist = [J(f'wrist.{s}____head') for s in 'LR']
def garment(name, faces, push, m, keep_top, shrink, hem):
    v, f = sub(P, faces); o = obj(name, v, f, m)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True, smooth=.6); bm.normal_update()
    if bm.verts and sum((q.co - Vector((0, 0, q.co.z))).dot(q.normal) for q in bm.verts) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.normal_update()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, hem), plane_no=(0, 0, -1), clear_outer=True); bm.normal_update()
    for q in bm.verts: q.co += q.normal * push * (1 + .35 * mn.noise(q.co * 9))
    bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()
    g = o.vertex_groups.new(name='pin')
    for q in o.data.vertices: g.add([q.index], keep_top(q.co), 'REPLACE')
    c = mod(o, 'CLOTH'); s = c.settings; s.quality = 6; s.mass = .35; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 8; s.bending_stiffness = .35
    s.vertex_group_mass = 'pin'; s.pin_stiffness = 1; s.shrink_min = shrink; c.collision_settings.distance_min = .004; c.collision_settings.use_self_collision = False; c.point_cache.frame_end = 26
    return o
mod(body, 'COLLISION'); body.collision.thickness_outer = .006
jacket_m, trouser_m = mat('jacket', (.50, .47, .42), .9, .25, 260, .2), mat('trousers', (.075, .084, .095) if WALK else (.040, .046, .052), .9, .3, 320, .2)
top = [f for f in tights if tz(f)[2] > hip - .20 or abs(tz(f)[0]) > .30]
low = [f for f in tights if tz(f)[2] < hip + .06 and abs(tz(f)[0]) < .30]
if WALK: low = [f for f in low if V[f].mean(0)[1] > joint('foot.L____head')[1] + .25]
jacket = garment('jacket', top, .036 if WALK else .017, jacket_m, lambda c: 1. if c.z > neckz - .02 else .0, -.09, hip - .075)
trousers = garment('trousers', low, .028 if WALK else .016, trouser_m, lambda c: 1. if c.z > hip + .02 else 0., -.07, -1 if WALK else .075)
tick('meshes')
CACHE = OUT + '.drape.npz'                                                       # the drape takes a minute, so keep it between runs; delete the file after changing pose or clothes
if WALK:
    for o in (jacket, trousers): o.modifiers.clear(); mod(o, 'SMOOTH', factor=.5, iterations=12)
elif os.path.exists(CACHE):
    for o, k in ((jacket, 'j'), (trousers, 't')): o.modifiers.clear(); o.data.vertices.foreach_set('co', np.load(CACHE)[k].ravel())
else:
    for f in range(1, 27): sc.frame_set(f)
    got = {}
    for o, k in ((jacket, 'j'), (trousers, 't')):
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; c = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', c); got[k] = c.reshape(-1, 3)
    np.savez(CACHE, **got)
    for o, k in ((jacket, 'j'), (trousers, 't')): o.modifiers.clear(); o.data.vertices.foreach_set('co', got[k].ravel())
body.modifiers.remove(body.modifiers['COLLISION'])
tick('cloth')
for o in (jacket, trousers): mod(o, 'SOLIDIFY', thickness=.004, offset=1); mod(o, 'SUBSURF', levels=1, render_levels=1)

def blob(name, center, size, m, squash=2.6, rough=.0, seed=0, rot=(0, 0, 0)):
    """Rounded box: a superellipsoid with a little noise."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    for v in bm.verts:
        d = v.co.normalized(); k = (abs(d.x) ** squash + abs(d.y) ** squash + abs(d.z) ** squash) ** (-1 / squash); p = d * k
        p *= 1 + rough * mn.noise(p * 2.3 + Vector((seed, 0, 0))) + rough * .4 * mn.noise(p * 6 + Vector((0, seed, 0))); v.co = Vector((p.x * size[0], p.y * size[1], p.z * size[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth()
    o = bpy.data.objects.new(name, me); o.location = center; o.rotation_euler = rot; sc.collection.objects.link(o); return o
def tube(name, pts, r, m, flat=1):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1)
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    s.use_endpoint_u = True; s.order_u = 4; c.resolution_u = 16; o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); c.materials.append(m); return o

# --- backpack with a trail blaze patch, hood, boots
sh = J('upperarm01.L____head').z; back = min(P[i][1] for f in top for i in f if sh - .30 < P[i][2] < sh and abs(P[i][0]) < .12)
pack, lid, trim = mat('pack', (.030, .075, .080), .75, .35, 420), mat('lid', (.024, .060, .066), .75, .35, 420), mat('trim', (.020, .026, .028), .6)
red, white = mat('red', (.55, .022, .026), .6), mat('white', (.80, .80, .76), .6)
pz = sh - .235
blob('pack', (0, back - .115, pz), (.158, .098, .255), pack, 3.4, .035, 1); blob('pocket', (0, back - .205, pz - .085), (.118, .045, .125), lid, 3.2, .04, 5)
blob('lid', (0, back - .110, pz + .235), (.150, .108, .050), lid, 2.8, .05, 9)
for s in (-1, 1): blob('side', (s * .158, back - .115, pz - .13), (.030, .062, .095), lid, 2.6, .05, 12 + s)
tube('loop', [(-.03, back - .05, pz + .275), (-.022, back - .05, pz + .325), (.022, back - .05, pz + .325), (.03, back - .05, pz + .275)], .006, trim)
tube('zip', [(-.10, back - .243, pz - .005), (-.04, back - .252, pz + .012), (.04, back - .252, pz + .012), (.10, back - .243, pz - .005)], .0035, trim)
for s in (-1, 1): tube('strap', [(s * .075, back - .04, pz + .20), (s * .088, back + .03, sh + .045), (s * .100, back + .13, sh + .070), (s * .105, back + .23, sh - .01), (s * .11, back + .27, sh - .16)], .021, trim)
for r, y, m in ((.036, .2535, red), (.016, .2560, white)) if not WALK else ((.056, .2535, red), (.025, .2560, white)): # larger where he is small
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=.004, location=(0, back - y, pz - .085), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(m)
blob('hood', (0, J('neck01____head').y - .052, neckz + .012), (.112, .072, .060), jacket_m, 2.2, .10, 3, (.35, 0, 0))
boot = mat('boot', (.050, .034, .022), .7, .3, 200); sole = mat('sole', (.015, .015, .015), .8)
for S in 'LR':
    f = J(f'foot.{S}____head'); tilt = -math.radians(toes.get(S, 0)); ankle = joint(f'foot.{S}____head')[1] * .1 - floor * .1; lift = f.z - ankle if WALK else 0
    put = lambda y, z: (f.x, f.y + y * math.cos(tilt) - (z - ankle) * math.sin(tilt), lift + ankle + y * math.sin(tilt) + (z - ankle) * math.cos(tilt))
    blob('boot', put(.055, .058), (.052, .145, .062), boot, 2.4, .04, 2, (tilt, 0, 0)); blob('shaft', put(-.012, .115), (.050, .062, .075), boot, 2.4, .04, 4, (tilt, 0, 0)); blob('sole', put(.055, .014), (.056, .152, .020), sole, 4, 0, 0, (tilt, 0, 0))

if WALK:                                                                         # the trunk leans into the slope, the pole goes from the hand to the ground, the camera stands beside him
    zs = np.linspace(0, 2.4, 481); ss = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1)); th = (.23 * ss((zs - hip + .06) / .34) - .17 * ss((zs - neckz + .03) / .12)) * (.3 if STAND else 1); cy, cz = np.cumsum(np.sin(th)) * .005, np.cumsum(np.cos(th)) * .005
    def lean(c): c = np.asarray(c, float); t = np.interp(c[..., 2], zs, th); return np.stack([c[..., 0], np.interp(c[..., 2], zs, cy) + c[..., 1] * np.cos(t), np.interp(c[..., 2], zs, cz) - c[..., 1] * np.sin(t)], -1)
    grip = lean(J('finger3-1.R____head').lerp(J('finger3-2.R____head'), .4)); bpy.context.view_layer.update()
    for o in list(sc.collection.objects):
        if o.type == 'CURVE':
            for q in o.data.splines[0].points: q.co = (*lean(q.co[:3]), 1)
        else:
            c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c); m4 = np.array(o.matrix_world); o.data.vertices.foreach_set('co', lean(c.reshape(-1, 3) @ m4[:3, :3].T + m4[:3, 3]).astype(np.float32).ravel()); o.matrix_world = Matrix(); o.data.update()
    q = (PHASE - .5) % 1; y0 = J('upperleg01.R____head').y; tip = np.array([grip[0] + .03, y0 + (.34 if STAND else .50 - 1.167 * q if q < .55 else -.142 + .642 * ss((q - .55) / .45)), 0 if STAND else .13 * math.sin(math.pi * max(0, q - .55) / .45)])
    up = (grip - tip) / np.linalg.norm(grip - tip); metal = mat('metal', (.62, .64, .64), .4); at = lambda k: tuple(grip + up * k)
    tube('pole', [tuple(tip), tuple(tip + (grip - tip) * .5), at(-.05)], .0125, metal); tube('handle', [at(-.09), at(0), at(.075)], .021, trim); tube('basket', [tuple(tip + up * .07), tuple(tip + up * .085), tuple(tip + up * .10)], .034, trim)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .19, .23, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.6
    for to, power, color in (((-.62, -1, -.34), 6.5, (1, .58, .34)), ((-1, .9, -.7), 1.4, (.60, .82, 1))): l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = color; l.angle = .05; o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = Vector(to).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.type = 'ORTHO'; cam.ortho_scale = 2.06; mid = Vector((0, y0 + .10, 1.005)); co.location = mid + Vector((8, -4.2, .35)); co.rotation_euler = (mid - co.location).to_track_quat('-Z', 'Y').to_euler()
    rd = sc.render; rd.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; rd.film_transparent = True; rd.resolution_x, rd.resolution_y = 720, 1000; rd.resolution_percentage = int(100 * SCALE)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; rd.image_settings.file_format = 'PNG'; rd.image_settings.color_mode = 'RGBA'; rd.filepath = OUT; bpy.ops.render.render(write_still=True); sys.exit()

# --- the rock: bedded limestone falling away on both sides
def bed(x, y):
    q = Vector((x * .55, y * .55, 1.7)); e = max(0, abs(x + .15 + .5 * mn.noise(q)) - .85)
    z = -.045 * (x * x * .4) - .62 * e ** 1.18 - .55 * max(0, y - .75 - .3 * mn.noise(Vector((x * 1.3, 4, 0)))) ** 1.1 - .10 * max(0, -y - .9)
    z += .26 * mn.noise(q * 1.7) * min(1, e * 1.5 + .12) + .05 * mn.noise(Vector((x * 3.1, y * 3.1, 9))) * min(1, .25 + e)
    s = .17; t = z / s + .5 * mn.noise(Vector((x * .8, y * .8, 30))); k = math.floor(t); r = t - k
    step = (k + min(1, max(0, (r - .32) / .36)) - .5 * mn.noise(Vector((x * .8, y * .8, 30)))) * s                  # beds
    return z + (step - z) * min(1, e * 1.3) + .016 * abs(mn.noise(Vector((x * 5.5, y * 5.5, 3)))) + .004 * mn.noise(Vector((x * 17, y * 17, z * 14)))
nx, ny = 620, 260; X, Y = np.linspace(-4.6, 4.6, nx), np.linspace(-2.6, 1.9, ny)
g0 = bed(0, 0); rv = [(x, y, bed(x, y) - g0 - .004) for y in Y for x in X]; rf = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
rm = mat('rock', (.20, .195, .185), .95, .45, 34); rock = obj('rock', rv, rf, rm); n = rm.node_tree.nodes; lk = rm.node_tree.links
# lichen and grime, and the blaze painted by hand on the face that looks back at the camera
geo = n.new('ShaderNodeNewGeometry'); ns = n.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3.2; ns.inputs['Detail'].default_value = 9
ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = .38; ramp.color_ramp.elements[0].color = (.055, .062, .052, 1); ramp.color_ramp.elements[1].position = .66; ramp.color_ramp.elements[1].color = (.27, .265, .25, 1)
lk.new(geo.outputs['Position'], ns.inputs['Vector']); lk.new(ns.outputs[0], ramp.inputs[0]); lk.new(ramp.outputs[0], n['Principled BSDF'].inputs['Base Color'])

# loose blocks; the big one on the right carries the blaze that marks trails here: a white dot in a red ring
def block(x, y, size, seed, blaze=False):
    """A boulder: a sphere pushed onto randomly placed planes, with the edges left slightly round."""
    r = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7 if blaze else 5, radius=1)
    n = np.vstack([r.normal(size=(11, 3)), np.eye(3), -np.eye(3)]); n /= np.linalg.norm(n, axis=1)[:, None]; h = np.r_[r.uniform(.62, 1.0, 11), np.full(6, 1.05)]
    if blaze: n = np.array([[1, 0, .1], [-1, .1, .05], [0, -1, .10], [0, 1, 0], [.05, 0, 1], [0, 0, -1], [.7, -.2, .7], [-.75, 0, .66], [-.6, -.5, -.6]]); n /= np.linalg.norm(n, axis=1)[:, None]; h = np.array([1, 1, .66, .6, .84, .8, 1.06, 1.02, 1.1])
    d = np.array([v.co for v in bm.verts]); q = d * (np.maximum(d @ n.T / h, 0) ** 16).sum(1)[:, None] ** (-1 / 16) * size * ([1, .85, .74] if not blaze else [1, 1, 1])
    for v, c in zip(bm.verts, q): v.co = c
    bm.normal_update(); k = Vector((seed * 3.1, 0, 0))
    for v in bm.verts: v.co += v.normal * size * (.05 * mn.noise(v.co * (3 / size) + k) + .03 * mn.noise(v.co * (9 / size) + k) + .012 * mn.noise(v.co * (26 / size) + k))
    me = bpy.data.meshes.new('block'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('block', me); sc.collection.objects.link(o); me.shade_smooth()
    o.location = (x, y, bed(x, y) - g0 + size * (.30 if not blaze else .50)); o.rotation_euler = (0, 0, r.uniform(-.5, .5)) if not blaze else (.06, .03, -.10)
    if not blaze: me.materials.append(rm); return
    m = rm.copy(); me.materials.append(m); c = me.color_attributes.new('blaze', 'FLOAT_COLOR', 'POINT')
    for v in me.vertices:
        q = v.co; d = math.hypot(q.x + .02, q.z - .02) / size * (1 + .10 * mn.noise(q * 28)) + .02 * mn.noise(q * 90); f = q.y < 0 and mn.noise(q * 55) > -.52
        c.data[v.index].color = (.80, .80, .76, 1) if f and d < .22 else (.62, .020, .024, 1) if f and d < .44 else (0, 0, 0, 0)
    t = m.node_tree; at, mx, b = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeMix'), t.nodes['Principled BSDF']; at.layer_name = 'blaze'; mx.data_type = 'RGBA'
    old = b.inputs['Base Color'].links[0].from_socket; t.links.new(at.outputs[1], mx.inputs[0]); t.links.new(old, mx.inputs[6]); t.links.new(at.outputs[0], mx.inputs[7]); t.links.new(mx.outputs[2], b.inputs['Base Color'])
tick('ground')
block(.92, -.62, .30, 1, True)
tick('blaze')
for i, (x, y, z) in enumerate([(-.78, .30, .17), (-1.12, -.25, .26), (-1.62, .15, .30), (-2.05, -.35, .34), (-.60, -.72, .10), (.52, .42, .13), (1.42, .22, .27), (1.95, -.10, .33), (2.45, .10, .36), (.42, -.88, .08), (-1.35, -.85, .15), (1.55, -.80, .16), (-2.6, .1, .4), (-.25, -.95, .06)]): block(x, y, z, 20 + i)

tick('rock')
# --- grass in the cracks, as one mesh of bent blades
gv, gf = [], []
def tuft(x, y, count, size):
    z = bed(x, y) - g0
    for _ in range(count):
        a, l, w = rng.uniform(0, 6.283), size * rng.uniform(.45, 1.15), rng.uniform(.0014, .0032); lean = rng.uniform(.15, .75); px, py = x + rng.normal(0, .045), y + rng.normal(0, .045); i = len(gv); dx, dy = math.cos(a), math.sin(a)
        for k in range(5):
            t = k / 4; r = l * lean * t * t; h = l * t * (1 - .35 * lean * t); ww = w * (1 - t) + .0003
            gv.extend([(px + dx * r - dy * ww, py + dy * r + dx * ww, z + h - .01), (px + dx * r + dy * ww, py + dy * r - dx * ww, z + h - .01)])
            if k: gf.append((i + 2 * k - 2, i + 2 * k - 1, i + 2 * k + 1, i + 2 * k))
for _ in range(260):
    x = rng.normal(0, 1.9); y = rng.uniform(-1.7, .9)
    if abs(x) < .30 and y < .35 or abs(x - .92) < .30 and y < -.55: continue
    tuft(x, y, int(rng.uniform(18, 70)), rng.uniform(.07, .26))
grass = mat('grass', (.085, .095, .040), .7); grass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .0
obj('grass', gv, gf, grass, False)

tick('grass')
# --- light: the glow of the horizon in front of him, cold sky all around
sun_up = MOOD == 'sunrise'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
tc, sep, r = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs[2], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])
r.color_ramp.elements[0].color = (.030, .050, .058, 1); r.color_ramp.elements[1].color = (.050, .150, .200, 1); bg.inputs[1].default_value = 3.0 if sun_up else 2.1
def area(loc, size, power, color):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = color; o = bpy.data.objects.new('a', l); o.location = loc; sc.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area((3.4, 11, 2.1), (13, 2.0), 1500 if sun_up else 1150, (1, .50, .24)); area((-7, 7, 4.5), (6, 4), 520, (.36, .62, .80))
s = bpy.data.lights.new('sun', 'SUN'); s.energy = 13 if sun_up else 8; s.angle = .03; s.color = (1, .62, .34); so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so)
so.rotation_euler = Vector((-.80, -1, -.26 if sun_up else -.17)).to_track_quat('-Z', 'Y').to_euler()

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 53; cam.sensor_width = 36
co.location = (.12, -7.4, 1.75); co.rotation_euler = (Vector((.12, 0, .78)) - co.location).to_track_quat('-Z', 'Y').to_euler()
rd = sc.render; rd.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; rd.film_transparent = True; rd.resolution_x, rd.resolution_y = 2160, 1180; rd.resolution_percentage = int(100 * SCALE)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.cycles.max_bounces = 5; rd.image_settings.file_format = 'PNG'; rd.image_settings.color_mode = 'RGBA'; rd.filepath = OUT
bpy.ops.render.render(write_still=True)
