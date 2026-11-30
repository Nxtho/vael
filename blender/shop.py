"""Vael shop (the burrow interior), built on the Den shell.
Old docstring: Brody's Den: the inside of the gnome burrow, plus a set of village houses.
Den layout (Blender coords): round room radius 5 around the origin, the far wall is -Y
(three.js +Z); the camera stands near +Y looking toward -Y.
Clickable groups are empties named Hot_<Thing>."""
import bpy, bmesh, math, sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clothes_lib import tee, hoodie, pants, sock, hanger, Q
Q['step'] = .09; Q['seg'] = 2
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
R90 = math.pi / 2
R = math.radians
_m = {}
def reset():
    _m.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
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
def part(m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), shape='cube', name=None, smooth=None, **kw):
    if shape == 'cube': bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    elif shape == 'sphere': bpy.ops.mesh.primitive_uv_sphere_add(segments=kw.get('seg', 24), ring_count=kw.get('rings', 12), radius=1, location=(0, 0, 0))
    elif shape == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=kw.get('v', 24), radius=1, depth=1, location=(0, 0, 0))
    elif shape == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=kw.get('v', 20), radius1=1, radius2=kw.get('r2', 0), depth=1, location=(0, 0, 0))
    elif shape == 'torus': bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=kw.get('minor', .1), major_segments=kw.get('maj', 40), minor_segments=10, location=(0, 0, 0))
    o = act(); o.scale = scale; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if kw.get('bevel'):
        b = o.modifiers.new('b', 'BEVEL'); b.width = kw['bevel']; b.segments = 2
        bpy.ops.object.modifier_apply(modifier='b')
    o.location = loc; o.parent = parent; o.data.materials.append(m)
    if name: o.name = name
    sm = smooth if smooth is not None else shape in ('sphere', 'cyl', 'torus', 'cone')
    for p in o.data.polygons: p.use_smooth = sm
    return o
def flip(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
def prism(m, parent, loc, w, d, h, name='Roof'):
    """gable roof: ridge along Y"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (0, -d / 2, h), (-w / 2, d / 2, 0), (w / 2, d / 2, 0), (0, d / 2, h))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.parent = parent; o.data.materials.append(m); return o
def out(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_yup=True)
    print('exported', name)

# ======================= DEN =======================
sc = reset()
M_ = lambda n, c: mat(n, c)
plaster, wood, dark, floor, beam, stone, brass, teal, red, cream, green, leaf, chilli, glassm, purple, screen, gold, flame, panel = (
    M_('Plaster', '#f2d49a'), M_('Wood', '#b0703f'), M_('DarkWood', '#6e4430'), M_('Floor', '#a8673f'), M_('Beam', '#7a4a2e'),
    M_('Stone', '#c9b9a8'), M_('Brass', '#f6c445'), M_('Teal', '#2fe0c6'), M_('Red', '#d9404f'), M_('Cream', '#fff1d6'),
    M_('Green', '#2f8a5e'), M_('Leaf', '#4fa35b'), M_('Chilli', '#ff3b30'), M_('WindowGlass', '#ffd9a0'), M_('Purple', '#7a4bd1'),
    M_('Screen', '#2fe0c6'), M_('Gold', '#f6c445'), M_('Flame', '#ffd15c'), M_('Panel', '#8a5434'))
room = empty(sc, 'Den')
RAD, H, DR, DZ = 3.8, 2.5, 1.08, 1.08          # room radius, wall height, doorway radius, doorway centre height
def arch_top(x): return DZ + math.sqrt(max(0, DR * DR - x * x)) if abs(x) < DR else -1

def wall_ring(m, z0, z1, inset, name, segs=72):
    """inside-facing wall band, with the round doorway cut out of the far (-Y) side"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); r = RAD - inset
    for i in range(segs):
        a0, a1 = i / segs * 2 * math.pi, (i + 1) / segs * 2 * math.pi
        for sub in range(4):                                   # split each segment so the arch edge is smooth
            b0, b1 = a0 + (a1 - a0) * sub / 4, a0 + (a1 - a0) * (sub + 1) / 4
            x0, y0, x1, y1 = r * math.cos(b0), r * math.sin(b0), r * math.cos(b1), r * math.sin(b1)
            lo0, lo1 = z0, z0
            if y0 < 0 and y1 < 0 and abs(x0) < DR and abs(x1) < DR:
                t0, t1 = arch_top(x0), arch_top(x1); lo0, lo1 = max(z0, t0), max(z0, t1)
                if lo0 >= z1 and lo1 >= z1: continue
                lo0, lo1 = min(lo0, z1), min(lo1, z1)
            v = [bm.verts.new(p) for p in ((x0, y0, lo0), (x0, y0, z1), (x1, y1, z1), (x1, y1, lo1))]
            bm.faces.new(v)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = room; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

# floor: planks laid in a herringbone-ish zigzag, under everything
part(floor, room, (0, -1.4, -.05), (RAD * 2 + 1, RAD * 2 + 4, .1), name='DenFloor', smooth=False)
for i in range(-8, 9):
    part(dark, room, (i * .45, -.05, .002), (.02, 7.3, .004), name='TinyPlank')
wall_ring(plaster, 0, H, 0, 'DenWall')
wall_ring(panel, 0, 1.15, .04, 'DenWainscot')
wall_ring(dark, 1.15, 1.24, .07, 'DenTrim')
for k in range(36):                                            # vertical panel strips
    a = k / 36 * 2 * math.pi; x, y = (RAD - .07) * math.cos(a), (RAD - .07) * math.sin(a)
    if y < 0 and abs(x) < DR + .25: continue
    part(dark, room, (x, y, .58), (.035, .035, 1.15), name='TinyStrip')
# domed ceiling, ribs and posts
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=16, radius=1, location=(0, 0, 0)); dome = act()
bm = bmesh.new(); bm.from_mesh(dome.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS'); bm.to_mesh(dome.data); bm.free()
dome.scale = (RAD, RAD, 1.6); bpy.ops.object.transform_apply(scale=True); dome.location = (0, 0, H); dome.parent = room; dome.data.materials.append(plaster); dome.name = 'DenCeiling'; flip(dome)
for p in dome.data.polygons: p.use_smooth = True
for k in range(8):
    a = k * math.pi / 4 + math.pi / 8
    cu = bpy.data.curves.new('Rib', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(18)
    for j in range(19):
        if j == 0: r, z = RAD - .14, 0
        else:
            t = (j - 1) / 17 * R90; r = (RAD - .14) * math.cos(t); z = H + (1.6 - .14) * math.sin(t)
        sp.points[j].co = (r * math.cos(a), r * math.sin(a), z, 1)
    cu.bevel_depth = .11; cu.bevel_resolution = 1
    bo = bpy.data.objects.new('DenRib', cu); sc.collection.objects.link(bo); bo.parent = room
    bpy.ops.object.select_all(action='DESELECT'); bo.select_set(True); bpy.context.view_layer.objects.active = bo; bpy.ops.object.convert(target='MESH'); act().data.materials.append(beam)

# --- the round doorway and the glowing room beyond it ---
door = empty(sc, 'Hot_Counter', (0, -RAD + .02, 0), room)
part(wood, door, (0, 0, DZ), (DR + .1, DR + .1, DR + .1), rot=(R90, 0, 0), shape='torus', minor=.13, maj=56, name='DoorFrame')
part(dark, door, (0, -.15, .04), (2.3, .5, .08), name='DoorStep')
back = empty(sc, 'BackRoom', (0, -RAD - 1.6, 0), room)
bw, bd, bh = 3.4, 3.0, 2.4
for p, s_, nm in (((0, -bd / 2, bh / 2), (bw, .1, bh), 'BackWall'), ((-bw / 2, 0, bh / 2), (.1, bd, bh), 'BackSide'), ((bw / 2, 0, bh / 2), (.1, bd, bh), 'BackSide'),
                  ((0, 0, bh), (bw, bd, .1), 'BackCeil'), ((0, 0, -.04), (bw, bd + .6, .08), 'BackFloor')):
    part(plaster if 'Floor' not in nm else floor, back, p, s_, name='Den' + nm)
part(panel, back, (0, -bd / 2 + .08, .55), (bw - .1, .05, 1.1), name='DenBackPanel')
STACK = [M_('FoldA', '#fff6e6'), M_('FoldB', '#f6c445'), M_('FoldC', '#ff9fd2'), M_('FoldD', '#2fe0c6'), M_('FoldE', '#7a4bd1'), M_('FoldF', '#4f86f7')]
for z in (1.35, 1.85):                                       # shelves of folded tees behind the counter
    part(wood, back, (0, -bd / 2 + .2, z), (2.4, .34, .06), name='DenShelfB')
    for i in range(5):
        for k in range(3):
            part(STACK[(i + k + int(z)) % 6], back, (-.92 + i * .46, -bd / 2 + .2, z + .06 + k * .065), (.36, .26, .06), bevel=.02, name='TinyFold')
# the counter, with a till and a little bell
part(wood, back, (0, -.35, .5), (2.0, .7, 1.0), bevel=.04, name='Counter')
part(dark, back, (0, -.35, 1.02), (2.15, .8, .06), bevel=.02, name='CounterTop')
part(panel, back, (0, -.71, .5), (1.8, .04, .8), name='CounterPanel')
part(teal, back, (.55, -.3, 1.14), (.42, .34, .18), bevel=.04, name='Till')
part(dark, back, (.55, -.36, 1.34), (.34, .05, .24), rot=(math.radians(-20), 0, 0), bevel=.02, name='TillScreen')
part(gold, back, (-.6, -.45, 1.1), (.09, .09, .06), shape='sphere', name='Bell')
part(gold, back, (-.6, -.45, 1.07), (.12, .12, .02), shape='cyl', v=16, name='BellBase')
part(M_('Paper', '#fff6e6'), back, (-.1, -.42, 1.06), (.36, .26, .02), name='TinyBag')
part(M_('BagPurple', '#7a4bd1'), back, (-.1, -.42, 1.2), (.3, .16, .3), bevel=.02, name='ShopBag')
part(dark, back, (-.1, -.42, 1.4), (.12, .12, .12), rot=(R90, 0, 0), shape='torus', minor=.12, name='TinyBagHandle')
sign = part(M_('SignBoard', '#f3e2bf'), door, (0, .02, DZ + DR + .38), (1.3, .06, .36), bevel=.02, name='Sign_Checkout')
empty(sc, 'BackLight', (0, -.6, 1.9), back)

# --- fireplace on the left wall ---
def on_wall(name, deg, inset=.35):
    a = math.radians(deg); x, y = -(RAD - inset) * math.sin(a), -(RAD - inset) * math.cos(a)
    return empty(sc, name, (x, y, 0), room, rot=(0, 0, math.atan2(-x, y)))
fire = on_wall('Fireplace', 78, .4)
part(stone, fire, (0, 0, .9), (1.9, .55, 1.8), bevel=.08)
part(dark, fire, (0, -.08, .5), (.95, .6, .9))
part(M_('Soot', '#1e1210'), fire, (0, -.02, .95), (.48, .48, .3), rot=(R90, 0, 0), shape='cyl', v=24, name='FireArch')
part(stone, fire, (0, -.3, .95), (.54, .54, .54), rot=(R90, 0, 0), shape='torus', minor=.13, name='FireRing')
part(wood, fire, (0, -.35, 1.82), (2.2, .45, .13), bevel=.03)
part(stone, fire, (0, -.55, .06), (2.1, .6, .12), bevel=.03)
for x in (-.22, .05, .28): part(wood, fire, (x, -.42, .2), (.08, .08, .5), rot=(0, R90, .3 * x), shape='cyl', v=8, name='Log')
part(gold, fire, (-.7, -.42, 2.07), (.12, .12, .22), shape='cone', v=12, r2=.4, name='Trophy')
part(gold, fire, (-.7, -.42, 1.94), (.08, .08, .1), shape='cyl', v=12)
for x in (.45, .7):
    part(cream, fire, (x, -.42, 1.98), (.04, .04, .16), shape='cyl', v=8, name='TinyCandle'); part(flame, fire, (x, -.42, 2.1), (.03, .03, .055), shape='sphere', name='TinyFlame')
empty(sc, 'FireSpot', (0, -.42, .35), fire)

# --- round window with spokes and a chilli plant (left, nearer the doorway) ---
win = on_wall('Window', 34, .12)
part(glassm, win, (0, .02, 1.65), (.62, .62, .04), rot=(R90, 0, 0), shape='cyl', v=40, name='DenWindow')
part(wood, win, (0, -.02, 1.65), (.66, .66, .66), rot=(R90, 0, 0), shape='torus', minor=.11, name='WindowFrame')
for k in range(6):
    part(dark, win, (0, -.03, 1.65), (.025, .025, 1.24), rot=(0, k * math.pi / 6, 0), shape='cyl', v=6, name='TinySpoke')
part(wood, win, (0, -.25, .95), (1.25, .5, .08), bevel=.02)
part(M_('Pot', '#d9774f'), win, (0, -.3, 1.15), (.2, .2, .3), shape='cone', v=16, r2=.75)
part(leaf, win, (0, -.3, 1.48), (.28, .28, .26), shape='sphere')
for k in range(6):
    a = k * 1.05; part(chilli, win, (math.cos(a) * .2, -.3 + math.sin(a) * .2, 1.36 + (k % 2) * .12), (.035, .035, .12), rot=(.4 * math.sin(a), .4 * math.cos(a), 0), shape='sphere', name='Chilli')


# ---- helpers for displays ----
G = {k: M_('Disp' + k, c) for k, c in (('Cream', '#fff6e6'), ('Butter', '#f6c445'), ('Pink', '#ff9fd2'), ('Teal', '#2fe0c6'), ('Purple', '#7a4bd1'),
                                         ('Blue', '#4f86f7'), ('Green', '#3fbf7f'), ('Orange', '#f2803a'), ('Ink', '#3a2a55'))}
PR = M_('Print', '#ffffff'); metal = M_('Metal', '#c9ccd6'); SB = M_('SignBoard', '#f3e2bf')
def holder(parent, loc, rot=(0, 0, 0), s=.5):
    e = empty(sc, 'Disp', loc, parent, rot); e.scale = (s, s, s); return e
def signboard(parent, name, loc, w=1.0):
    part(dark, parent, (loc[0], loc[1] + .02, loc[2]), (w + .08, .05, .34), bevel=.015)
    o = part(SB, parent, loc, (w, .06, .26), bevel=.01, name=name); return o

# --- shirt wall: pegboard with framed tees (right, near the doorway) ---
sh = on_wall('Hot_Shirts', -36, .2)
part(panel, sh, (0, .12, 1.3), (1.9, .06, 2.1), bevel=.02)
for x in (-.88, .88): part(dark, sh, (x, .08, 1.3), (.08, .08, 2.15))
for k, (x, z, c) in enumerate(((-.44, 1.72, 'Cream'), (.44, 1.72, 'Butter'), (-.44, .92, 'Pink'), (.44, .92, 'Teal'))):
    part(wood, sh, (x, .07, z), (.78, .04, .7), bevel=.01)
    part(dark, sh, (x, .06, z + .28), (.02, .02, .08), shape='cyl', v=6, name='TinyPeg')
    tee(holder(sh, (x, .0, z + .27), s=.52), G[c], PR, name='DispTee', trim=G['Ink'] if c == 'Cream' else None)
signboard(sh, 'Sign_Tees', (0, .02, 2.52), 1.0)
# low table of folded tees in front of it
for i in range(3):
    for k in range(4 - i):
        part([G['Cream'], G['Butter'], G['Pink'], G['Teal']][(i + k) % 4], sh, (-.5 + i * .5, -.55, .55 + k * .075), (.4, .3, .07), bevel=.02, name='TinyFold')
part(wood, sh, (0, -.55, .45), (1.6, .5, .08), bevel=.02); [part(dark, sh, (x, -.55, .22), (.05, .05, .44), shape='cyl', v=8, name='TinyLeg') for x in (-.7, .7)]

# --- hoodie rack (right wall) ---
hr = on_wall('Hot_Hoodies', -82, .8)
for x in (-.9, .9):
    part(dark, hr, (x, 0, .95), (.05, .05, 1.9), shape='cyl', v=10)
    part(dark, hr, (x, 0, .03), (.06, .5, .06), bevel=.01)
part(metal, hr, (0, 0, 1.9), (.03, .03, 1.86), rot=(0, R90, 0), shape='cyl', v=10, name='Rail')
for k, c in enumerate(('Purple', 'Pink', 'Teal', 'Butter')):
    x = -.66 + k * .44; hd = holder(hr, (x, -.02 - k * .02, 1.78), (0, 0, math.radians(-6 + k * 4)), .48)
    hanger(hd, wood, metal); hoodie(empty(sc, 'H', (0, 0, -.2), hd), G[c], PR, pocket_mat=G['Ink'] if c != 'Purple' else G['Pink'])
signboard(hr, 'Sign_Hoodies', (0, .0, 2.25), 1.1)

# --- pants on a wall rail (left, near the camera) ---
pr = on_wall('Hot_Pants', 128, .25)
part(wood, pr, (0, .05, 1.95), (1.7, .06, .12), bevel=.02)
part(metal, pr, (0, -.08, 1.86), (.025, .025, 1.6), rot=(0, R90, 0), shape='cyl', v=10, name='Rail')
for x in (-.7, .7): part(metal, pr, (x, -.02, 1.9), (.02, .02, .14), rot=(R90, 0, 0), shape='cyl', v=8, name='TinyBracket')
for k, c in enumerate(('Blue', 'Green', 'Cream')):
    pd = holder(pr, (-.5 + k * .5, -.1, 1.74), s=.42)
    hanger(pd, wood, metal); pants(empty(sc, 'P', (0, 0, -.12), pd), G[c], trim=G['Ink'])
signboard(pr, 'Sign_Pants', (0, .02, 2.3), .9)
part(wood, pr, (0, -.25, .35), (1.2, .45, .7), bevel=.04, name='Bench')
for k, c in enumerate(('Blue', 'Green')):
    part(G[c], pr, (-.25 + k * .5, -.25, .76 + k * .02), (.42, .32, .08), bevel=.02, name='TinyFold')

# --- sock crate and a little washing line of socks (right, near the camera) ---
so = on_wall('Hot_Socks', -130, .6)
part(wood, so, (0, -.05, .32), (.9, .6, .64), bevel=.03, name='Crate')
for x in (-.42, .42): part(dark, so, (x, -.36, .32), (.06, .03, .62))
random.seed(9)
for k in range(9):
    c = random.choice(['Butter', 'Pink', 'Teal', 'Purple', 'Orange', 'Green'])
    part(G[c], so, (random.uniform(-.32, .32), random.uniform(-.25, .15), .66 + random.uniform(0, .08)), (.11, .11, .09), rot=(R90, 0, random.uniform(0, 3)), shape='cyl', v=14, name='SockRoll')
for x in (-.75, .75): part(dark, so, (x, .05, 1.2), (.04, .04, 2.4), shape='cyl', v=8)
part(M_('Rope', '#e8d3a2'), so, (0, .05, 2.25), (.012, .012, 1.5), rot=(0, R90, 0), shape='cyl', v=6, name='Line')
for k, c in enumerate(('Butter', 'Pink', 'Teal', 'Orange')):
    sd = holder(so, (-.5 + k * .34, .02, 2.24), (0, 0, math.radians(-4 + k * 3)), .55)
    sock(sd, G[c], G['Ink'] if k % 2 else G['Cream'])
    part(wood, so, (-.5 + k * .34, .0, 2.26), (.03, .04, .09), bevel=.008, name='TinyPeg')
signboard(so, 'Sign_Socks', (0, .02, 2.6), .8)

# --- rug, a round display table with folded stacks, hanging lantern ---
part(M_('RugEdge', '#f2c45a'), room, (0, -.9, .012), (3.1, 2.1, .02), name='Rug')
part(green, room, (0, -.9, .022), (2.6, 1.6, .02), name='RugMid')
for i in range(-3, 4):
    for j in range(-1, 2):
        part([red, gold, teal][(i + j) % 3], room, (i * .34, -.9 + j * .42, .035), (.09, .09, .012), rot=(0, 0, math.pi / 4), name='TinyMotif')
lan = empty(sc, 'DenLantern', (0, -.5, H + .55), room)
part(dark, lan, (0, 0, .5), (.015, .015, 1.0), shape='cyl', v=8, name='TinyChain')
part(glassm, lan, (0, 0, -.1), (.22, .22, .3), shape='cyl', v=8, name='LanternGlass')
part(dark, lan, (0, 0, .12), (.28, .28, .16), shape='cone', v=8); part(dark, lan, (0, 0, -.28), (.25, .25, .06), shape='cyl', v=8)
# a full-length oval mirror by the window, for trying things on
mi = on_wall('Mirror', 56, .22)
fr = part(wood, mi, (0, 0, 1.05), (1, 1, 1), rot=(R90, 0, 0), shape='torus', minor=.07, maj=48, name='MirrorFrame'); fr.scale = (.45, 1, .85)
gl = part(M_('MirrorGlass', '#bfe3f2'), mi, (0, .015, 1.05), (1, 1, 1), rot=(R90, 0, 0), shape='cyl', v=48, name='MirrorGlass'); gl.scale = (.43, .02, .83)
for k, (x, z, w) in enumerate(((-.12, 1.25, .05), (-.02, 1.22, .025))):
    st = part(M_('MirrorShine', '#ffffff'), mi, (x, -.01, z), (w, .005, .5), rot=(0, R(-28), 0), name='MirrorShine')
part(dark, mi, (0, .02, .12), (.5, .3, .08), bevel=.02)
# fairy lights strung round the top of the walls
segs = 40
for k in range(segs):
    a = k / segs * 2 * math.pi; x, y = (RAD - .12) * math.cos(a), (RAD - .12) * math.sin(a)
    if y < 0 and abs(x) < DR + .3: continue
    z = 2.3 - .12 * abs(math.sin(k * math.pi / 2))
    part(M_('FairyBulb', '#ffd98a'), room, (x, y, z), (.045, .045, .06), shape='sphere', name='FairyBulb')
    part(dark, room, (x, y, z + .05), (.012, .012, .1), shape='cyl', v=6, name='TinyWire')
# price tags on the shirt wall
for (x, z) in ((-.44, 1.72), (.44, 1.72), (-.44, .92), (.44, .92)):
    part(cream, sh, (x + .26, -.02, z - .2), (.12, .015, .08), rot=(0, R(12), 0), bevel=.005, name='PriceTag')
    part(M_('Rope', '#e8d3a2'), sh, (x + .2, -.02, z - .1), (.005, .005, .14), rot=(0, R(30), 0), shape='cyl', v=4, name='TinyString')
# a sleeping cat curled up on the pants bench
cat = empty(sc, 'Cat', (.35, -.3, .72), pr)
catM = M_('CatFur', '#f2a65a'); catD = M_('CatStripe', '#c97b38')
part(catM, cat, (0, 0, .09), (.24, .18, .1), shape='sphere', v=20)
part(catM, cat, (-.2, -.02, .11), (.1, .1, .09), shape='sphere', v=16, name='CatHead')
for sx in (-1, 1): part(catM, cat, (-.23, sx * .05, .19), (.035, .03, .05), shape='cone', v=8, name='CatEar')
part(catM, cat, (.1, .17, .05), (.2, .035, .035), rot=(0, 0, R(30)), shape='sphere', v=12, name='CatTail')
for k in range(3): part(catD, cat, (-.02 + k * .09, 0, .18), (.025, .16, .015), shape='sphere', v=10, name='TinyStripe')
for sx in (-1, 1): part(dark, cat, (-.29, sx * .035, .12), (.008, .02, .004), shape='sphere', v=8, name='TinyEye')
# potted plant by the doorway and a little OPEN board
pl = empty(sc, 'Plant', (-1.35, -RAD + .7, 0), room)
part(M_('Pot', '#d9774f'), pl, (0, 0, .22), (.22, .22, .44), shape='cone', v=16, r2=.75)
for k in range(7):
    a = k * .9; part(leaf, pl, (math.cos(a) * .12, math.sin(a) * .12, .62 + (k % 3) * .1), (.09, .05, .22), rot=(math.cos(a) * .5, math.sin(a) * .5, a), shape='sphere', v=10, name='Leaf')
ob = empty(sc, 'OpenBoard', (1.3, -RAD + .75, 0), room, rot=(0, 0, R(-20)))
for sx in (-1, 1): part(wood, ob, (sx * .22, 0, .4), (.04, .04, .9), rot=(R(sx * 8), 0, 0), shape='cyl', v=6)
part(M_('Chalk', '#2b2a35'), ob, (0, -.04, .6), (.5, .04, .42), bevel=.01, name='Sign_Open')
part(wood, ob, (0, -.02, .6), (.56, .03, .48), bevel=.01)

if '--render' in sys.argv:
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 18; cam.location = (0, 2.9, 1.55); cam.rotation_euler = (math.radians(88), 0, math.radians(180))
    for p, e in (((0, -.5, 2.6), 300), ((0, 1.5, 2), 150), ((0, -5, 2), 200)):
        ld = bpy.data.lights.new('l', 'POINT'); ld.energy = e; ld.color = (1, .85, .65); lo = bpy.data.objects.new('l', ld); sc.collection.objects.link(lo); lo.location = p
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.4, .3, .25)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.render.filepath = os.path.join(OUT, 'shop_preview.png'); bpy.ops.render.render(write_still=True); sys.exit(0)
out('shop')
