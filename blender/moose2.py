"""Brody the moose v2: one smooth metaball body, jointed legs, cloven hooves, droopy snout, palmate antlers.
Paul the wedge-tailed eagle perched on the right antler: hooked beak, angry brow, golden nape, folded wings.
Walk cycle 24f. Faces -Y in Blender (+Z in three.js)."""
import bpy, math, sys, os
from mathutils import Vector, Quaternion
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 0, 24
R = math.radians

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*srgb(hexc), 1); b.inputs['Roughness'].default_value = .8; return m
M = {n: mat(n, c) for n, c in {
    'Fur': '#7b4a2e', 'FurDark': '#4e2f1f', 'Mane': '#3d2418', 'Muzzle': '#9a6646', 'Nose': '#2c1d1a', 'Sock': '#d9c7ad',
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

# ---------------- moose ----------------
root = empty('Moose', (0, 0, 0))
body = empty('Body', (0, 0, 1.02), root)
# spine: tail -> rump -> belly -> chest -> withers (hump) -> neck
skin('Fur', body, (0, 0, 0),
     [(0, .66, .12), (0, .46, .04), (0, .12, -.02), (0, -.26, .0), (0, -.5, .14), (0, -.66, .34), (0, -.78, .52)],
     chain(7), [(.05, .05), (.3, .32), (.34, .36), (.36, .42), (.3, .4), (.21, .24), (.17, .19)])
skin('Mane', body, (0, 0, 0), [(0, -.18, .4), (0, -.42, .5), (0, -.62, .56)], chain(3), [(.06, .04), (.08, .07), (.05, .04)])
neck = empty('Neck', (0, -.78, .52), body)
head = empty('Head', (0, -.08, .1), neck)
skin('Fur', head, (0, 0, 0),
     [(0, .1, .05), (0, -.06, .02), (0, -.26, -.07), (0, -.44, -.12), (0, -.54, -.18)],
     chain(5), [(.17, .17), (.21, .22), (.15, .16), (.17, .15), (.13, .1)])
skin('Muzzle', head, (0, 0, 0), [(0, -.4, -.2), (0, -.52, -.22)], chain(2), [(.13, .07), (.11, .06)])
skin('Mane', head, (0, 0, 0), [(0, -.02, -.14), (0, .0, -.28), (0, .03, -.38)], chain(3), [.05, .045, .03])   # the bell
for sx in (-1, 1):
    part(sphere, 'Nose', head, (sx * .055, -.59, -.15), (.028, .02, .034), rot=(0, 0, R(sx * 20)))
    part(sphere, 'EyeWhite', head, (sx * .14, -.12, .1), (.065, .045, .075))
    part(sphere, 'Eye', head, (sx * .15, -.155, .1), (.04, .02, .05))
    part(sphere, 'EyeWhite', head, (sx * .16, -.172, .123), (.012, .006, .012))
    part(sphere, 'Mane', head, (sx * .14, -.14, .19), (.07, .02, .02), rot=(0, R(sx * -12), 0))
    part(sphere, 'Blush', head, (sx * .15, -.26, -.07), (.045, .015, .028))
    ear = empty('Ear', (sx * .2, .08, .14), head, rot=(0, R(sx * -30), R(sx * -15)))
    skin('FurDark', ear, (0, 0, 0), [(0, 0, 0), (sx * .1, 0, .01), (sx * .17, 0, .02)], chain(3), [(.03, .04), (.03, .07), (.015, .03)])

antlers = []
for sx in (-1, 1):
    a = empty('Antler' + ('L' if sx < 0 else 'R'), (sx * .12, .06, .18), head)
    P = [(0, 0, 0), (sx * .14, 0, .06), (sx * .3, .02, .14), (sx * .48, .03, .18), (sx * .62, .03, .2)]
    rad = [(.04, .04), (.04, .04), (.09, .025), (.12, .025), (.08, .022)]
    E2 = chain(5)
    for k, (bx, tx, tz) in enumerate(((2, .27, .34), (3, .42, .37), (3, .52, .36), (4, .64, .33), (4, .74, .22), (2, .2, .02))):
        P.append((sx * tx, .03, tz)); rad.append((.022, .016)); E2.append((bx, len(P) - 1))
    skin('Antler', a, (0, 0, 0), P, E2, rad)
    antlers.append(a)

legs = []
for sx, sy, ph, front in ((-1, -.46, 0, True), (1, -.46, math.pi, True), (-1, .42, math.pi, False), (1, .42, 0, False)):
    hip = empty('Hip', (sx * .22, sy, .92), root)
    top = (0, 0, .06) if front else (0, .04, .08)
    skin('Fur', hip, (0, 0, 0), [top, (0, .0, -.18), (0, 0, -.46)], chain(3), [(.14, .17), (.1, .12), (.07, .075)])
    knee = empty('Knee', (0, 0, -.46), hip)
    skin('Sock', knee, (0, 0, 0), [(0, 0, .02), (0, 0, -.2), (0, -.01, -.38)], chain(3), [(.07, .075), (.045, .05), (.05, .055)])
    for hx in (-1, 1):
        part(sphere, 'Hoof', knee, (hx * .026, -.03, -.42), (.032, .065, .04))
    legs.append((hip, knee, ph, front))

# ---------------- Paul, wedge-tailed eagle ----------------
perch = empty('Paul', (.42, .03, .3), antlers[1]); perch.scale = (1.6, 1.6, 1.6)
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
    for hip, knee, ph, front in legs:
        s = math.sin(p + ph)
        hip.rotation_euler = (s * R(24), 0, 0); hip.keyframe_insert('rotation_euler', frame=f)
        lift = max(0, math.cos(p + ph))                      # knee folds while the foot swings forward
        knee.rotation_euler = ((1 if front else -1) * lift * R(48), 0, 0); knee.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, 1.02 + abs(math.sin(p)) * .035); body.rotation_euler = (math.sin(p * 2) * R(1.2), 0, math.sin(p) * R(2.2))
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    neck.rotation_euler = (math.sin(p * 2 + .6) * R(4), 0, 0); neck.keyframe_insert('rotation_euler', frame=f)
    head.rotation_euler = (math.sin(p * 2 + 1.2) * R(3), 0, math.sin(p) * R(3)); head.keyframe_insert('rotation_euler', frame=f)
    pb.rotation_euler = (math.sin(p * 2 + 1.4) * R(5), 0, math.sin(p) * R(4)); pb.keyframe_insert('rotation_euler', frame=f)
    # sharp, snappy head turns like a raptor scanning
    turn = math.copysign(min(1, abs(math.sin(p)) * 3), math.sin(p)) * R(35)
    phead.rotation_euler = (0, 0, turn); phead.keyframe_insert('rotation_euler', frame=f)
    for w, sx in wings:
        w.rotation_euler = (0, sx * (R(6) + max(0, math.sin(p * 2)) * R(14)), 0); w.keyframe_insert('rotation_euler', frame=f)

if '--render' in sys.argv:
    cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); sc.camera = cam
    view = sys.argv[sys.argv.index('--render') + 1] if len(sys.argv) > sys.argv.index('--render') + 1 else 'full'
    if view == 'paul': cd.lens = 85; cam.location = (1.2, -1.9, 2.75); cam.rotation_euler = (R(80), 0, R(22))
    else: cd.lens = 45; cam.location = (3.6, -4.8, 2.2); cam.rotation_euler = (R(78), 0, R(36))
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = link(bpy.data.objects.new('s', ld)); lo.rotation_euler = (R(40), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 640, 640
    sc.frame_set(5); sc.render.filepath = os.path.join(OUT, 'moose2_%s.png' % view); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(lo)

print('verts', sum(len(o.data.vertices) for o in sc.objects if o.type == 'MESH'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'moose.glb'), export_format='GLB', export_animations=True,
                          export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
print('exported moose')
