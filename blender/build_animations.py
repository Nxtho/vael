"""Animated props for the valley: a cartoon bird (wing flap loop), a windmill (blade spin)
and a flag (cloth wave via shape keys). Each is exported to its own GLB with its animation."""
import bpy, bmesh, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
FPS = 24

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.fps = FPS; return s
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_mats = {}
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
def act(): return bpy.context.active_object
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def apply_scale(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
def linear(o):
    if o.animation_data and o.animation_data.action:
        a = o.animation_data.action
        for layer in getattr(a, 'layers', []):
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        for fc in getattr(a, 'fcurves', []):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def export(name, sc):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_apply=False,
                              export_animations=True, export_frame_range=True, export_force_sampling=True,
                              export_animation_mode='SCENE', export_yup=True)
    print('exported', name)

# ---------------- bird ----------------
sc = reset(); sc.frame_start, sc.frame_end = 0, 18
body_m, belly_m, beak_m, eye_m, wing_m = mat('BirdBody', '#6fb0ff'), mat('BirdBelly', '#fff3d6'), mat('Beak', '#ffa63d'), mat('Eye', '#2b1d3a'), mat('Wing', '#4b8ef0')
root = bpy.data.objects.new('Bird', None); sc.collection.objects.link(root)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, segments=32, ring_count=16, location=(0, 0, 0))
body = act(); body.name = 'Body'; body.scale = (.62, .9, .58); apply_scale(body); body.data.materials.append(body_m); smooth(body); body.parent = root
bpy.ops.mesh.primitive_uv_sphere_add(radius=.36, segments=24, ring_count=12, location=(0, -.42, .2))
head = act(); head.name = 'Head'; head.data.materials.append(body_m); smooth(head); head.parent = body
bpy.ops.mesh.primitive_uv_sphere_add(radius=.3, segments=24, ring_count=12, location=(0, -.18, -.12))
belly = act(); belly.scale = (.85, 1.1, .7); apply_scale(belly); belly.data.materials.append(belly_m); smooth(belly); belly.parent = body
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.11, depth=.24, location=(0, -.82, .17), rotation=(math.radians(90), 0, 0))
beak = act(); beak.data.materials.append(beak_m); beak.parent = body
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.06, segments=12, ring_count=8, location=(sx * .17, -.7, .3))
    e = act(); e.data.materials.append(eye_m); smooth(e); e.parent = body
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.2, depth=.34, location=(0, .58, .08), rotation=(math.radians(-80), 0, math.radians(45)))
tail = act(); tail.scale = (1, .35, 1); tail.data.materials.append(wing_m); tail.parent = body
wings = []
for sx in (-1, 1):
    pivot = bpy.data.objects.new('WingPivot_' + ('L' if sx < 0 else 'R'), None); sc.collection.objects.link(pivot)
    pivot.location = (sx * .26, -.02, .12); pivot.parent = body
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, segments=24, ring_count=12, location=(0, 0, 0))
    w = act(); w.scale = (.62, .34, .07); apply_scale(w); w.location = (sx * .3, .05, 0)
    w.data.materials.append(wing_m); smooth(w); w.parent = pivot
    wings.append((pivot, sx))
# flap: up, down, up over 18 frames; body bobs opposite
for f, ang, bob in ((0, 48, -.04), (9, -38, .06), (18, 48, -.04)):
    for pv, sx in wings:
        pv.rotation_euler = (0, sx * -math.radians(ang), 0); pv.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, bob); body.keyframe_insert('location', frame=f)
export('bird', sc)

# ---------------- windmill ----------------
sc = reset(); sc.frame_start, sc.frame_end = 0, 96
wall, roof, wood, sail, door, win = mat('Wall', '#fff0d6'), mat('Roof', '#e2606f'), mat('Wood', '#a8673f'), mat('Sail', '#fff8ec'), mat('Door', '#7a4bd1'), mat('Window', '#ffe08a')
bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=1.0, radius2=.66, depth=3.0, location=(0, 0, 1.5))
t = act(); t.data.materials.append(wall); t.name = 'Tower'
bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.9, radius2=0, depth=1.3, location=(0, 0, 3.6))
r = act(); r.data.materials.append(roof)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.92, .45)); d = act(); d.scale = (.42, .2, .9); d.data.materials.append(door)
for z in (1.5, 2.4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.82 + (z - 1.5) * .1, z)); w = act(); w.scale = (.3, .2, .34); w.data.materials.append(win)
hub = bpy.data.objects.new('Blades', None); sc.collection.objects.link(hub); hub.location = (0, -.85, 2.9)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.18, depth=.3, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
c = act(); c.data.materials.append(wood); c.parent = hub
for k in range(4):
    a = k * math.pi / 2
    arm = bpy.data.objects.new('Arm', None); sc.collection.objects.link(arm); arm.parent = hub; arm.rotation_euler = (0, a, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.05, 1.15)); sp = act(); sp.scale = (.07, .07, 2.3); sp.data.materials.append(wood); sp.parent = arm
    bpy.ops.mesh.primitive_cube_add(size=1, location=(.26, -.08, 1.35)); sa = act(); sa.scale = (.42, .03, 1.7); sa.data.materials.append(sail); sa.parent = arm
for i, f in enumerate(range(0, 97, 24)):
    hub.rotation_euler = (0, -i * math.pi / 2, 0); hub.keyframe_insert('rotation_euler', frame=f)
linear(hub)
export('windmill', sc)

# ---------------- flag ----------------
sc = reset(); sc.frame_start, sc.frame_end = 0, 32
pole_m, cloth_m = mat('Pole', '#a8673f'), mat('Cloth', '#2fe0c6')
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.05, depth=3.2, location=(0, 0, 1.6)); act().data.materials.append(pole_m)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.1, location=(0, 0, 3.22)); act().data.materials.append(mat('Knob', '#f6c445'))
bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=6, size=1, location=(0, 0, 0))
cl = act(); cl.name = 'Cloth'; cl.data.materials.append(cloth_m)
# grid lies in XY; stand it up in XZ to the right of the pole (pennant shape)
for v in cl.data.vertices:
    x, y = v.co.x + .5, v.co.y + .5        # 0..1
    v.co = (x * 1.5 + .05, 0, 2.55 + (y - .5) * .9 * (1 - .7 * x))
cl.shape_key_add(name='Basis')
for name, ph in (('WaveA', 0), ('WaveB', math.pi)):
    sk = cl.shape_key_add(name=name)
    for i, v in enumerate(cl.data.vertices):
        x = v.co.x
        sk.data[i].co = (x, .22 * x * math.sin(x * 4.2 + ph), v.co.z + .05 * x * math.cos(x * 4 + ph))
keys = cl.data.shape_keys.key_blocks
for f, a, b in ((0, 1, 0), (8, .5, .5), (16, 0, 1), (24, .5, .5), (32, 1, 0)):
    keys['WaveA'].value = a; keys['WaveB'].value = b
    keys['WaveA'].keyframe_insert('value', frame=f); keys['WaveB'].keyframe_insert('value', frame=f)
export('flag', sc)
