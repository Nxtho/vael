"""Bee (fast wing buzz + body bob) and butterfly (slow wing flap). Each faces -Y in Blender (+Z in three.js)."""
import bpy, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'

def reset(frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.fps = 24; s.frame_start, s.frame_end = 0, frames; return s
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
def act(): return bpy.context.active_object
def empty(sc, name, loc, parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; return e
def part(op, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    op(location=(0, 0, 0), **kw); o = act(); o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1, **k)
def out(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_animations=True,
                              export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
    print('exported', name)

# ---------------- bee ----------------
sc = reset(4)
Y, K, W, E = mat('BeeYellow', '#ffd23f'), mat('BeeStripe', '#2b1d3a'), mat('BeeWing', '#e9fbff'), mat('BeeEye', '#2b1d3a')
root = empty(sc, 'Bee', (0, 0, 0)); body = empty(sc, 'BeeBody', (0, 0, 0), root)
part(sphere, Y, body, (0, .02, 0), (.16, .22, .15))
for y in (-.02, .08):
    part(bpy.ops.mesh.primitive_torus_add, K, body, (0, y, 0), (1, 1, 1), rot=(math.pi / 2, 0, 0), major_radius=.15 - abs(y) * .2, minor_radius=.028)
part(sphere, Y, body, (0, -.2, .03), (.11, .1, .1))
for sx in (-1, 1):
    part(sphere, E, body, (sx * .05, -.29, .06), (.025, .02, .03))
part(bpy.ops.mesh.primitive_cone_add, K, body, (0, .26, 0), rot=(math.radians(-90), 0, 0), radius1=.04, depth=.09, vertices=10)
wings = []
for sx in (-1, 1):
    pv = empty(sc, 'BeeWing' + ('L' if sx < 0 else 'R'), (sx * .05, -.02, .13), body)
    part(sphere, W, pv, (sx * .12, .04, 0), (.13, .07, .015)); wings.append((pv, sx))
for f, a in ((0, 40), (2, -25), (4, 40)):
    for pv, sx in wings:
        pv.rotation_euler = (0, sx * -math.radians(a), 0); pv.keyframe_insert('rotation_euler', frame=f)
out('bee')

# ---------------- butterfly ----------------
sc = reset(12)
B, Wm = mat('FlyBody', '#2b1d3a'), mat('FlyWing', '#ff9fd2')
Spot = mat('FlySpot', '#fff1c9')
root = empty(sc, 'Butterfly', (0, 0, 0)); body = empty(sc, 'FlyBody', (0, 0, 0), root)
part(sphere, B, body, (0, 0, 0), (.035, .2, .035))
part(sphere, B, body, (0, -.2, .01), (.045, .045, .045))
wings = []
for sx in (-1, 1):
    pv = empty(sc, 'FlyWing' + ('L' if sx < 0 else 'R'), (sx * .03, 0, .01), body)
    part(sphere, Wm, pv, (sx * .17, -.07, 0), (.17, .14, .012))
    part(sphere, Wm, pv, (sx * .13, .12, 0), (.12, .1, .012))
    part(sphere, Spot, pv, (sx * .2, -.08, .008), (.05, .045, .01))
    wings.append((pv, sx))
for f, a in ((0, 70), (6, -15), (12, 70)):
    for pv, sx in wings:
        pv.rotation_euler = (0, sx * -math.radians(a), 0); pv.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, .03 if a < 0 else -.02); body.keyframe_insert('location', frame=f)
out('butterfly')
