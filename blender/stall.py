"""Vael market stall for the valley: striped awning, counter with folded tees and a sock basket,
a back rail and a freestanding clothes rack. Front faces -Y (three.js +Z).
Empties: Hang_* (hook points for clothes, JS hangs real garments there), Sign_Front, Sign_Chalk (JS adds text)."""
import bpy, bmesh, math, sys, os, random
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; R = math.radians; random.seed(7)
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_m = {}
def mat(n, c):
    if n in _m: return _m[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(c), 1); _m[n] = m; return m
def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; e.parent = parent; return e
def part(m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), shape='cube', bevel=0, v=16, r2=0, minor=.1, name=None):
    if shape == 'cube': bpy.ops.mesh.primitive_cube_add(size=1)
    elif shape == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=1, depth=1)
    elif shape == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=1, radius2=r2, depth=1)
    elif shape == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=v, ring_count=max(6, v // 2), radius=1)
    elif shape == 'torus': bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=minor, major_segments=v, minor_segments=8)
    o = bpy.context.active_object; o.scale = scale; o.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; bpy.ops.object.modifier_apply(modifier='b')
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = shape in ('cyl', 'sphere', 'torus', 'cone')
    if name: o.name = name
    return o
wood, woodD, woodL, paint, red, cream, chalk, metal, basket, leaf, pot, flowerP, flowerY, rope = (
    mat('StWood', '#b07a4c'), mat('StWoodDark', '#7a4a2e'), mat('StWoodLight', '#e0b47e'), mat('StPaint', '#2fa38a'), mat('StRed', '#e2475b'), mat('StCream', '#fff0d6'),
    mat('StChalk', '#2f4a3a'), mat('StMetal', '#3a2f4a'), mat('StBasket', '#d49a4a'), mat('StLeaf', '#4fa35b'), mat('StPot', '#c97b52'), mat('StFlowerP', '#ff9fd2'), mat('StFlowerY', '#ffd34f'), mat('StRope', '#e8d3a2'))
FOLD = [mat('FoldCream', '#fff6e6'), mat('FoldButter', '#f6c445'), mat('FoldTeal', '#2fe0c6'), mat('FoldPink', '#ff9fd2'), mat('FoldPurple', '#7a4bd1'), mat('FoldBlue', '#4f86f7'), mat('FoldInk', '#3a2a55')]

root = empty('Stall')
W, D, H = 2.4, .8, .86
# counter: box, top slab, painted front panel with trim
part(wood, root, (0, 0, H / 2), (W, D, H), bevel=.03)
part(woodD, root, (0, -.02, H + .04), (W + .16, D + .16, .08), bevel=.025)
part(paint, root, (0, -D / 2 - .012, H / 2 + .02), (W - .22, .03, H - .26), bevel=.012)
for x in (-W / 2 + .06, W / 2 - .06): part(woodD, root, (x, -D / 2 - .03, H / 2), (.1, .06, H), bevel=.015)
part(cream, root, (0, -D / 2 - .035, H * .62), (1.5, .02, .3), bevel=.02, name='SignPlank')
empty('Sign_Front', (0, -D / 2 - .05, H * .62), root, (R(90), 0, 0))
# posts
PZ = 2.15
for x in (-W / 2 - .02, W / 2 + .02):
    for y, h in ((-D / 2 - .04, PZ - .18), (D / 2 + .02, PZ)):
        part(woodD, root, (x, y, h / 2), (.055, .055, h), shape='cyl', v=10)
# striped awning: slopes from back top to the front, with a scalloped edge
AW, y0, y1, z0, z1, n = W + .5, D / 2 + .1, -D / 2 - .55, PZ + .08, PZ - .32, 10
for i in range(n):
    x = -AW / 2 + AW * (i + .5) / n
    me = bpy.data.meshes.new('aw'); bm = bmesh.new(); w = AW / n / 2
    vs = [bm.verts.new(v) for v in ((x - w, y0, z0), (x + w, y0, z0), (x + w, y1, z1), (x - w, y1, z1))]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Awning', me); sc.collection.objects.link(o); o.parent = root; o.data.materials.append(red if i % 2 == 0 else cream)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .05; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='s'); o.select_set(False)
    # scallop
    part(red if i % 2 == 0 else cream, root, (x, y1 - .01, z1 - .02), (w * .98, .025, w * .9), rot=(R(90), 0, 0), shape='cyl', v=16, name='Scallop')
part(woodD, root, (0, y1 + .02, z1 + .02), (AW + .06, .06, .06), bevel=.015)
part(woodD, root, (0, y0, z0 + .02), (AW + .06, .08, .08), bevel=.015)
# back rail with hangers
RZ = 1.86
part(woodD, root, (0, D / 2 - .05, RZ), (.035, .035, W + .04), rot=(0, R(90), 0), shape='cyl', v=10)
def hanger(parent, x, y, z, name):
    part(metal, parent, (x, y, z + .045), (.035, .035, .035), shape='torus', minor=.22, v=12, rot=(R(90), 0, 0), name='TinyHook')
    part(woodL, parent, (x, y, z - .02), (.32, .025, .025), bevel=.008, name='TinyHangerBar')
    empty(name, (x, y, z - .02), parent)
for k, x in enumerate((-.72, 0, .72)): hanger(root, x, D / 2 - .05, RZ - .03, f'Hang_B{k}')
# folded stacks on the counter
top = H + .08
stacks = [(-.82, -.12, [0, 1, 3]), (-.42, -.16, [2, 4]), (.5, -.14, [6, 0, 1, 2])]
for sx, sy, cols in stacks:
    for j, c in enumerate(cols):
        part(FOLD[c], root, (sx + random.uniform(-.015, .015), sy, top + .045 + j * .075), (.34, .26, .07), rot=(0, 0, random.uniform(-.05, .05)), bevel=.025, name='Folded')
# sock basket
bx, by = .05, -.1
part(basket, root, (bx, by, top + .07), (.2, .2, .14), shape='cyl', v=18, name='Basket')
part(woodD, root, (bx, by, top + .14), (.205, .205, .025), shape='torus', minor=.12, v=18)
for k in range(7):
    a = k / 7 * 6.28; r = .1 if k else 0
    part(FOLD[[1, 3, 5, 2, 0, 1, 3][k]], root, (bx + math.cos(a) * r, by + math.sin(a) * r, top + .17), (.065, .065, .055), shape='sphere', v=10, name='SockRoll')
# price tag on a stick
part(woodD, root, (.82, -.3, top + .12), (.012, .012, .2), shape='cyl', v=6, name='TinyStick')
part(cream, root, (.82, -.31, top + .25), (.16, .015, .1), bevel=.01, name='PriceTag')
# bunting across the front
for k in range(9):
    x = -W / 2 + W * (k + .5) / 9; sag = -math.sin(math.pi * (k + .5) / 9) * .12
    me = bpy.data.meshes.new('flag'); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((-.09, 0, 0), (.09, 0, 0), (0, 0, -.17))]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Flag', me); sc.collection.objects.link(o); o.parent = root; o.location = (x, -D / 2 - .06, PZ - .3 + sag)
    o.data.materials.append([red, mat('StFlagY', '#f6c445'), mat('StFlagT', '#2fe0c6')][k % 3])
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .015; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='s'); o.select_set(False)
# clothes rack beside the stall
rack = empty('Rack', (W / 2 + 1.05, -.15, 0), root)
RL, RH = 1.75, 1.62
for x in (-RL / 2, RL / 2):
    part(woodD, rack, (x, 0, RH / 2), (.04, .04, RH), shape='cyl', v=10)
    part(woodD, rack, (x, 0, .03), (.06, .42, .06), bevel=.02)
part(woodD, rack, (0, 0, RH), (.032, .032, RL + .12), rot=(0, R(90), 0), shape='cyl', v=10)
for k, x in enumerate((-.56, 0, .56)): hanger(rack, x, 0, RH - .03, f'Hang_R{k}')
# chalkboard A-frame
cb = empty('Chalk', (-W / 2 - .7, -.55, 0), root, (0, 0, R(18)))
for s in (1, -1):
    part(woodD, cb, (0, s * .17, .48), (.62, .05, .96), rot=(R(-s * 12), 0, 0), bevel=.02)
part(chalk, cb, (0, -.205, .5), (.52, .02, .78), rot=(R(12), 0, 0), bevel=.01)
empty('Sign_Chalk', (0, -.222, .5), cb, (R(90 - 12), 0, 0))
# potted plant
pt = empty('Plant', (W / 2 + .1, -.75, 0), root)
part(pot, pt, (0, 0, .15), (.16, .16, .3), shape='cone', r2=.2 / .16 * .16, v=14)
for k in range(5):
    a = k / 5 * 6.28; part(leaf, pt, (math.cos(a) * .08, math.sin(a) * .08, .38), (.12, .12, .16), shape='sphere', v=10, name='Bush')
for k in range(4): part([flowerP, flowerY][k % 2], pt, (math.cos(k * 1.7) * .1, math.sin(k * 1.7) * .1, .5), (.04, .04, .04), shape='sphere', v=8, name='TinyBloom')

bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'stall.glb'), export_format='GLB', export_apply=True, export_yup=True)
print('ok')
