"""Cartoon garden gnome with a looping run cycle (legs, arms, body bob, hat wobble).
Faces -Y in Blender (+Z in three.js). About 1 m tall; scaled down on the site."""
import bpy, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 0, 16

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
M = {n: mat(n, c) for n, c in {'Skin': '#ffcfab', 'Tee': '#fff6e6', 'Hoodie': '#7a4bd1', 'HoodieTrim': '#6a3fc0', 'Hat': '#e2475b', 'Beard': '#fbf7ee',
                               'Boot': '#7a4a2e', 'Nose': '#ff9d8c', 'Eye': '#2b1d3a', 'Pants': '#4f86f7', 'Socks': '#f6c445', 'Print': '#ffffff'}.items()}
def act(): return bpy.context.active_object
def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; return e
def part(op, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    op(location=(0, 0, 0), **kw); o = act()
    o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc; o.parent = parent; o.data.materials.append(M[m])
    for p in o.data.polygons: p.use_smooth = True
    return o
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, **k)
cyl = lambda **k: bpy.ops.mesh.primitive_cylinder_add(vertices=16, **k)
cone = lambda **k: bpy.ops.mesh.primitive_cone_add(vertices=20, **k)

root = empty('Gnome', (0, 0, 0))
body = empty('Body', (0, 0, .36), root)                       # bobs
part(sphere, 'Tee', body, (0, 0, .14), (.21, .19, .25), radius=1).name = 'OutfitTee_Body'
part(bpy.ops.mesh.primitive_torus_add, 'Tee', body, (0, 0, -.06), (1, .9, 1), major_radius=.155, minor_radius=.028).name = 'OutfitTee_Hem'
part(sphere, 'Hoodie', body, (0, 0, .14), (.225, .205, .26), radius=1).name = 'OutfitHoodie_Body'
part(bpy.ops.mesh.primitive_torus_add, 'HoodieTrim', body, (0, 0, -.075), (1, .9, 1), major_radius=.16, minor_radius=.034).name = 'OutfitHoodie_Band'
part(sphere, 'HoodieTrim', body, (0, -.17, .02), (.11, .035, .045), radius=1).name = 'OutfitHoodie_Pocket'
for nm, y, host in (('OutfitTee_Print', -.2, 'OutfitTee_Body'), ('OutfitHoodie_Print', -.214, 'OutfitHoodie_Body')):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=.11, location=(0, 0, 0)); pl = bpy.context.active_object; pl.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(rotation=True); pl.location = (0, y - .02, .1); pl.parent = body; pl.data.materials.append(M['Print']); pl.name = nm
    sw = pl.modifiers.new('sw', 'SHRINKWRAP'); sw.target = bpy.data.objects[host]; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.offset = .004
    bpy.context.view_layer.update(); bpy.ops.object.modifier_apply(modifier='sw')
part(sphere, 'Pants', body, (0, 0, .0), (.17, .15, .1), radius=1)
head = empty('Head', (0, 0, .42), body)
part(sphere, 'Skin', head, (0, 0, 0), (.14, .14, .14), radius=1)
part(sphere, 'Nose', head, (0, -.14, -.01), (.05, .05, .05), radius=1)
for sx in (-1, 1):
    part(sphere, 'Eye', head, (sx * .055, -.12, .045), (.022, .015, .03), radius=1)
part(sphere, 'Beard', head, (0, -.08, -.1), (.14, .09, .15), radius=1)
part(cone, 'Beard', head, (0, -.09, -.24), (1, .6, 1), rot=(math.pi, 0, 0), radius1=.12, depth=.22)
part(sphere, 'Hoodie', head, (0, .09, -.1), (.155, .09, .11), radius=1).name = 'OutfitHoodie_Hood'
hat = empty('Hat', (0, 0, .09), head)                         # wobbles
part(cone, 'Hat', hat, (0, .02, .2), (1, 1, 1), rot=(math.radians(-10), 0, 0), radius1=.165, depth=.44)
part(bpy.ops.mesh.primitive_torus_add, 'Hat', hat, (0, 0, .0), (1, 1, 1), major_radius=.15, minor_radius=.03)
legs, arms = [], []
for sx in (-1, 1):
    hip = empty('Hip' + ('L' if sx < 0 else 'R'), (sx * .085, 0, .34), root)
    part(cyl, 'Pants', hip, (0, 0, -.1), radius=.046, depth=.17)
    part(bpy.ops.mesh.primitive_torus_add, 'Socks', hip, (0, 0, -.185), major_radius=.042, minor_radius=.018)
    part(sphere, 'Boot', hip, (0, -.04, -.22), (.065, .1, .05), radius=1)
    legs.append((hip, sx))
    sh = empty('Shoulder' + ('L' if sx < 0 else 'R'), (sx * .215, 0, .28), body)
    part(cyl, 'Skin', sh, (0, 0, -.09), radius=.032, depth=.15)
    part(cyl, 'Tee', sh, (0, 0, -.03), radius=.05, depth=.08).name = 'OutfitTee_Sleeve'
    part(cyl, 'Hoodie', sh, (0, 0, -.075), radius=.042, depth=.15).name = 'OutfitHoodie_Sleeve'
    part(bpy.ops.mesh.primitive_torus_add, 'HoodieTrim', sh, (0, 0, -.148), major_radius=.036, minor_radius=.013).name = 'OutfitHoodie_Cuff'
    part(sphere, 'Skin', sh, (0, 0, -.18), (.045, .045, .045), radius=1)
    arms.append((sh, sx))

# run cycle: two steps in 16 frames
def key(f, phase):
    s = math.sin(phase)
    for hip, sx in legs:
        hip.rotation_euler = (sx * s * math.radians(42), 0, 0); hip.keyframe_insert('rotation_euler', frame=f)
    for shd, sx in arms:
        shd.rotation_euler = (-sx * s * math.radians(50), 0, sx * math.radians(12)); shd.keyframe_insert('rotation_euler', frame=f)
    body.location = (0, 0, .36 + abs(math.cos(phase)) * .045); body.rotation_euler = (math.radians(-10), 0, s * math.radians(4))
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    hat.rotation_euler = (math.radians(8) + math.cos(phase * 2) * math.radians(9), s * math.radians(6), 0); hat.keyframe_insert('rotation_euler', frame=f)
for i in range(17):
    key(i, i / 16 * 2 * math.pi)

if '--render' in sys.argv:
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 50; cam.location = (1.6, -2.6, .7); cam.rotation_euler = (math.radians(84), 0, math.radians(32))
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3; lo = bpy.data.objects.new('s', ld); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(40), math.radians(-20), math.radians(20))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.9, .7, .6)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.render.resolution_x, sc.render.resolution_y = 500, 500
    [setattr(o, 'hide_render', True) for o in sc.objects if o.name.startswith('OutfitTee')]; sc.frame_set(4); sc.render.filepath = os.path.join(OUT, 'gnome2_preview.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(lo)

bpy.ops.wm.save_as_mainfile(filepath='/tmp/g2.blend')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'gnome2.glb'), export_format='GLB', export_animations=True,
                          export_force_sampling=True, export_animation_mode='SCENE', export_yup=True)
print('exported gnome')
