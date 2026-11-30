"""Cuter bees and birds. Round bodies, big heads, eyes with highlights, rosy cheeks,
layered wing feathers, fanned tails. Faces -Y in Blender (+Z in three.js).
Exports bee, bird (bluebird), robin, finch, gull."""
import bpy, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
R90 = math.pi / 2
_m = {}
def reset(frames):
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
def empty(sc, name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; e.parent = parent; return e
def part(m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), shape='sphere', name=None, **kw):
    if shape == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=1, location=(0, 0, 0))
    elif shape == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=kw.get('v', 14), radius1=1, depth=1, location=(0, 0, 0))
    elif shape == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=kw.get('v', 12), radius=1, depth=1, location=(0, 0, 0))
    elif shape == 'torus': bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=kw.get('minor', .2), major_segments=36, minor_segments=10, location=(0, 0, 0))
    o = act(); o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    if name: o.name = name
    for p in o.data.polygons: p.use_smooth = True
    return o
def out(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_animations=True,
                              export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
    print('exported', name)
def eyes(parent, x, y, z, r, eye, shine, name_prefix='Tiny'):
    for sx in (-1, 1):
        part(eye, parent, (sx * x, y, z), (r, r * .8, r * 1.1), name=name_prefix + 'Eye')
        part(shine, parent, (sx * x - sx * r * .25, y - r * .7, z + r * .4), (r * .38, r * .2, r * .38), name=name_prefix + 'Shine')

# ---------------- bee ----------------
sc = reset(4)
Y, K, W, E, S, P = mat('BeeYellow', '#ffd23f'), mat('BeeStripe', '#3a2a35'), mat('BeeWing', '#dff6ff'), mat('BeeEye', '#2b1d3a'), mat('BeeShine', '#ffffff'), mat('BeeCheek', '#ff9fb0')
root = empty(sc, 'Bee'); body = empty(sc, 'BeeBody', parent=root)
part(Y, body, (0, .08, 0), (.17, .2, .16))                                   # round abdomen
for y, r in ((.03, .18), (.13, .178)):
    part(K, body, (0, y, 0), (r, r * .97, .045), rot=(R90, 0, 0), shape='cyl', v=28)    # stripes as bands
part(K, body, (0, .29, 0), (.035, .07, .035), rot=(-R90, 0, 0), shape='cone', v=10)     # stinger
part(Y, body, (0, -.16, .03), (.14, .13, .13))                                # big head
eyes(body, .055, -.27, .06, .032, E, S)
for sx in (-1, 1):
    part(P, body, (sx * .09, -.25, 0), (.03, .012, .02), name='TinyCheek')
    part(K, body, (sx * .045, -.2, .17), (.008, .008, .07), rot=(math.radians(-25), sx * .4, 0), shape='cyl', name='TinyAntenna')
    part(K, body, (sx * .075, -.24, .23), (.02, .02, .02), name='TinyAntennaTip')
wings = []
for sx in (-1, 1):
    pv = empty(sc, 'BeeWing' + ('L' if sx < 0 else 'R'), (sx * .06, 0, .14), body)
    part(W, pv, (sx * .13, .02, 0), (.13, .075, .012)); part(W, pv, (sx * .1, .12, -.01), (.09, .055, .01))
    wings.append((pv, sx))
for f, a in ((0, 45), (2, -20), (4, 45)):
    for pv, sx in wings:
        pv.rotation_euler = (0, sx * -math.radians(a), 0); pv.keyframe_insert('rotation_euler', frame=f)
body.location = (0, 0, 0); body.keyframe_insert('location', frame=0); body.location = (0, 0, .012); body.keyframe_insert('location', frame=2); body.location = (0, 0, 0); body.keyframe_insert('location', frame=4)
out('bee')

# ---------------- birds ----------------
def bird(name, body_c, belly_c, wing_c, tip_c, beak_c, cheek=None, size=1., wing_len=1., crest=False, tail='fan',
         flap=((0, 50), (9, -40), (18, 50)), frames=18):
    sc = reset(frames); k = size
    B, Be, Wg, T, Bk = mat(name + 'Body', body_c), mat(name + 'Belly', belly_c), mat(name + 'Wing', wing_c), mat(name + 'Tip', tip_c), mat(name + 'Beak', beak_c)
    E, S = mat(name + 'Eye', '#2b1d3a'), mat(name + 'Shine', '#ffffff')
    root = empty(sc, name); body = empty(sc, name + 'Pivot', parent=root)
    part(B, body, (0, .08 * k, 0), (.3 * k, .4 * k, .28 * k))                    # egg body
    part(B, body, (0, -.3 * k, .2 * k), (.27 * k, .27 * k, .26 * k))             # big round head
    part(Be, body, (0, -.12 * k, -.06 * k), (.22 * k, .3 * k, .2 * k))           # belly
    part(Bk, body, (0, -.6 * k, .18 * k), (.07 * k, .14 * k, .06 * k), rot=(R90, 0, 0), shape='cone', v=10)
    eyes(body, .12 * k, -.5 * k, .26 * k, .045 * k, E, S)
    if cheek:
        for sx in (-1, 1): part(mat(name + 'Cheek', cheek), body, (sx * .17 * k, -.46 * k, .15 * k), (.05 * k, .02 * k, .035 * k), name='TinyCheek')
    if crest:
        for i, a in enumerate((-.35, 0, .35)):
            part(B, body, (0, -.33 * k + i * .05 * k, .45 * k), (.04 * k, .1 * k, .13 * k), rot=(math.radians(-30 + i * 15), 0, 0))
    # tail: three fanned feathers
    for i, a in enumerate((-.38, 0, .38)):
        part(T if tail == 'fan' else Wg, body, (math.sin(a) * .12 * k, .5 * k, .1 * k), (.07 * k, .2 * k, .025 * k), rot=(math.radians(-15), 0, a))
    # feet tucked under
    for sx in (-1, 1): part(Bk, body, (sx * .08 * k, .1 * k, -.27 * k), (.025 * k, .07 * k, .02 * k), name='TinyFoot')
    pivots = []
    for sx in (-1, 1):
        pv = empty(sc, name + 'Wing' + ('L' if sx < 0 else 'R'), (sx * .24 * k, -.02 * k, .12 * k), body)
        L = .5 * wing_len * k
        part(Wg, pv, (sx * L * .55, 0, 0), (L * .6, .17 * k, .045 * k))                       # wing base
        for j in range(3):                                                                    # scalloped feather tips
            part(T, pv, (sx * (L * .75 + j * L * .17), .07 * k + j * .045 * k, -.005), (L * .28, .08 * k, .035 * k), rot=(0, 0, sx * (.25 + j * .18)))
        pivots.append((pv, sx))
    for f, ang in flap:
        for pv, sx in pivots:
            pv.rotation_euler = (0, sx * -math.radians(ang), 0); pv.keyframe_insert('rotation_euler', frame=f)
    out(name.lower())

bird('Bird', '#6fb0ff', '#fff3d6', '#4b8ef0', '#3a6fd0', '#ffa63d', cheek='#ff9fb0')
bird('Robin', '#a26a48', '#ff8a4a', '#875538', '#6e4430', '#ffc93c', size=.9)
bird('Finch', '#ffd23f', '#fff3b0', '#3a2a35', '#2b1d3a', '#ff9d3c', cheek='#ffb38a', size=.75, crest=True,
     flap=((0, 55), (5, -40), (10, 55)), frames=10)
bird('Gull', '#fbfbff', '#ffffff', '#c9cede', '#5a5f74', '#ffc93c', size=1.0, wing_len=2.4, tail='plain',
     flap=((0, 30), (8, -25), (16, 30), (40, 8)), frames=40)
