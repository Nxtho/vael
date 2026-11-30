"""Second batch of props: gnome burrow front, arched bridge, duck (paddle + head dip),
and three bird species (robin, finch, gull). Each exported to its own GLB.
Everything faces -Y in Blender (+Z in three.js); 1 Blender unit = 1 site unit."""
import bpy, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'

_m = {}
def reset(frames=24):
    _m.clear(); bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.fps = 24; s.frame_start, s.frame_end = 0, frames; return s
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); _m[name] = m; return m
def act(): return bpy.context.active_object
def empty(sc, name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; return e
def part(op, m, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), smooth=True, **kw):
    op(location=(0, 0, 0), **kw); o = act(); o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, **k)
cyl = lambda **k: bpy.ops.mesh.primitive_cylinder_add(**{'vertices': 24, **k})
cube = lambda **k: bpy.ops.mesh.primitive_cube_add(size=1, **k)
torus = lambda **k: bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=10, **k)
cone = lambda **k: bpy.ops.mesh.primitive_cone_add(**{'vertices': 20, **k})
def out(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_animations=True,
                              export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
    print('exported', name)

R90 = math.pi / 2
# ---------------- burrow front ----------------
sc = reset()
stone, door, knob, wood, glass, frame, pot, leaf, petal, brick, path = (mat('Stone', '#b9b2c9'), mat('Door', '#3f9a6a'), mat('Knob', '#f6c445'),
    mat('Wood', '#a8673f'), mat('Glass', '#ffe08a'), mat('Frame', '#7a4a2e'), mat('Pot', '#d9774f'), mat('Leaf', '#4fa35b'), mat('Petal', '#ff9fb0'), mat('Chimney', '#c97b52'), mat('PathStone', '#d8cfe4'))
root = empty(sc, 'Burrow')
# stone face the door sits in
part(cyl, stone, root, (0, .02, 1.0), (1.35, 1, 1.15), rot=(R90, 0, 0), radius=1, depth=.22)
# round door with planks and a gold knob
part(cyl, door, root, (0, -.1, .7), rot=(R90, 0, 0), radius=.66, depth=.12)
for x in (-.33, 0, .33):
    part(cube, frame, root, (x, -.17, .7), (.035, .02, 1.15))
part(sphere, knob, root, (0, -.2, .7), (.075, .06, .075))
part(torus, wood, root, (0, -.14, .7), rot=(R90, 0, 0), major_radius=.7, minor_radius=.07)
part(cube, wood, root, (0, -.35, .03), (1.5, .55, .08))                   # doorstep
# round windows either side
for x in (-1.75, 1.75):
    part(cyl, glass, root, (x, -.06, 1.0), rot=(R90, 0, 0), radius=.36, depth=.06)
    part(torus, wood, root, (x, -.1, 1.0), rot=(R90, 0, 0), major_radius=.38, minor_radius=.06)
    part(cube, frame, root, (x, -.12, 1.0), (.04, .02, .72)); part(cube, frame, root, (x, -.12, 1.0), (.72, .02, .04))
    part(cube, wood, root, (x, -.2, .6), (.8, .25, .06))                   # window box
    for k in range(4):
        part(sphere, petal if k % 2 else leaf, root, (x - .27 + k * .18, -.22, .7), (.09, .09, .09))
# chimney poking out of the hill
part(cyl, brick, root, (1.1, 1.5, 3.0), radius=.24, depth=1.6)
part(cyl, brick, root, (1.1, 1.5, 3.82), radius=.3, depth=.14)
# flower pots by the door
for x in (-1.0, 1.0):
    part(cone, pot, root, (x, -.55, .2), rot=(math.pi, 0, 0), radius1=.2, radius2=.14, depth=.38)
    part(sphere, leaf, root, (x, -.55, .48), (.22, .22, .2))
    part(sphere, petal, root, (x + .08, -.65, .58), (.07, .07, .07)); part(sphere, mat('Petal2', '#ffe08a'), root, (x - .08, -.6, .6), (.07, .07, .07))
# lantern on a post
part(cyl, wood, root, (-1.55, -.8, .7), radius=.05, depth=1.4)
part(cube, wood, root, (-1.4, -.8, 1.38), (.35, .05, .05))
part(cube, glass, root, (-1.25, -.8, 1.22), (.16, .16, .22)); part(cone, frame, root, (-1.25, -.8, 1.4), radius1=.14, depth=.14, vertices=4)
# little fence
for i, x in enumerate((-2.6, -2.2, -1.8, 1.8, 2.2, 2.6)):
    part(cube, wood, root, (x, -.6 - abs(x) * .08, .3), (.09, .09, .6))
for side in (-1, 1):
    part(cube, wood, root, (side * 2.2, -.76, .42), (.9, .05, .07)); part(cube, wood, root, (side * 2.2, -.76, .22), (.9, .05, .07))
# stepping stones out the front
for i in range(4):
    part(cyl, path, root, ((i % 2) * .25 - .1, -1.0 - i * .55, .02), radius=.22 - i * .01, depth=.06, vertices=10)
out('burrow')

# ---------------- bridge ----------------
sc = reset(); wood, rail = mat('Wood', '#a8673f'), mat('Rail', '#8a5434')
root = empty(sc, 'Bridge')
N = 14
for i in range(N):
    t = i / (N - 1); x = -2.2 + t * 4.4; z = .65 * math.sin(math.pi * t); slope = .65 * math.pi * math.cos(math.pi * t) / 4.4
    part(cube, wood, root, (x, 0, z + .3), (.3, 1.5, .08), rot=(0, -math.atan(slope), 0))
for y in (-.7, .7):
    for t in (0, .5, 1):
        x = -2.2 + t * 4.4; z = .65 * math.sin(math.pi * t)
        part(cyl, rail, root, (x, y, z + .62), radius=.06, depth=.65, vertices=10)
    cu = bpy.data.curves.new('Rail', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(20)
    for k in range(21):
        t = k / 20; sp.points[k].co = (-2.2 + t * 4.4, y, .65 * math.sin(math.pi * t) + .92, 1)
    cu.bevel_depth = .05; cu.bevel_resolution = 3
    o = bpy.data.objects.new('Rail', cu); sc.collection.objects.link(o); o.parent = root
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
    act().data.materials.append(rail)
out('bridge')

# ---------------- duck ----------------
sc = reset(64)
white, green, beak, eye, wingc = mat('DuckBody', '#f3efe6'), mat('DuckHead', '#2f8a5e'), mat('DuckBeak', '#ffa63d'), mat('DuckEye', '#2b1d3a'), mat('DuckWing', '#b98a5c')
root = empty(sc, 'Duck'); body = empty(sc, 'DuckBody', (0, 0, 0), root)
part(sphere, white, body, (0, .05, .12), (.22, .32, .16))
part(cone, white, body, (0, .36, .22), rot=(math.radians(-60), 0, 0), radius1=.1, depth=.2)
for sx in (-1, 1):
    part(sphere, wingc, body, (sx * .17, .1, .16), (.06, .2, .1))
neck = empty(sc, 'DuckNeck', (0, -.18, .2), body)
part(cyl, white, neck, (0, 0, .1), radius=.07, depth=.22)
part(sphere, green, neck, (0, -.03, .26), (.12, .12, .11))
part(sphere, beak, neck, (0, -.16, .24), (.06, .09, .025))
for sx in (-1, 1):
    part(sphere, eye, neck, (sx * .07, -.1, .3), (.02, .015, .022))
for f in range(0, 65, 4):
    body.location = (0, 0, math.sin(f / 64 * 4 * math.pi) * .015); body.rotation_euler = (math.sin(f / 64 * 2 * math.pi) * .05, 0, 0)
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    dip = max(0, math.sin((f - 36) / 20 * math.pi)) if 36 <= f <= 56 else 0
    neck.rotation_euler = (-dip * 1.1, 0, 0); neck.keyframe_insert('rotation_euler', frame=f)
out('duck')

# ---------------- birds ----------------
def bird(name, body_c, belly_c, wing_c, beak_c, size=1., wing_len=.62, wing_w=.34, crest=False, tail_len=.34, flap=((0, 48), (9, -38), (18, 48)), frames=18):
    sc = reset(frames)
    B, Be, W, K, E = mat(name + 'Body', body_c), mat(name + 'Belly', belly_c), mat(name + 'Wing', wing_c), mat(name + 'Beak', beak_c), mat(name + 'Eye', '#2b1d3a')
    root = empty(sc, name); body = empty(sc, name + 'BodyPivot', (0, 0, 0), root)
    part(sphere, B, body, (0, 0, 0), (.31 * size, .45 * size, .29 * size))
    part(sphere, B, body, (0, -.42 * size, .2 * size), (.36 * size, .36 * size, .36 * size))
    part(sphere, Be, body, (0, -.18 * size, -.12 * size), (.25 * size, .33 * size, .21 * size))
    part(cone, K, body, (0, -.82 * size, .17 * size), rot=(R90, 0, 0), radius1=.1 * size, depth=.22 * size, vertices=12)
    for sx in (-1, 1):
        part(sphere, E, body, (sx * .17 * size, -.7 * size, .3 * size), (.06 * size, .05 * size, .06 * size))
    part(cone, W, body, (0, .55 * size, .08 * size), (1, tail_len / .34 * .35, 1), rot=(math.radians(-80), 0, math.radians(45)), radius1=.2 * size, depth=.34 * size, vertices=4)
    if crest:
        part(cone, B, body, (0, -.45 * size, .58 * size), rot=(math.radians(25), 0, 0), radius1=.11 * size, depth=.28 * size, vertices=8)
    pivots = []
    for sx in (-1, 1):
        pv = empty(sc, name + 'Wing' + ('L' if sx < 0 else 'R'), (sx * .26 * size, -.02, .12 * size), body)
        part(sphere, W, pv, (sx * wing_len / 2 * size, .05, 0), (wing_len / 2 * size, wing_w / 2 * size, .07 * size)); pivots.append((pv, sx))
    for f, ang in flap:
        for pv, sx in pivots:
            pv.rotation_euler = (0, sx * -math.radians(ang), 0); pv.keyframe_insert('rotation_euler', frame=f)
    out(name.lower())
bird('Robin', '#9a5f3e', '#ff8a4a', '#7a4a2e', '#ffc93c', size=.85)
bird('Finch', '#ffd23f', '#fff3b0', '#2b1d3a', '#ff9d3c', size=.65, flap=((0, 55), (5, -40), (10, 55)), frames=10)
bird('Gull', '#fbfbff', '#ffffff', '#c9cede', '#ffc93c', size=.95, wing_len=1.6, wing_w=.32, tail_len=.3,
     flap=((0, 30), (8, -25), (16, 30), (40, 8)), frames=40)
