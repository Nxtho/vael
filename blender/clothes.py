"""Product kit for the product view: Item_Tee, Item_Hoodie, Item_Pants, Item_Socks, each on its own at the origin.
Garment materials start with 'Garment' (recoloured in code); prints use 'Print' (canvas texture in code)."""
import bpy, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clothes_lib import tee, hoodie, pants, sock
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = math.radians
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
def empty(name):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); return e
G = {k: mat('Garment' + k, c) for k, c in (('Tee', '#fff6e6'), ('Hoodie', '#7a4bd1'), ('Pants', '#4f86f7'), ('Socks', '#f6c445'))}
trim = mat('Trim', '#2b1d3a'); prt = mat('Print', '#ffffff')
t = empty('Item_Tee'); tee(t, G['Tee'], prt, trim=mat('GarmentTeeTrim', '#e9dcc4'))
h = empty('Item_Hoodie'); hoodie(h, G['Hoodie'], prt, pocket_mat=mat('GarmentHoodieTrim', '#6a3fc0'))
p = empty('Item_Pants'); pants(p, G['Pants'], trim=mat('GarmentPantsTrim', '#3f6fd8'))
s = empty('Item_Socks')
for sx in (-1, 1):
    k = empty('SockOne'); k.parent = s; k.location = (sx * .2 - .08, sx * .03, sx * -.05); k.rotation_euler = (0, 0, R(sx * 6))
    sock(k, G['Socks'], trim)


# display stand: base, post, cross bar and a hanger; bar top at z = 0 (items hang from the origin), floor at z = -1.75
import bmesh
wood = mat('StandWood', '#b0703f'); dark = mat('StandDark', '#6e4430'); metal = mat('StandMetal', '#c9ccd6')
st = empty('Stand')
def prim(op, m, loc, scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    op(location=(0, 0, 0), **kw); o = bpy.context.active_object; o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); o.location = loc; o.parent = st; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o
prim(bpy.ops.mesh.primitive_cylinder_add, dark, (0, .25, -1.72), vertices=32, radius=.42, depth=.08)
prim(bpy.ops.mesh.primitive_cylinder_add, wood, (0, .25, -1.66), vertices=32, radius=.34, depth=.06)
prim(bpy.ops.mesh.primitive_cylinder_add, wood, (0, .25, -.8), vertices=16, radius=.035, depth=1.8)
prim(bpy.ops.mesh.primitive_cylinder_add, wood, (0, .25, .12), (1, 1, 1), (0, R(90), 0), vertices=16, radius=.03, depth=1.2)
for sx in (-1, 1): prim(bpy.ops.mesh.primitive_uv_sphere_add, dark, (sx * .62, .25, .12), (.05, .05, .05), segments=12, ring_count=8, radius=1)
prim(bpy.ops.mesh.primitive_torus_add, metal, (0, .12, .14), (1, 1, 1), (R(90), 0, 0), major_radius=.05, minor_radius=.009)
prim(bpy.ops.mesh.primitive_cylinder_add, metal, (0, .06, .06), (1, 1, 1), (0, 0, 0), vertices=8, radius=.008, depth=.1)

if '--render' in sys.argv:
    for i, o in enumerate((t, h, p, s)): o.location = (i * 1.7 - 2.5, 0, 0)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.type = 'ORTHO'; cd.ortho_scale = 7.2; cam.location = (0, -8, -.55); cam.rotation_euler = (R(90), 0, 0)
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = bpy.data.objects.new('s', ld); sc.collection.objects.link(lo); lo.rotation_euler = (R(60), R(-20), R(20))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 960, 420
    sc.render.filepath = os.path.join(OUT, 'clothes_preview.png'); bpy.ops.render.render(write_still=True); sys.exit(0)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'clothes.glb'), export_format='GLB', export_yup=True)
print('exported clothes')
