"""Brody the moose, with Paul the wedge-tailed eagle perched on his antlers.
Walk cycle (4 legs, head nod, Paul bobs and flicks wings). Faces -Y in Blender (+Z in three.js)."""
import bpy, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 0, 24
R = math.radians

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
M = {n: mat(n, c) for n, c in {
    'Fur': '#8a5a3c', 'FurDark': '#5c3a28', 'Belly': '#b98a63', 'Muzzle': '#a8775a', 'Nose': '#3a2620',
    'Hoof': '#2e2224', 'Antler': '#f1dcb0', 'Eye': '#241a2e', 'EyeWhite': '#fff8ee', 'Blush': '#ff9d8c',
    'Eagle': '#4a3426', 'EagleNape': '#d9a55a', 'Beak': '#f4c542', 'Talon': '#f4c542'}.items()}
def act(): return bpy.context.active_object
def empty(name, loc, parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; e.parent = parent; return e
def part(op, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    op(location=(0, 0, 0), **kw); o = act()
    o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc; o.parent = parent; o.data.materials.append(M[m])
    for p in o.data.polygons: p.use_smooth = True
    return o
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, **k)
cyl = lambda **k: bpy.ops.mesh.primitive_cylinder_add(vertices=14, **k)
cone = lambda **k: bpy.ops.mesh.primitive_cone_add(vertices=14, **k)

root = empty('Moose', (0, 0, 0))
body = empty('Body', (0, 0, 1.0), root)
# chunky cartoon body: big shoulder hump, slimmer rump
part(sphere, 'Fur', body, (0, -.15, .05), (.42, .55, .42))
part(sphere, 'FurDark', body, (0, -.42, .3), (.36, .32, .3))      # hump
part(sphere, 'Fur', body, (0, .38, 0), (.36, .38, .35))            # rump
part(sphere, 'Belly', body, (0, -.05, -.22), (.32, .45, .2))
part(sphere, 'FurDark', body, (0, .72, .12), (.07, .07, .09))       # stubby tail

neck = empty('Neck', (0, -.6, .25), body)
part(sphere, 'FurDark', neck, (0, -.15, .12), (.22, .26, .3), rot=(R(-30), 0, 0))
head = empty('Head', (0, -.32, .38), neck)
part(sphere, 'Fur', head, (0, 0, 0), (.24, .26, .24))
part(sphere, 'Muzzle', head, (0, -.3, -.1), (.19, .26, .16), rot=(R(10), 0, 0))   # long droopy moose nose
part(sphere, 'Nose', head, (0, -.52, -.08), (.13, .07, .08))
for sx in (-1, 1):
    part(sphere, 'Hoof', head, (sx * .06, -.565, -.07), (.025, .015, .03))   # nostrils
    part(sphere, 'EyeWhite', head, (sx * .14, -.17, .08), (.065, .04, .075))
    part(sphere, 'Eye', head, (sx * .15, -.205, .085), (.038, .02, .048))
    part(sphere, 'EyeWhite', head, (sx * .16, -.222, .11), (.012, .006, .012))
    part(sphere, 'Blush', head, (sx * .17, -.26, -.06), (.05, .015, .03))
    part(sphere, 'FurDark', head, (sx * .25, .05, .14), (.12, .04, .06), rot=(0, R(sx * -30), 0))   # ears
part(sphere, 'FurDark', head, (0, -.12, -.3), (.07, .05, .12))   # bell (dewlap)

# palmate antlers: flat paddles with tines
antlers = []
for sx in (-1, 1):
    a = empty('Antler' + ('L' if sx < 0 else 'R'), (sx * .14, .02, .2), head)
    part(cyl, 'Antler', a, (sx * .1, 0, .04), radius=.035, depth=.22, rot=(0, R(sx * 70), 0))
    part(sphere, 'Antler', a, (sx * .36, .02, .16), (.24, .06, .15), rot=(R(-8), R(sx * 18), 0))
    for i, t in enumerate((-.12, -.02, .08, .18)):
        part(cone, 'Antler', a, (sx * (.36 + t * 1.6), .02, .3 + .04 * (1 - abs(t) * 4)), radius1=.035, depth=.14,
             rot=(0, R(sx * (t * 140)), 0))
    part(cone, 'Antler', a, (sx * .58, .02, .14), radius1=.035, depth=.13, rot=(0, R(sx * 80), 0))
    antlers.append(a)

# Paul the eagle sits on the right antler paddle
perch = empty('Paul', (.36, .02, .29), antlers[1]); perch.scale = (1.35, 1.35, 1.35)
pb = empty('PaulBody', (0, 0, .02), perch)
part(sphere, 'Eagle', pb, (0, 0, .1), (.085, .08, .12), rot=(R(-12), 0, 0))
part(sphere, 'Eagle', pb, (0, .1, -.04), (.05, .1, .025), rot=(R(-35), 0, 0))     # wedge tail
phead = empty('PaulHead', (0, -.02, .23), pb)
part(sphere, 'EagleNape', phead, (0, 0, 0), (.065, .065, .065))
part(sphere, 'Eagle', phead, (0, .015, .02), (.06, .055, .05))
part(cone, 'Beak', phead, (0, -.07, -.01), radius1=.025, depth=.06, rot=(R(100), 0, 0))
for sx in (-1, 1):
    part(sphere, 'EyeWhite', phead, (sx * .035, -.045, .015), (.016, .01, .016))
    part(sphere, 'Eye', phead, (sx * .037, -.052, .015), (.009, .006, .01))
    part(sphere, 'Talon', pb, (sx * .03, -.02, -.04), (.02, .03, .015))
wings = []
for sx in (-1, 1):
    w = empty('PaulWing' + ('L' if sx < 0 else 'R'), (sx * .07, .0, .15), pb)
    part(sphere, 'Eagle', w, (sx * .02, .04, -.05), (.03, .1, .1), rot=(R(-20), 0, 0))
    wings.append((w, sx))

legs = []
for sx, sy, ph in ((-1, -.42, 0), (1, -.42, math.pi), (-1, .38, math.pi), (1, .38, 0)):
    hip = empty('Leg', (sx * .24, sy, .85), root)
    part(sphere, 'FurDark', hip, (0, 0, -.12), (.12, .14, .2))
    part(cyl, 'FurDark', hip, (0, 0, -.38), radius=.08, depth=.5)
    part(sphere, 'FurDark', hip, (0, 0, -.6), (.085, .085, .085))
    part(cyl, 'FurDark', hip, (0, 0, -.72), radius=.065, depth=.24)
    part(sphere, 'Hoof', hip, (0, -.03, -.82), (.08, .1, .05))
    legs.append((hip, ph))

N = 24
for f in range(N + 1):
    p = f / N * 2 * math.pi
    for hip, ph in legs:
        hip.rotation_euler = (math.sin(p + ph) * R(26), 0, 0); hip.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, 1.0 + abs(math.sin(p)) * .04); body.rotation_euler = (math.sin(p * 2) * R(1.5), 0, math.sin(p) * R(2))
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    neck.rotation_euler = (math.sin(p * 2 + .6) * R(5), 0, 0); neck.keyframe_insert('rotation_euler', frame=f)
    pb.rotation_euler = (math.sin(p * 2 + 1.4) * R(8), 0, math.sin(p) * R(5)); pb.keyframe_insert('rotation_euler', frame=f)
    phead.rotation_euler = (0, 0, math.sin(p) * R(25)); phead.keyframe_insert('rotation_euler', frame=f)
    for w, sx in wings:
        w.rotation_euler = (0, sx * (R(10) + max(0, math.sin(p * 2)) * R(35)), 0); w.keyframe_insert('rotation_euler', frame=f)

if '--render' in sys.argv:
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 45; cam.location = (3.4, -4.6, 2.3); cam.rotation_euler = (R(76), 0, R(36))
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = bpy.data.objects.new('s', ld); sc.collection.objects.link(lo); lo.rotation_euler = (R(40), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 640, 640
    sc.frame_set(5); sc.render.filepath = os.path.join(OUT, 'moose_preview.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(lo)

bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'moose.glb'), export_format='GLB', export_animations=True,
                          export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
print('exported moose')
