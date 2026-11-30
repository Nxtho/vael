"""Brody the moose v2: one smooth metaball body, jointed legs, cloven hooves, droopy snout, palmate antlers.
Paul the wedge-tailed eagle perched on the right antler: hooked beak, angry brow, golden nape, folded wings.
Walk cycle 24f. Faces -Y in Blender (+Z in three.js)."""
import bpy, math, sys, os
from mathutils import Vector, Quaternion
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 0, 72
R = math.radians

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*srgb(hexc), 1); b.inputs['Roughness'].default_value = .8; return m
M = {n: mat(n, c) for n, c in {
    'Fur': '#8a5a3c', 'FurDark': '#5c3a28', 'Mane': '#3d2418', 'Muzzle': '#9a6646', 'Nose': '#2c1d1a', 'Sock': '#d9c7ad',
    'Hoof': '#2a2024', 'Antler': '#efd9a7', 'Eye': '#1f1629', 'EyeWhite': '#fffaf0', 'Blush': '#ff9d8c', 'Inner': '#c98c74',
    'Eagle': '#3b291f', 'EagleDark': '#24180f', 'EagleNape': '#d49a4a', 'Beak': '#f2c23a', 'BeakTip': '#3a2c26',
    'Iris': '#f0a020', 'Talon': '#f2c23a'}.items()}

def link(o): sc.collection.objects.link(o); return o
def empty(name, loc, parent=None, rot=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None)); e.location = loc; e.rotation_euler = rot; e.parent = parent; return e
def finish(o, m, parent, loc, smooth=True):
    o.data.materials.clear(); o.data.materials.append(M[m]); o.parent = parent; o.location = loc
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def part(op, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    op(location=(0, 0, 0), **kw); o = bpy.context.active_object
    o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(o, m, parent, loc)
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1, **k)
cone = lambda **k: bpy.ops.mesh.primitive_cone_add(vertices=16, **k)

def qdir(d):  # rotation taking +X to direction d
    return Vector((1, 0, 0)).rotation_difference(Vector(d).normalized())
_n = [0]
def blob(m, parent, loc, elems, res=.04, decimate=None):
    """elems: (type, co, radius, (sx,sy,sz) or None, dir or None). Metaballs merged into one smooth mesh."""
    _n[0] += 1; name = 'MB%dX' % _n[0]
    mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = res; mb.threshold = .6
    o = link(bpy.data.objects.new(name, mb))
    for typ, co, r, size, d in elems:
        e = mb.elements.new(type=typ); e.co = co; e.radius = r; e.stiffness = 2
        if size: e.size_x, e.size_y, e.size_z = size
        if d: e.rotation = qdir(d)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.context.view_layer.update(); bpy.ops.object.convert(target='MESH')
    mo = bpy.context.active_object
    if decimate:
        md = mo.modifiers.new('d', 'DECIMATE'); md.ratio = decimate; bpy.ops.object.modifier_apply(modifier='d')
    return finish(mo, m, parent, loc)

def skin(m, parent, loc, pts, edges, radii, sub=2, root=0):
    """Skin-modifier body: pts along a skeleton, radii (rx, ry) at each point, smoothed with subsurf."""
    _n[0] += 1; me = bpy.data.meshes.new('SK%d' % _n[0]); me.from_pydata(pts, edges, []); me.update()
    o = link(bpy.data.objects.new(me.name, me))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    o.modifiers.new('skin', 'SKIN'); sv = me.skin_vertices[0].data
    for i, r in enumerate(radii): sv[i].radius = r if isinstance(r, tuple) else (r, r)
    sv[root].use_root = True
    ss = o.modifiers.new('ss', 'SUBSURF'); ss.levels = sub
    bpy.ops.object.modifier_apply(modifier='skin'); bpy.ops.object.modifier_apply(modifier='ss')
    return finish(o, m, parent, loc)
def chain(n): return [(i, i + 1) for i in range(n - 1)]
E, C, B = 'ELLIPSOID', 'CAPSULE', 'BALL'

# ---------------- moose v3: chunky and joined ----------------
root = empty('Moose', (0, 0, 0))
body = empty('Body', (0, 0, .95), root)
# one skin mesh from tail to nose: rump, barrel, chest, withers, neck, skull, droopy muzzle
P = [(0, .66, .1), (0, .42, .02), (0, .05, 0), (0, -.3, .06), (0, -.52, .26), (0, -.7, .46), (0, -.86, .62), (0, -1.0, .66), (0, -1.2, .58), (0, -1.36, .5), (0, -1.47, .45)]
RAD = [(.05, .05), (.37, .37), (.43, .42), (.43, .45), (.33, .37), (.25, .27), (.25, .26), (.28, .27), (.2, .21), (.2, .18), (.15, .13)]
skin('Fur', body, (0, 0, 0), P, chain(len(P)), RAD)
skin('Mane', body, (0, 0, 0), [(0, -.1, .4), (0, -.4, .55), (0, -.66, .7), (0, -.84, .84)], chain(4), [(.07, .05), (.1, .08), (.08, .07), (.05, .04)])
head = empty('Head', (0, -1.0, .66), body)          # static anchor for antlers, face and the fishing rod
neck = head
skin('Muzzle', head, (0, 0, 0), [(0, -.34, -.14), (0, -.48, -.18)], chain(2), [(.15, .08), (.12, .07)])
for sx in (-1, 1):
    part(sphere, 'Nose', head, (sx * .065, -.555, -.17), (.035, .025, .04), rot=(0, 0, R(sx * 20)))
    part(sphere, 'EyeWhite', head, (sx * .15, -.17, .1), (.08, .05, .09))
    part(sphere, 'Eye', head, (sx * .16, -.21, .1), (.046, .022, .056))
    part(sphere, 'EyeWhite', head, (sx * .175, -.228, .128), (.014, .007, .014))
    part(sphere, 'Mane', head, (sx * .15, -.19, .21), (.075, .022, .022), rot=(0, R(sx * -10), 0))
    part(sphere, 'Blush', head, (sx * .18, -.3, -.06), (.05, .016, .03))
    ear = empty('Ear', (sx * .22, .06, .16), head, rot=(0, R(sx * -30), R(sx * -15)))
    skin('FurDark', ear, (0, 0, 0), [(0, 0, 0), (sx * .1, 0, .01), (sx * .18, 0, .02)], chain(3), [(.035, .045), (.035, .08), (.015, .035)])
skin('Mane', head, (0, 0, 0), [(0, -.02, -.2), (0, .0, -.34), (0, .03, -.44)], chain(3), [.06, .05, .035])   # the bell

antlers = []
for sx in (-1, 1):
    a = empty('Antler' + ('L' if sx < 0 else 'R'), (sx * .13, .06, .2), head); a.scale = (1.15, 1.15, 1.15)
    AP = [(0, 0, 0), (sx * .14, 0, .06), (sx * .3, .02, .14), (sx * .48, .03, .18), (sx * .62, .03, .2)]
    rad = [(.045, .045), (.045, .045), (.1, .03), (.13, .03), (.09, .026)]
    E2 = chain(5)
    for (bx, tx, tz) in ((2, .27, .34), (3, .42, .38), (3, .54, .37), (4, .66, .33), (4, .76, .22), (2, .2, .02)):
        AP.append((sx * tx, .03, tz)); rad.append((.026, .02)); E2.append((bx, len(AP) - 1))
    skin('Antler', a, (0, 0, 0), AP, E2, rad)
    antlers.append(a)

legs = []
for sx, sy, ph in ((-1, -.38, 0), (1, -.38, math.pi), (-1, .36, math.pi), (1, .36, 0)):
    hip = empty('Hip', (sx * .23, sy, .75), root)
    skin('FurDark', hip, (0, 0, 0), [(0, 0, .14), (0, 0, -.22), (0, -.01, -.58)], chain(3), [(.15, .16), (.11, .12), (.09, .095)])
    for hx in (-1, 1):
        part(sphere, 'Hoof', hip, (hx * .036, -.03, -.62), (.05, .085, .055))
    legs.append((hip, ph))

# ---------------- Paul, wedge-tailed eagle ----------------
perch = empty('Paul', (.44, .03, .31), antlers[1]); perch.scale = (1.45, 1.45, 1.45)
pb = empty('PaulBody', (0, 0, .03), perch)
skin('Eagle', pb, (0, 0, 0), [(0, .02, -.03), (0, 0, .06), (0, -.01, .15), (0, 0, .21)], chain(4), [(.05, .05), (.085, .08), (.08, .075), (.05, .05)])
skin('EagleDark', pb, (0, 0, 0), [(0, .03, -.02), (0, .1, -.1), (0, .14, -.16)], chain(3), [(.04, .015), (.06, .012), (.03, .01)])   # wedge tail
for sx in (-1, 1):
    skin('EagleDark', pb, (0, 0, 0), [(sx * .035, -.005, .02), (sx * .035, -.02, -.04)], chain(2), [.03, .022])   # feathered trousers
    for k in (-1, 0, 1):
        part(cone, 'Talon', pb, (sx * .035 + k * .014, -.045, -.06), rot=(R(-80), 0, 0), radius1=.008, depth=.035)
wings = []
for sx in (-1, 1):
    w = empty('PaulWing' + ('L' if sx < 0 else 'R'), (sx * .07, .01, .17), pb)
    skin('EagleDark', w, (0, 0, 0), [(sx * .01, 0, 0), (sx * .015, .04, -.08), (sx * .012, .08, -.17), (sx * .008, .11, -.24)], chain(4),
         [(.02, .05), (.022, .06), (.015, .045), (.008, .02)])
    wings.append((w, sx))
phead = empty('PaulHead', (0, -.01, .24), pb)
skin('EagleNape', phead, (0, 0, 0), [(0, .05, -.03), (0, .02, 0), (0, -.03, .01)], chain(3), [.055, .07, .065])
skin('Eagle', phead, (0, 0, 0), [(0, .02, .04), (0, -.04, .045)], chain(2), [(.05, .02), (.045, .018)])   # dark crown
for sx in (-1, 1):
    part(sphere, 'EyeWhite', phead, (sx * .036, -.05, .015), (.018, .012, .016))
    part(sphere, 'Iris', phead, (sx * .039, -.059, .013), (.011, .006, .011))
    part(sphere, 'Eye', phead, (sx * .04, -.063, .012), (.0055, .004, .0065))
    skin('EagleDark', phead, (0, 0, 0), [(sx * .058, -.045, .04), (sx * .012, -.068, .024)], chain(2), [(.012, .01), (.009, .007)])   # angry V brow
beak = empty('Beak', (0, -.05, -.005), phead)
skin('Beak', beak, (0, 0, 0), [(0, .0, .0), (0, -.035, -.005), (0, -.06, -.018), (0, -.068, -.04)], chain(4), [.026, .021, .013, .005])   # hooked beak
part(sphere, 'BeakTip', beak, (0, -.066, -.04), (.006, .006, .008))
part(sphere, 'Beak', beak, (0, -.01, -.02), (.02, .03, .01))

# ---------------- walk cycle ----------------
N = 24
for f in range(N + 1):
    p = f / N * 2 * math.pi
    for hip, ph in legs:
        hip.rotation_euler = (math.sin(p + ph) * R(28), 0, 0); hip.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, .95 + abs(math.sin(p)) * .045); body.rotation_euler = (math.sin(p * 2) * R(1.5), 0, math.sin(p) * R(2.5))
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    pb.rotation_euler = (math.sin(p * 2 + 1.4) * R(5), 0, math.sin(p) * R(4)); pb.keyframe_insert('rotation_euler', frame=f)
    turn = math.copysign(min(1, abs(math.sin(p)) * 3), math.sin(p)) * R(35)
    phead.rotation_euler = (0, 0, turn); phead.keyframe_insert('rotation_euler', frame=f)
    for w, sx in wings:
        w.rotation_euler = (0, sx * (R(6) + max(0, math.sin(p * 2)) * R(14)), 0); w.keyframe_insert('rotation_euler', frame=f)


# ---------------- idle: frames 25..72 (legs planted, breathing, Paul scanning and a little flap) ----------------
for f in range(25, 73):
    q = (f - 25) / 47; p = q * 2 * math.pi
    for hip, ph in legs:
        hip.rotation_euler = (0, 0, 0); hip.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, .95 + math.sin(p * 2) * .012); body.rotation_euler = (math.sin(p) * R(1.2), 0, math.sin(p) * R(1.5))
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    pb.rotation_euler = (math.sin(p * 2) * R(3), 0, 0); pb.keyframe_insert('rotation_euler', frame=f)
    look = R(50) if q < .3 else (R(-45) if q < .62 else 0)
    phead.rotation_euler = (math.sin(p * 4) * R(4), 0, look); phead.keyframe_insert('rotation_euler', frame=f)
    flap = max(0, math.sin((q - .7) / .2 * math.pi)) if .7 < q < .9 else 0
    for w, sx in wings:
        w.rotation_euler = (0, sx * (R(6) + flap * R(70)), 0); w.keyframe_insert('rotation_euler', frame=f)
for o in sc.objects:
    ad = o.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, 'fcurves', []):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

if '--render' in sys.argv:
    cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); sc.camera = cam
    view = sys.argv[sys.argv.index('--render') + 1] if len(sys.argv) > sys.argv.index('--render') + 1 else 'full'
    if view == 'paul': cd.lens = 85; cam.location = (1.2, -1.9, 2.75); cam.rotation_euler = (R(80), 0, R(22))
    else: cd.lens = 45; cam.location = (3.6, -4.8, 2.2); cam.rotation_euler = (R(78), 0, R(36))
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = link(bpy.data.objects.new('s', ld)); lo.rotation_euler = (R(40), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 640, 640
    sc.frame_set(5); sc.render.filepath = os.path.join(OUT, 'moose3_%s.png' % view); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(lo)

print('verts', sum(len(o.data.vertices) for o in sc.objects if o.type == 'MESH'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'moose.glb'), export_format='GLB', export_animations=True,
                          export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
print('exported moose')
