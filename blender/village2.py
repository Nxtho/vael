"""Vael village v2: Cottage_A..D, Well, Lantern, WashLine, Garden, Cart. Door faces -Y (three.js +Z).
Lit windows use material 'Glass'; each cottage has a 'Chimney' empty at the chimney top for smoke."""
import bpy, bmesh, math, sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clothes_lib import tee, Q
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; R = math.radians; random.seed(3)
Q['step'] = .09; Q['seg'] = 2
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_m = {}
def mat(n, c):
    if n in _m: return _m[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(c), 1); _m[n] = m; return m
def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; e.parent = parent; return e
def part(m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), shape='cube', bevel=0, v=20, r2=0, minor=.1, smooth=None, name=None):
    if shape == 'cube': bpy.ops.mesh.primitive_cube_add(size=1)
    elif shape == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=1, depth=1)
    elif shape == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=1, radius2=r2, depth=1)
    elif shape == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=v, ring_count=max(6, v // 2), radius=1)
    elif shape == 'torus': bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=minor, major_segments=v, minor_segments=8)
    o = bpy.context.active_object; o.scale = scale; o.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; bpy.ops.object.modifier_apply(modifier='b')
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth if smooth is not None else shape in ('cyl', 'sphere', 'torus', 'cone')
    if name: o.name = name
    return o
def roof(m, parent, loc, w, d, h, over=.22, curve=0):
    """gable roof with overhang, ridge along X; optional sag curve for a storybook look"""
    me = bpy.data.meshes.new('roof'); bm = bmesh.new(); n = 6; W, D = w / 2 + over, d / 2 + over
    rows = []
    for i in range(n + 1):
        x = -W + 2 * W * i / n; sag = -curve * math.sin(math.pi * i / n)
        rows.append([bm.verts.new((x, -D, 0)), bm.verts.new((x, 0, h + sag)), bm.verts.new((x, D, 0))])
    for i in range(n):
        a, b = rows[i], rows[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1])); bm.faces.new((a[1], b[1], b[2], a[2]))
    bm.faces.new((rows[0][0], rows[0][1], rows[0][2])); bm.faces.new((rows[-1][2], rows[-1][1], rows[-1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Roof', me); sc.collection.objects.link(o); o.location = loc; o.parent = parent; o.data.materials.append(m)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .14; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='s'); o.select_set(False)
    return o
wall, wall2, wall3, timber, stone, glass, door1, door2, door3, chim, roofR, roofB, roofP, roofG, thatch, leaf, flowerP, flowerY, soil, metal, rope, wood = (
    mat('VWall', '#fff0d6'), mat('VWall2', '#f2c9a0'), mat('VWall3', '#e8d9f5'), mat('VTimber', '#7a4a2e'), mat('VStone', '#b9b2c9'), mat('Glass', '#ffe08a'),
    mat('VDoor', '#7a4bd1'), mat('VDoor2', '#2fa38a'), mat('VDoor3', '#d9404f'), mat('VChimney', '#c97b52'), mat('VRoofRed', '#e2475b'), mat('VRoofBlue', '#4f86f7'),
    mat('VRoofPurple', '#9b6cf0'), mat('VRoofGreen', '#3fbf7f'), mat('VThatch', '#e0b45a'), mat('VLeaf', '#4fa35b'), mat('VFlowerP', '#ff9fd2'), mat('VFlowerY', '#ffd34f'),
    mat('VSoil', '#8a5a3c'), mat('VMetal', '#3a2f4a'), mat('VRope', '#e8d3a2'), mat('VWood', '#b07a4c'))
def window(p, x, z, y=-1.02, w=.42, h=.5, box=True, round_top=False):
    part(timber, p, (x, y - .02, z), (w + .12, .08, h + .12), bevel=.02)
    part(glass, p, (x, y - .05, z), (w, .04, h), name='Win')
    part(timber, p, (x, y - .08, z), (.04, .03, h), name='TinyMullion'); part(timber, p, (x, y - .08, z), (w, .03, .04), name='TinyMullion')
    if box:
        part(wood, p, (x, y - .16, z - h / 2 - .08), (w + .16, .2, .12), bevel=.015, name='WindowBox')
        for k in range(5): part(flowerP if k % 2 else flowerY, p, (x - w / 2 + k * w / 4, y - .18, z - h / 2 + .02), (.06, .06, .06), shape='sphere', v=8, name='TinyBloom')
def doorway(p, x, m, y=-1.02, w=.62, h=1.15):
    part(timber, p, (x, y - .02, h / 2), (w + .14, .1, h + .07), bevel=.02)
    part(m, p, (x, y - .06, h / 2 - .02), (w, .06, h), bevel=.02, name='Door')
    part(m, p, (x, y - .06, h), (w / 2, .06, w / 2), rot=(R(90), 0, 0), shape='cyl', v=24)
    part(mat('VKnob', '#f6c445'), p, (x + w * .3, y - .1, h * .45), (.04, .04, .04), shape='sphere', v=10, name='TinyKnob')
    part(stone, p, (x, y - .3, .04), (w + .3, .4, .08), bevel=.02, name='Step')
def chimney(p, x, y, z, h=1.1):
    part(chim, p, (x, y, z + h / 2), (.36, .36, h), bevel=.03)
    part(chim, p, (x, y, z + h + .04), (.46, .46, .1), bevel=.02)
    empty('Chimney', (x, y, z + h + .3), p)

# A: cosy cottage, thatched curved roof, timber frame
a = empty('Cottage_A')
part(stone, a, (0, 0, .12), (2.7, 2.2, .24), bevel=.04)
part(wall, a, (0, 0, 1.0), (2.5, 2.0, 1.6), bevel=.05)
for x in (-1.2, 1.2): part(timber, a, (x, -1.0, 1.0), (.12, .08, 1.62))
part(timber, a, (0, -1.0, 1.75), (2.5, .08, .1))
roof(thatch, a, (0, 0, 1.78), 2.5, 2.0, 1.25, over=.3, curve=.12)
doorway(a, -.35, door1); window(a, .7, 1.05)
chimney(a, .75, .45, 2.2)
# B: tall two-storey timber house with a blue roof and a balcony
b = empty('Cottage_B')
part(stone, b, (0, 0, .12), (2.3, 2.3, .24), bevel=.04)
part(wall, b, (0, 0, 1.55), (2.1, 2.1, 2.7), bevel=.05)
for x in (-1.0, 1.0): part(timber, b, (x, -1.05, 1.55), (.12, .08, 2.7))
for z in (1.45, 2.85): part(timber, b, (0, -1.05, z), (2.1, .08, .1))
for x in (-.55, .55): part(timber, b, (x, -1.06, 2.15), (.08, .06, 1.3), rot=(0, R(40 if x < 0 else -40), 0))
roof(roofB, b, (0, 0, 2.9), 2.1, 2.1, 1.6, over=.28, curve=.05)
doorway(b, 0, door2); window(b, -.55, 2.15, box=True); window(b, .55, 2.15, box=True)
part(wood, b, (0, -1.35, 1.5), (1.4, .55, .08), bevel=.02, name='Balcony')
for k in range(7): part(wood, b, (-.65 + k * .217, -1.58, 1.72), (.04, .04, .42), shape='cyl', v=6, name='TinyRail')
part(wood, b, (0, -1.58, 1.94), (1.42, .06, .06), bevel=.01)
chimney(b, -.6, .5, 3.4, .9)
# C: round tower cottage with purple cone roof and a pennant
c = empty('Cottage_C')
part(stone, c, (0, 0, .12), (1.35, 1.35, .24), shape='cyl', v=24)
part(wall3, c, (0, 0, 1.6), (1.15, 1.15, 3.0), shape='cyl', v=28)
part(timber, c, (0, 0, 3.1), (1.18, 1.18, .12), shape='cyl', v=28)
part(roofP, c, (0, 0, 3.95), (1.5, 1.5, 1.8), shape='cone', v=28)
doorway(c, 0, door3, y=-1.12); window(c, 0, 2.3, y=-1.13, w=.34, h=.48, box=False)
part(timber, c, (0, 0, 5.15), (.03, .03, .7), shape='cyl', v=6, name='TinyPole'); part(roofR, c, (.22, 0, 5.35), (.42, .03, .24), name='Pennant')
empty('Chimney', (0, 0, 5.4), c)
# D: long cottage-shop with green roof, awning and a sign
d = empty('Cottage_D')
part(stone, d, (0, 0, .12), (3.7, 2.2, .24), bevel=.04)
part(wall2, d, (0, 0, .95), (3.5, 2.0, 1.5), bevel=.05)
roof(roofG, d, (0, 0, 1.7), 3.5, 2.0, 1.15, over=.3, curve=.08)
doorway(d, -.9, door1); window(d, .2, 1.0, w=.5); window(d, 1.15, 1.0, w=.5)
for k in range(6):
    part(roofR if k % 2 else wall, d, (-1.25 + k * .5, -1.32, 1.62), (.5, .62, .05), rot=(R(-24), 0, 0), name='Awning')
part(wood, d, (0, -1.08, 2.0), (1.2, .08, .32), bevel=.02, name='SignBoard')
chimney(d, 1.2, .4, 2.0, .8)
# well
w = empty('Well')
part(stone, w, (0, 0, .42), (.8, .8, .84), shape='cyl', v=20)
part(stone, w, (0, 0, .86), (.9, .9, .08), shape='cyl', v=20)
part(mat('VWater', '#5fc5e0'), w, (0, 0, .8), (.68, .68, .04), shape='cyl', v=20)
for x in (-.7, .7): part(timber, w, (x, 0, 1.3), (.07, .07, 1.0), shape='cyl', v=8)
roof(roofR, w, (0, 0, 1.75), 1.4, 1.0, .55, over=.2)
part(wood, w, (0, 0, 1.55), (.05, .05, 1.4), rot=(0, R(90), 0), shape='cyl', v=8); part(wood, w, (.2, 0, 1.25), (.16, .16, .22), shape='cyl', v=10, name='Bucket')
# lantern post
l = empty('Lantern')
part(metal, l, (0, 0, .9), (.05, .05, 1.8), shape='cyl', v=8)
part(metal, l, (0, 0, .03), (.16, .16, .06), shape='cyl', v=12)
part(metal, l, (.18, 0, 1.75), (.36, .04, .04))
part(glass, l, (.32, 0, 1.52), (.13, .13, .2), shape='cyl', v=6, name='LanternGlass')
part(metal, l, (.32, 0, 1.66), (.17, .17, .1), shape='cone', v=6); part(metal, l, (.32, 0, 1.41), (.15, .15, .03), shape='cyl', v=6)
# washing line with our tees pegged on it
wl = empty('WashLine')
for x in (-1.6, 1.6): part(wood, wl, (x, 0, .85), (.06, .06, 1.7), shape='cyl', v=8)
part(rope, wl, (0, 0, 1.62), (.012, .012, 3.2), rot=(0, R(90), 0), shape='cyl', v=6, name='Line')
for k, col in enumerate(('#fff6e6', '#ff9fd2', '#2fe0c6', '#f6c445')):
    hd = empty('T', (-1.05 + k * .7, 0, 1.6), wl, rot=(0, 0, R(random.uniform(-6, 6)))); hd.scale = (.48, .48, .48)
    tee(hd, mat('Wash%d' % k, col), None, name='WashTee')
    part(wood, wl, (-1.05 + k * .7 - .12, -.03, 1.62), (.025, .04, .08), name='TinyPeg'); part(wood, wl, (-1.05 + k * .7 + .12, -.03, 1.62), (.025, .04, .08), name='TinyPeg')
# veggie garden patch
g = empty('Garden')
part(wood, g, (0, 0, .1), (2.2, 1.4, .2), bevel=.03)
part(soil, g, (0, 0, .21), (2.0, 1.2, .04))
for i in range(4):
    for j in range(3):
        x, y = -.75 + i * .5, -.38 + j * .38
        if (i + j) % 2: part(leaf, g, (x, y, .32), (.14, .14, .12), shape='sphere', v=10, name='Cabbage')
        else:
            part(leaf, g, (x, y, .34), (.03, .03, .22), shape='cyl', v=6, name='TinyStalk')
            part(mat('VChilli', '#ff3b30'), g, (x + .05, y, .36), (.035, .035, .08), shape='sphere', v=8, name='TinyChilli')
# hand cart
ct = empty('Cart')
part(wood, ct, (0, 0, .55), (1.2, .8, .4), bevel=.03)
for x in (-.65, .65): part(timber, ct, (0, x * .62, .32), (.3, .3, .06), rot=(R(90), 0, 0), shape='cyl', v=16, smooth=False)
part(wood, ct, (.9, 0, .55), (.8, .06, .06), rot=(0, R(-15), 0))
for k, col in enumerate((roofR, flowerY, door2)): part(col, ct, (-.3 + k * .3, 0, .82), (.13, .13, .13), shape='sphere', v=10, name='TinyApple')

if '--render' in sys.argv:
    for n, x, y in (('Cottage_A', -5, 0), ('Cottage_B', -1.6, 0), ('Cottage_C', 1.6, 0), ('Cottage_D', 5.4, 0), ('Well', -3, -3.6), ('Lantern', 0, -3.4), ('WashLine', 3, -3.4), ('Garden', -6, -3.6), ('Cart', 6.5, -3.4)):
        bpy.data.objects[n].location = (x, y, 0)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 30; cam.location = (0, -17, 5); cam.rotation_euler = (R(78), 0, 0)
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = bpy.data.objects.new('s', ld); sc.collection.objects.link(lo); lo.rotation_euler = (R(50), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 1100, 560
    sc.render.filepath = os.path.join(OUT, 'village2_preview.png'); bpy.ops.render.render(write_still=True); sys.exit(0)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'village2.glb'), export_format='GLB', export_yup=True)
print('exported village2')
