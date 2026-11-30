"""Tiny mushroom hut for a visitor's gnome plot. Cap material 'HutCap' gets recoloured to match the gnome's hat.
Door faces -Y in Blender (+Z in three.js). Also a little name sign post ('SignBoard' gets a canvas texture in code)."""
import bpy, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = math.radians
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
M = {n: mat(n, c) for n, c in {'HutStem': '#f6ead2', 'HutCap': '#e2475b', 'Spot': '#fffaf0', 'Door': '#8a5a36', 'Frame': '#5c3a24',
                               'Glass': '#ffe7a3', 'Knob': '#f6c445', 'Wood': '#a8744a', 'SignBoard': '#f3e2bf', 'Grass': '#5aa654', 'Stone': '#cfc6d8'}.items()}
def link(o): sc.collection.objects.link(o); return o
def part(op, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), smooth=True, **kw):
    op(location=(0, 0, 0), **kw); o = bpy.context.active_object
    o.scale = scale; o.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc; o.parent = parent; o.data.materials.append(M[m])
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, **k)
cyl = lambda **k: bpy.ops.mesh.primitive_cylinder_add(vertices=24, **k)

hut = link(bpy.data.objects.new('Hut', None))
# bulgy stem: lathe a profile with screw modifier
prof = [(.42, 0), (.47, .2), (.46, .45), (.4, .68), (.33, .8)]
me = bpy.data.meshes.new('stem'); me.from_pydata([(x, 0, z) for x, z in prof], [(i, i + 1) for i in range(len(prof) - 1)], []); me.update()
st = link(bpy.data.objects.new('Stem', me)); st.parent = hut
sm = st.modifiers.new('s', 'SCREW'); sm.steps = sm.render_steps = 28; sm.use_merge_vertices = True
bpy.context.view_layer.objects.active = st; st.select_set(True); bpy.ops.object.modifier_apply(modifier='s')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
st.data.materials.append(M['HutStem'])
for p in st.data.polygons: p.use_smooth = True
# cap: squashed dome with a lip
cap = part(sphere, 'HutCap', hut, (0, 0, .78), (.78, .78, .52))
for v in cap.data.vertices:
    if v.co.z < 0: v.co.z *= .25
part(bpy.ops.mesh.primitive_torus_add, 'HutCap', hut, (0, 0, .76), (1, 1, .7), major_radius=.72, minor_radius=.08)
for a, r, s in ((0, .42, .11), (1.3, .5, .09), (2.4, .28, .08), (3.5, .55, .1), (4.4, .36, .09), (5.4, .62, .08), (0, 0, .09), (.9, .66, .07), (2.9, .66, .07)):
    z = .78 + .52 * math.sqrt(max(0, 1 - (r / .78) ** 2))
    part(sphere, 'Spot', hut, (math.cos(a) * r, math.sin(a) * r, z - .01), (s, s, s * .4), rot=(math.atan2(-math.sin(a) * r, 1.2), math.atan2(math.cos(a) * r, 1.2), 0))
# door, frame, window, knob
part(cyl, 'Frame', hut, (0, -.43, .22), (.85, 1.3, 1), rot=(R(90), 0, 0), radius=.19, depth=.12)
part(cyl, 'Door', hut, (0, -.47, .21), (.85, 1.3, 1), rot=(R(90), 0, 0), radius=.155, depth=.1)
part(sphere, 'Knob', hut, (.07, -.53, .2), (.025, .025, .025))
part(cyl, 'Frame', hut, (.27, -.37, .56), rot=(R(90), 0, R(-36)), radius=.09, depth=.06)
part(cyl, 'Glass', hut, (.29, -.39, .56), rot=(R(90), 0, R(-36)), radius=.068, depth=.04)
# little stepping stones and a tuft
for i, (x, y) in enumerate(((0, -.72), (.08, -.98), (-.04, -1.22))):
    part(cyl, 'Stone', hut, (x, y, .01), (1, .8, 1), radius=.1, depth=.04)
for a in (2.2, 4.1, 5.6):
    part(bpy.ops.mesh.primitive_cone_add, 'Grass', hut, (math.cos(a) * .5, math.sin(a) * .5, .07), (1, .4, 1), rot=(0, R(10), a), vertices=4, radius1=.05, depth=.18, smooth=False)
# name sign on a post, to the left of the door
sign = link(bpy.data.objects.new('Sign', None)); sign.parent = hut; sign.location = (-.62, -.55, 0)
part(cyl, 'Wood', sign, (0, 0, .25), radius=.025, depth=.5)
b = part(bpy.ops.mesh.primitive_cube_add, 'SignBoard', sign, (0, -.03, .5), (.32, .025, .1), size=1, smooth=False)
b.name = 'SignBoard'
# UVs on the board front so a name texture maps cleanly
bpy.context.view_layer.objects.active = b; bpy.ops.object.select_all(action='DESELECT'); b.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=1); bpy.ops.object.mode_set(mode='OBJECT')
uv = b.data.uv_layers.active.data
for p in b.data.polygons:
    if p.normal.y < -.9:   # front face: map whole texture
        xs = [b.data.vertices[v].co.x for v in p.vertices]; zs = [b.data.vertices[v].co.z for v in p.vertices]
        for li, vi in zip(p.loop_indices, p.vertices):
            co = b.data.vertices[vi].co; uv[li].uv = ((co.x - min(xs)) / (max(xs) - min(xs)), (co.z - min(zs)) / (max(zs) - min(zs)))
    else:
        for li in p.loop_indices: uv[li].uv = (.02, .02)
part(bpy.ops.mesh.primitive_cube_add, 'Frame', sign, (0, -.02, .5), (.34, .02, .12), size=1, smooth=False)

if '--render' in sys.argv:
    cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); sc.camera = cam
    cd.lens = 50; cam.location = (1.9, -3.4, 1.6); cam.rotation_euler = (R(75), 0, R(30))
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = link(bpy.data.objects.new('s', ld)); lo.rotation_euler = (R(40), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 480, 480
    sc.render.filepath = os.path.join(OUT, 'hut_preview.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam); bpy.data.objects.remove(lo)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'gnomehut.glb'), export_format='GLB', export_yup=True)
print('exported hut')
