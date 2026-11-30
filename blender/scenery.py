"""Vael valley scenery kit. Every piece sits on the ground at the origin (z=0) so it can be instanced and swayed.
Exported pieces (top-level empties): Tree_A, Tree_B, Pine_A, Pine_B, Bush, Rock_A, Rock_B, Toadstool, Grass, Flower, Fence,
Cloud_A, Cloud_B, Cloud_C, Mountain_A, Mountain_B. Materials ending in 'Tint' get per-instance colours in code."""
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, noise
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = math.radians; random.seed(7)
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_m = {}
def mat(name, hexc):
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); _m[name] = m; return m
def empty(name):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); return e
def link(o, parent, m, smooth=True):
    o.parent = parent; o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def active(): return bpy.context.active_object
def apply_all(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
def lumpy(parent, m, loc, r, sub=3, amt=.12, seed=0, squash=1.0, flat_bottom=None, smooth=True):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=(0, 0, 0)); o = active()
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for v in o.data.vertices:
        n = noise.noise(v.co * (2.2 / r) + off)
        v.co *= 1 + n * amt; v.co.z *= squash
        if flat_bottom is not None and v.co.z < flat_bottom: v.co.z = flat_bottom + (v.co.z - flat_bottom) * .25
    o.location = loc; return link(o, parent, m, smooth)
def skin(parent, m, pts, radii, sub=1, edges=None):
    me = bpy.data.meshes.new('sk'); me.from_pydata(pts, edges or [(i, i + 1) for i in range(len(pts) - 1)], []); me.update()
    o = bpy.data.objects.new('sk', me); sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    o.modifiers.new('s', 'SKIN'); sv = me.skin_vertices[0].data
    for i, r in enumerate(radii): sv[i].radius = r if isinstance(r, tuple) else (r, r)
    sv[0].use_root = True
    if sub: ss = o.modifiers.new('ss', 'SUBSURF'); ss.levels = sub
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    return link(o, parent, m)

bark, barkD, leaf, needle, bushM = mat('Bark', '#9a5f3e'), mat('BarkDark', '#7a4a30'), mat('LeafTint', '#ffffff'), mat('PineTint', '#ffffff'), mat('BushTint', '#ffffff')
stone, stoneD, cream, capR, white, gold = mat('Stone', '#a49fc0'), mat('StoneDark', '#8a84a8'), mat('Stem', '#fff3dc'), mat('Cap', '#e2475b'), mat('Dot', '#ffffff'), mat('Centre', '#ffc93c')
grassM, petal, stemG, fenceM, cloudM, mtn, snow = mat('GrassTint', '#ffffff'), mat('PetalTint', '#ffffff'), mat('FlowerStem', '#3f9a50'), mat('FenceWood', '#b07a4c'), mat('Cloud', '#ffffff'), mat('Mountain', '#c3c6ee'), mat('Snow', '#f7f8ff')

# ---- round-crowned trees ----
def tree(name, seed, lean):
    t = empty(name)
    skin(t, bark, [(0, 0, 0), (lean * .05, 0, .55), (lean * .14, .02, 1.2), (lean * .2, .04, 1.55)], [.2, .15, .12, .1])
    for a in (0, 2.1, 4.2):     # root flares
        skin(t, barkD, [(0, 0, .18), (math.cos(a) * .3, math.sin(a) * .3, .02)], [.08, .05], sub=1)
    cx = lean * .2
    for k, (x, y, z, r) in enumerate(((0, 0, 2.05, .9), (.55, .15, 1.75, .6), (-.52, -.1, 1.8, .62), (.1, -.45, 1.9, .55), (-.1, .45, 2.0, .55), (.15, .05, 2.55, .55))):
        lumpy(t, leaf, (cx + x, y, z), r, sub=3, amt=.1, seed=seed * 10 + k)
    return t
tree('Tree_A', 1, 1); tree('Tree_B', 2, -1)
# ---- pines with drooping, scalloped tiers ----
def pine(name, tiers, seed):
    p = empty(name)
    skin(p, bark, [(0, 0, 0), (0, 0, .9)], [.17, .13])
    z, r, h = .75, .95, 1.25
    for i in range(tiers):
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r, radius2=0, depth=h, location=(0, 0, 0)); o = active()
        for v in o.data.vertices:
            if v.co.z < 0:
                a = math.atan2(v.co.y, v.co.x); v.co.z -= .12 + .1 * math.cos(a * 8 + seed + i); v.co.x *= 1.06; v.co.y *= 1.06
        o.location = (0, 0, z + h / 2); link(o, p, needle, smooth=False)
        z += h * .5; r *= .76; h *= .85
    return p
pine('Pine_A', 4, 0); pine('Pine_B', 3, 1.7)
# ---- bush ----
b = empty('Bush')
for k, (x, y, z, r) in enumerate(((0, 0, .5, .7), (.62, .1, .38, .52), (-.58, -.08, .36, .5), (.1, .3, .85, .42), (-.2, -.35, .6, .45))):
    lumpy(b, bushM, (x, y, z), r, sub=3, amt=.12, seed=40 + k, flat_bottom=-r * .55)
# ---- rocks (faceted) ----
for name, sd, sq in (('Rock_A', 3, .6), ('Rock_B', 9, .8)):
    rk = empty(name); lumpy(rk, stone, (0, 0, .25), .7, sub=1, amt=.35, seed=sd, squash=sq, flat_bottom=-.3, smooth=False)
    lumpy(rk, stoneD, (.55, .2, .12), .32, sub=1, amt=.3, seed=sd + 5, squash=.7, flat_bottom=-.12, smooth=False)
# ---- toadstool ----
ts = empty('Toadstool')
skin(ts, cream, [(0, 0, 0), (.015, 0, .16), (0, 0, .3)], [.085, .065, .07])
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.25, location=(0, 0, 0)); cap = active()
bm = bmesh.new(); bm.from_mesh(cap.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.02], context='VERTS')
for v in bm.verts: v.co.z *= .72
bm.to_mesh(cap.data); bm.free(); cap.location = (0, 0, .29); link(cap, ts, capR)
bpy.ops.mesh.primitive_circle_add(vertices=24, radius=.25, fill_type='NGON', location=(0, 0, .28)); u = active(); link(u, ts, cream)
for k in range(6):
    a = k * 1.05 + .3; rr = .15 if k < 5 else 0; z = .29 + .18 * math.sqrt(max(0, 1 - (rr / .25) ** 2)) * .72
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=.045, location=(math.cos(a) * rr, math.sin(a) * rr, z)); d = active(); d.scale = (1, 1, .45); link(d, ts, white)
# ---- grass tuft: curved tapered blades ----
gr = empty('Grass')
bm = bmesh.new()
for k in range(6):
    a = k / 6 * 6.283 + random.uniform(-.3, .3); lean = random.uniform(.06, .15); h = random.uniform(.22, .34); w = random.uniform(.03, .04)
    ca, sa = math.cos(a), math.sin(a); px, py = -sa, ca
    def ring(t, width):
        cx = ca * (.03 + lean * t * t); cy = sa * (.03 + lean * t * t); z = h * t
        return [bm.verts.new((cx + px * width, cy + py * width, z)), bm.verts.new((cx - px * width, cy - py * width, z)), bm.verts.new((cx - ca * width * .6, cy - sa * width * .6, z))]
    r0, r1 = ring(0, w), ring(.5, w * .7); tip = bm.verts.new((ca * (.03 + lean), sa * (.03 + lean), h))
    for i in range(3):
        j = (i + 1) % 3; bm.faces.new((r0[i], r0[j], r1[j], r1[i])); bm.faces.new((r1[i], r1[j], tip))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new('grass'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('GrassBlades', me); sc.collection.objects.link(o); link(o, gr, grassM, smooth=False)
# ---- flower ----
fl = empty('Flower')
skin(fl, stemG, [(0, 0, 0), (.02, 0, .2), (0, 0, .4)], [.018, .016, .014], sub=0)
skin(fl, stemG, [(.01, 0, .12), (.09, 0, .16), (.12, 0, .13)], [.01, (.035, .008), .004], sub=0)   # leaf
for k in range(6):
    a = k * math.pi / 3
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=1, location=(0, 0, 0)); pe = active(); pe.scale = (.08, .04, .022)
    pe.rotation_euler = (0, R(-14), a); apply_all(pe); pe.location = (math.cos(a) * .075, math.sin(a) * .075, .42); link(pe, fl, petal)
bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=.05, location=(0, 0, .43)); c = active(); c.scale = (1, 1, .65); link(c, fl, gold)
# ---- fence section, 2 m ----
fe = empty('Fence')
for x in (-1, 1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, .45)); po = active(); po.scale = (.12, .12, .9); apply_all(po)
    bv = po.modifiers.new('b', 'BEVEL'); bv.width = .025; bv.segments = 2; bpy.ops.object.modifier_apply(modifier='b')
    for v in po.data.vertices:
        if v.co.z > .4: v.co.z += .06 * (1 - abs(v.co.x) / .06)   # pointy top
    link(po, fe, fenceM, smooth=False)
for z in (.32, .68):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z)); ra = active(); ra.scale = (2.1, .07, .11); ra.rotation_euler = (0, R(random.uniform(-2, 2)), 0); apply_all(ra)
    bv = ra.modifiers.new('b', 'BEVEL'); bv.width = .02; bv.segments = 2; bpy.ops.object.modifier_apply(modifier='b'); link(ra, fe, fenceM, smooth=False)
# ---- clouds: merged puffs with a flattened base ----
def cloud(name, n, seed):
    random.seed(seed); cl = empty(name); w = n * 2.6
    mb = bpy.data.metaballs.new(name + 'MB'); mb.resolution = mb.render_resolution = .5; mb.threshold = .6
    def puff(x, y, z, r):
        e = mb.elements.new(type='BALL'); e.co = (x, y, z); e.radius = r * 1.5; e.stiffness = 2.2
    for i in range(n): puff(i * 2.6 - w / 2 + random.uniform(-.4, .4), random.uniform(-1, 1), 0, random.uniform(2.2, 3.0))
    for i in range(n - 2): puff((i + 1) * 2.6 - w / 2 + random.uniform(-.6, .6), random.uniform(-.8, .8), random.uniform(1.6, 2.4), random.uniform(2.4, 3.2))
    for i in range(max(1, n - 4)): puff(random.uniform(-w / 5, w / 5), random.uniform(-.5, .5), random.uniform(3.4, 4.2), random.uniform(2, 2.6))
    o = bpy.data.objects.new(name + 'M', mb); sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.context.view_layer.update()
    bpy.ops.object.convert(target='MESH'); m = active()
    for v in m.data.vertices:
        if v.co.z < -.6: v.co.z = -.6 + (v.co.z + .6) * .2
    dm = m.modifiers.new('d', 'DECIMATE'); dm.ratio = .35; bpy.ops.object.modifier_apply(modifier='d')
    link(m, cl, cloudM)
cloud('Cloud_A', 5, 1); cloud('Cloud_B', 6, 2); cloud('Cloud_C', 4, 3)
# ---- mountains: faceted peak, unit height, snow cap ----
def mountain(name, seed):
    random.seed(seed); mt = empty(name)
    bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=.6, radius2=0, depth=1, location=(0, 0, .5)); o = active()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.subdivide(number_cuts=2); bpy.ops.object.mode_set(mode='OBJECT')
    for v in o.data.vertices:
        h = (v.co.z + .5)
        if h < .98: v.co.x += random.uniform(-.05, .05) * (1 - h); v.co.y += random.uniform(-.05, .05) * (1 - h); v.co.z += random.uniform(-.04, .04) * h * (1 - h) * 4
    o.location = (0, 0, .5); link(o, mt, mtn, smooth=False)
    bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=.24, radius2=0, depth=.4, location=(0, 0, 0)); cp = active()
    for v in cp.data.vertices:
        if v.co.z < 0: a = math.atan2(v.co.y, v.co.x); v.co.z -= .05 + .05 * math.sin(a * 3 + seed); v.co.x *= 1.04; v.co.y *= 1.04
    cp.location = (0, 0, .8); link(cp, mt, snow, smooth=False)
mountain('Mountain_A', 1); mountain('Mountain_B', 4)

if '--render' in sys.argv:
    lay = [('Tree_A', -7, 0), ('Tree_B', -4.5, 0), ('Pine_A', -2, 0), ('Pine_B', 0, 0), ('Bush', 2, 0), ('Rock_A', 4, 0), ('Rock_B', 5.5, 0), ('Toadstool', 6.8, 0), ('Grass', 7.5, 0), ('Flower', 8.1, 0), ('Fence', 10, 0)]
    for n, x, y in lay: bpy.data.objects[n].location = (x, y, 0)
    for n, x in (('Mountain_A', -4), ('Mountain_B', 2)): o = bpy.data.objects[n]; o.location = (x, 14, 0); o.scale = (7, 7, 7)
    for n, x in (('Cloud_A', -10), ('Cloud_B', 4), ('Cloud_C', 14)): o = bpy.data.objects[n]; o.location = (x, 30, 12); o.scale = (.6, .6, .6)
    for o in sc.objects:
        if o.type == 'MESH' and o.active_material and o.active_material.name.endswith('Tint'):
            o.active_material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb('#4fa35b'), 1)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 28; cam.location = (1.5, -13, 3.2); cam.rotation_euler = (R(82), 0, 0)
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = bpy.data.objects.new('s', ld); sc.collection.objects.link(lo); lo.rotation_euler = (R(50), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 1100, 520
    sc.render.filepath = os.path.join(OUT, 'scenery_preview.png'); bpy.ops.render.render(write_still=True); sys.exit(0)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'scenery.glb'), export_format='GLB', export_yup=True)
print('exported scenery')
