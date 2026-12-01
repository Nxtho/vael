"""Big storybook shop sign for the top of the burrow hill. Front faces -Y (three.js +Z).
Board face centre: (0, -0.12, 2.2) Blender = (0, 2.2, 0.12) three.js; face is 5.0 x 1.45. JS paints the lettering.
Lantern glass uses material 'SignGlass' so JS can light it at night."""
import bpy, bmesh, math, sys, os, random
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; R = math.radians; random.seed(11)
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
_m = {}
def mat(n, c):
    if n in _m: return _m[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(c), 1); _m[n] = m; return m
def part(m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), shape='cube', bevel=0, v=16, r2=0, minor=.1, name=None):
    if shape == 'cube': bpy.ops.mesh.primitive_cube_add(size=1)
    elif shape == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=1, depth=1)
    elif shape == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=1, radius2=r2, depth=1)
    elif shape == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=v, ring_count=max(6, v // 2), radius=1)
    elif shape == 'torus': bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=minor, major_segments=v, minor_segments=8)
    o = bpy.context.active_object; o.scale = scale; o.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; bpy.ops.object.modifier_apply(modifier='b')
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = shape in ('cyl', 'sphere', 'torus', 'cone')
    if name: o.name = name
    return o
def slab(m, parent, w, h, d, loc, round_=.35, name='Board'):
    """rounded-corner plank in the XZ plane, thickness along Y"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); pts = []
    for cx, cz, a0 in ((w / 2 - round_, h / 2 - round_, 0), (-w / 2 + round_, h / 2 - round_, 90), (-w / 2 + round_, -h / 2 + round_, 180), (w / 2 - round_, -h / 2 + round_, 270)):
        for k in range(7):
            a = R(a0 + k * 15); pts.append((cx + math.cos(a) * round_, cz + math.sin(a) * round_))
    f = bm.faces.new([bm.verts.new((x, -d / 2, z)) for x, z in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, d, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc; o.parent = parent; o.data.materials.append(m)
    b = o.modifiers.new('b', 'BEVEL'); b.width = .04; b.segments = 2; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='b'); o.select_set(False)
    return o

wood, woodD, face, gold, rope, metal, glass, leaf, red, cream, flowerP, flowerY = (
    mat('SgWood', '#9a6238'), mat('SgWoodDark', '#5e3a24'), mat('SgFace', '#fff0d6'), mat('SgGold', '#f6c445'), mat('SgRope', '#e8d3a2'),
    mat('SgMetal', '#3a2f4a'), mat('SignGlass', '#ffd27a'), mat('SgLeaf', '#4fa35b'), mat('SgRed', '#e2475b'), mat('SgCream', '#fbf7ee'), mat('SgFlowerP', '#ff9fd2'), mat('SgFlowerY', '#ffd34f'))
root = bpy.data.objects.new('ShopSign', None); sc.collection.objects.link(root)
BW, BH, BZ = 5.6, 1.9, 2.2
# chunky log posts with a slight lean and knots
for s in (-1, 1):
    x = s * (BW / 2 - .45)
    part(woodD, root, (x, .05, 1.55), (.17, .17, 3.1), rot=(0, R(s * 2.5), 0), shape='cyl', v=12, name='Post')
    part(woodD, root, (x - s * .02, .05, 3.13), (.2, .2, .08), shape='cyl', v=12)
    part(red, root, (x - s * .03, .05, 3.33), (.23, .23, .3), shape='cone', r2=.0, v=14, name='PostCap')
    part(cream, root, (x - s * .03 + .1, -.05, 3.3), (.035, .035, .035), shape='sphere', v=8, name='TinyDot')
# board: dark frame, cream face, gold trim line
slab(woodD, root, BW, BH, .22, (0, .02, BZ), .42, 'BoardBack')
slab(wood, root, BW - .2, BH - .2, .12, (0, -.1, BZ), .34, 'BoardFrame')
slab(face, root, BW - .5, BH - .45, .06, (0, -.17, BZ), .24, 'BoardFace')
# rope lashings where the board meets the posts
for s in (-1, 1):
    x = s * (BW / 2 - .45)
    for dz in (.55, -.55):
        part(rope, root, (x, .02, BZ + dz), (.22, .22, .22), rot=(0, 0, 0), shape='torus', minor=.18, v=16, name='TinyRope')
# little gable "roof" plank over the board, storybook style
for s in (-1, 1):
    part(red, root, (s * 1.45, .02, BZ + BH / 2 + .32), (3.15, .5, .12), rot=(0, R(-s * 8), 0), bevel=.04, name='SignRoof')
part(gold, root, (0, -.1, BZ + BH / 2 + .55), (.16, .16, .16), shape='sphere', v=12, name='RoofKnob')
# hanging lanterns at both ends
for s in (-1, 1):
    x = s * (BW / 2 + .15)
    part(metal, root, (x - s * .2, 0, BZ + .75), (.4, .05, .05), bevel=.015, name='TinyArm')
    part(metal, root, (x, 0, BZ + .55), (.012, .012, .35), shape='cyl', v=6, name='TinyChain')
    part(metal, root, (x, 0, BZ + .34), (.14, .14, .06), shape='cyl', v=8, name='LanternTop')
    part(glass, root, (x, 0, BZ + .18), (.11, .11, .26), shape='cyl', v=8, name='LanternGlass')
    part(metal, root, (x, 0, BZ + .03), (.14, .14, .05), shape='cyl', v=8, name='LanternBase')
# bunting between the posts under the board
for k in range(10):
    x = -BW / 2 + .6 + (BW - 1.2) * (k + .5) / 10; sag = -math.sin(math.pi * (k + .5) / 10) * .22
    me = bpy.data.meshes.new('flag'); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((-.13, 0, 0), (.13, 0, 0), (0, 0, -.26))]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Flag', me); sc.collection.objects.link(o); o.parent = root; o.location = (x, -.06, BZ - BH / 2 - .12 + sag)
    o.data.materials.append([red, mat('SgFlagY', '#f6c445'), mat('SgFlagT', '#2fe0c6'), mat('SgFlagP', '#9b6cf0')][k % 4])
    sm = o.modifiers.new('s', 'SOLIDIFY'); sm.thickness = .02; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='s'); o.select_set(False)
# flowers and tufts round the post feet
for s in (-1, 1):
    bx = s * (BW / 2 - .45)
    for k in range(6):
        a = k / 6 * 6.28 + random.uniform(-.3, .3); r = random.uniform(.25, .5)
        part(leaf, root, (bx + math.cos(a) * r, math.sin(a) * r, .12), (.14, .14, .16), shape='sphere', v=8, name='Bush')
        part([flowerP, flowerY, cream][k % 3], root, (bx + math.cos(a) * r, math.sin(a) * r - .05, .27), (.05, .05, .05), shape='sphere', v=8, name='TinyBloom')

bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'shopsign.glb'), export_format='GLB', export_apply=True, export_yup=True)
print('ok')
