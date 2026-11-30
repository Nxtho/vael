"""Brody's Den: the inside of the gnome burrow, plus a set of village houses.
Den layout (Blender coords): round room radius 5 around the origin, the far wall is -Y
(three.js +Z); the camera stands near +Y looking toward -Y.
Clickable groups are empties named Hot_<Thing>."""
import bpy, bmesh, math, sys, os
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
R90 = math.pi / 2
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
door = empty(sc, 'Hot_Door', (0, -RAD + .02, 0), room)
part(wood, door, (0, 0, DZ), (DR + .1, DR + .1, DR + .1), rot=(R90, 0, 0), shape='torus', minor=.13, maj=56, name='DoorFrame')
part(dark, door, (0, -.15, .04), (2.3, .5, .08), name='DoorStep')
back = empty(sc, 'BackRoom', (0, -RAD - 1.6, 0), room)
bw, bd, bh = 3.4, 3.0, 2.4
for p, s_, nm in (((0, -bd / 2, bh / 2), (bw, .1, bh), 'BackWall'), ((-bw / 2, 0, bh / 2), (.1, bd, bh), 'BackSide'), ((bw / 2, 0, bh / 2), (.1, bd, bh), 'BackSide'),
                  ((0, 0, bh), (bw, bd, .1), 'BackCeil'), ((0, 0, -.04), (bw, bd + .6, .08), 'BackFloor')):
    part(plaster if 'Floor' not in nm else floor, back, p, s_, name='Den' + nm)
part(panel, back, (0, -bd / 2 + .08, .55), (bw - .1, .05, 1.1), name='DenBackPanel')
for z in (1.35, 1.8):                                        # shelf of jars
    part(wood, back, (0, -bd / 2 + .2, z), (2.2, .3, .06), name='DenShelfB')
    for i in range(7):
        part([teal, red, gold, green, cream, purple, chilli][i % 7], back, (-.9 + i * .3, -bd / 2 + .2, z + .14), (.09, .09, .2), shape='cyl', v=12, name='TinyJar')
part(wood, back, (.2, -.4, .72), (1.3, .7, .07), name='DenBackTable')
for x in (-.35, .75):
    for y in (-.65, -.15): part(dark, back, (x, y, .36), (.05, .05, .72), shape='cyl', v=8, name='TinyLeg')
part(red, back, (.4, -.4, .85), (.15, .15, .2), shape='sphere', name='TinyApple')
part(cream, back, (-.15, -.4, .82), (.05, .05, .16), shape='cyl', v=8, name='TinyCandle'); part(flame, back, (-.15, -.4, .95), (.035, .035, .06), shape='sphere', name='TinyFlame')
empty(sc, 'BackLight', (0, -.6, 1.9), back)

# --- fireplace on the left wall ---
def on_wall(name, deg, inset=.35):
    a = math.radians(deg); x, y = -(RAD - inset) * math.sin(a), -(RAD - inset) * math.cos(a)
    return empty(sc, name, (x, y, 0), room, rot=(0, 0, math.atan2(-x, y)))
fire = on_wall('Hot_Fire', 78, .4)
part(stone, fire, (0, 0, .9), (1.9, .55, 1.8), bevel=.08)
part(dark, fire, (0, -.08, .5), (.95, .6, .9))
part(dark, fire, (0, -.12, .95), (.48, .48, .58), rot=(R90, 0, 0), shape='cyl', v=24, name='FireArch')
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
win = on_wall('Hot_Plant', 34, .12)
part(glassm, win, (0, .02, 1.65), (.62, .62, .04), rot=(R90, 0, 0), shape='cyl', v=40, name='DenWindow')
part(wood, win, (0, -.02, 1.65), (.66, .66, .66), rot=(R90, 0, 0), shape='torus', minor=.11, name='WindowFrame')
for k in range(6):
    part(dark, win, (0, -.03, 1.65), (.025, .025, 1.24), rot=(0, k * math.pi / 6, 0), shape='cyl', v=6, name='TinySpoke')
part(wood, win, (0, -.25, .95), (1.25, .5, .08), bevel=.02)
part(M_('Pot', '#d9774f'), win, (0, -.3, 1.15), (.2, .2, .3), shape='cone', v=16, r2=.75)
part(leaf, win, (0, -.3, 1.48), (.28, .28, .26), shape='sphere')
for k in range(6):
    a = k * 1.05; part(chilli, win, (math.cos(a) * .2, -.3 + math.sin(a) * .2, 1.36 + (k % 2) * .12), (.035, .035, .12), rot=(.4 * math.sin(a), .4 * math.cos(a), 0), shape='sphere', name='Chilli')

# --- bookshelf (right, nearer the doorway) ---
shelf = on_wall('Hot_Shelf', -36, .3)
part(dark, shelf, (0, .2, 1.15), (1.5, .06, 2.3))
for x in (-.72, .72): part(wood, shelf, (x, 0, 1.15), (.08, .46, 2.3), bevel=.015)
part(wood, shelf, (0, 0, 2.3), (1.56, .5, .08), bevel=.015); part(wood, shelf, (0, 0, .05), (1.5, .46, .1))
for z in (.35, .95, 1.55): part(wood, shelf, (0, -.02, z), (1.38, .42, .06))
import random
random.seed(5)
cols = [red, teal, purple, gold, green, cream, M_('Blue', '#4f86f7'), M_('Pink', '#ff9fb0')]
for z in (.38, .98, 1.58):
    x = -.6
    while x < .58:
        wdt = random.uniform(.07, .14); hgt = random.uniform(.32, .48)
        part(random.choice(cols), shelf, (x + wdt / 2, -.08, z + .03 + hgt / 2), (wdt, .3, hgt), name='Book')
        x += wdt + .015
part(teal, shelf, (.4, -.1, 2.42), (.12, .12, .12), shape='sphere', name='ShelfOrb')

# --- desk with the computer (right wall) ---
desk = on_wall('Hot_Desk', -80, .75)
part(wood, desk, (0, 0, .78), (1.7, .8, .08), bevel=.02)
for x in (-.75, .75):
    for y in (-.32, .32): part(dark, desk, (x, y, .38), (.07, .07, .76), shape='cyl', v=8, name='TinyLeg')
part(dark, desk, (0, .12, 1.25), (1.0, .07, .62), bevel=.03)
part(screen, desk, (0, .075, 1.25), (.9, .02, .52), name='DeskScreen')
part(dark, desk, (0, .2, .9), (.08, .08, .2), shape='cyl', v=8)
part(cream, desk, (0, -.15, .83), (.7, .22, .03), bevel=.01, name='Keyboard')
part(red, desk, (.62, -.12, .88), (.07, .07, .14), shape='cyl', v=12, name='Mug')
part(cream, desk, (-.65, -.1, .88), (.04, .04, .16), shape='cyl', v=8, name='TinyCandle'); part(flame, desk, (-.65, -.1, 1.0), (.03, .03, .055), shape='sphere', name='TinyFlame')
chairD = empty(sc, 'DeskChair', (0, -.8, 0), desk)
part(wood, chairD, (0, 0, .45), (.55, .5, .08), bevel=.03); part(red, chairD, (0, 0, .52), (.5, .45, .08), bevel=.03, name='Cushion')
part(wood, chairD, (0, -.27, .95), (.55, .08, .95), bevel=.03); part(red, chairD, (0, -.22, 1.0), (.4, .04, .6), bevel=.02, name='Cushion')
for x in (-.22, .22):
    for y in (-.2, .2): part(dark, chairD, (x, y, .22), (.04, .04, .44), shape='cyl', v=8, name='TinyLeg')

# --- arcade cabinet (right, near the camera) ---
arc = on_wall('Hot_Arcade', -128, .55)
part(red, arc, (0, 0, .9), (1.0, .75, 1.8), bevel=.05)
part(dark, arc, (0, -.36, 1.25), (.84, .08, .62), bevel=.02)
part(M_('ArcadeScreen', '#7a4bd1'), arc, (0, -.41, 1.25), (.74, .02, .5), name='ArcadeScreen')
part(cream, arc, (0, -.43, .78), (.9, .3, .1), bevel=.02)
for x, c in ((-.22, teal), (0, gold), (.2, red)): part(c, arc, (x, -.48, .85), (.05, .05, .04), shape='cyl', v=10, name='TinyButton')
part(dark, arc, (-.32, -.48, .88), (.025, .025, .12), shape='cyl', v=8, name='TinyStick'); part(red, arc, (-.32, -.48, .95), (.05, .05, .05), shape='sphere', name='TinyKnob')

# --- cricket bat by a side table (left, near the camera) ---
bat = on_wall('Hot_Bat', 125, .7)
part(wood, bat, (0, 0, .4), (.6, .5, .8), bevel=.03)
part(cream, bat, (.42, -.15, .45), (.11, .04, .75), rot=(0, math.radians(14), 0), bevel=.015)
part(dark, bat, (.52, -.15, 1.03), (.03, .03, .36), rot=(0, math.radians(14), 0), shape='cyl', v=10)
part(red, bat, (.35, -.45, .1), (.1, .1, .1), shape='sphere', name='Ball')
for k in range(3): part([teal, purple, gold][k], bat, (-.05, 0, .84 + k * .07), (.42 - k * .05, .3, .06), name='Book')
part(cream, bat, (.15, .1, 1.05), (.04, .04, .16), shape='cyl', v=8, name='TinyCandle'); part(flame, bat, (.15, .1, 1.17), (.03, .03, .055), shape='sphere', name='TinyFlame')

# --- rug with a border and a pattern, armchair, little table, book piles ---
part(M_('RugEdge', '#f2c45a'), room, (0, -.9, .012), (3.1, 2.1, .02), name='Rug')
part(green, room, (0, -.9, .022), (2.6, 1.6, .02), name='RugMid')
for i in range(-3, 4):
    for j in range(-1, 2):
        part([red, gold, teal][(i + j) % 3], room, (i * .34, -.9 + j * .42, .035), (.09, .09, .012), rot=(0, 0, math.pi / 4), name='TinyMotif')
chair = empty(sc, 'Armchair', (2.15, -1.55, 0), room, rot=(0, 0, math.radians(-120)))
part(wood, chair, (0, 0, .35), (1.0, .9, .3), bevel=.08); part(red, chair, (0, -.05, .55), (.85, .75, .14), bevel=.06, name='Cushion')
part(wood, chair, (0, .42, .95), (1.0, .14, .95), bevel=.06); part(red, chair, (0, .35, .95), (.8, .06, .7), bevel=.05, name='Cushion')
for x in (-.48, .48): part(wood, chair, (x, 0, .62), (.14, .9, .3), bevel=.05)
tab = empty(sc, 'SideTable', (-1.1, -.4, 0), room)
part(wood, tab, (0, 0, .6), (.45, .45, .06), shape='cyl', v=20); part(dark, tab, (0, 0, .3), (.06, .06, .6), shape='cyl', v=8, name='TinyLeg')
part(cream, tab, (.1, 0, .7), (.18, .18, .02), shape='cyl', v=16, name='Plate'); part(gold, tab, (-.15, .1, .7), (.06, .06, .1), shape='cyl', v=12, name='Cup')
for (px, py, n) in ((-1.9, -1.8, 3), (2.0, -1.9, 4), (-.6, -2.6, 2)):
    for k in range(n):
        part(random.choice(cols), room, (px + random.uniform(-.05, .05), py, .04 + k * .07), (.38, .28, .06), rot=(0, 0, random.uniform(-.4, .4)), name='Book')
# hanging lantern
lan = empty(sc, 'DenLantern', (0, -.5, H + .55), room)
part(dark, lan, (0, 0, .5), (.015, .015, 1.0), shape='cyl', v=8, name='TinyChain')
part(glassm, lan, (0, 0, -.1), (.22, .22, .3), shape='cyl', v=8, name='LanternGlass')
part(dark, lan, (0, 0, .12), (.28, .28, .16), shape='cone', v=8); part(dark, lan, (0, 0, -.28), (.25, .25, .06), shape='cyl', v=8)
out('den')

# ======================= VILLAGE HOUSES =======================
sc = reset()
wall, wall2, timber, roofR, roofB, roofP, roofG, door, glass, chim, stone = (mat('VWall', '#fff0d6'), mat('VWall2', '#f2c9a0'), mat('VTimber', '#7a4a2e'),
    mat('VRoofRed', '#e2475b'), mat('VRoofBlue', '#4f86f7'), mat('VRoofPurple', '#9b6cf0'), mat('VRoofGreen', '#3fbf7f'), mat('VDoor', '#7a4bd1'), mat('Glass', '#ffe08a'),
    mat('VChimney', '#c97b52'), mat('VStone', '#b9b2c9'))
def windows(p, xs, z, y):
    for x in xs: part(glass, p, (x, y, z), (.32, .06, .36), name='Win'); part(timber, p, (x, y, z), (.36, .04, .04), name='TinySill')
# A: cottage
a = empty(sc, 'House_A', (0, 0, 0))
part(wall, a, (0, 0, .9), (2.4, 2.0, 1.8), bevel=.04)
prism(roofR, a, (0, 0, 1.8), 2.8, 2.4, 1.4).rotation_euler = (0, 0, R90)
part(door, a, (0, -1.01, .5), (.5, .06, 1.0)); windows(a, (-.75, .75), 1.15, -1.02)
part(chim, a, (.7, .4, 2.6), (.35, .35, .9), name='Chimney')
# B: tall timber house
b = empty(sc, 'House_B', (6, 0, 0))
part(wall, b, (0, 0, 1.5), (2.0, 2.0, 3.0), bevel=.04)
for x in (-.9, .9): part(timber, b, (x, -1.01, 1.5), (.1, .04, 3.0))
part(timber, b, (0, -1.01, 1.55), (2.0, .04, .1))
prism(roofB, b, (0, 0, 3.0), 2.4, 2.4, 1.9).rotation_euler = (0, 0, R90)
part(door, b, (0, -1.01, .5), (.5, .06, 1.0)); windows(b, (-.45, .45), 2.2, -1.02); windows(b, (-.45,), 1.0, -1.02)
# C: round tower
c = empty(sc, 'House_C', (12, 0, 0))
part(wall2, c, (0, 0, 1.7), (1.1, 1.1, 3.4), shape='cyl', v=20)
part(roofP, c, (0, 0, 4.1), (1.35, 1.35, 1.6), shape='cone', v=20)
part(door, c, (0, -1.08, .5), (.5, .06, 1.0)); windows(c, (0,), 2.4, -1.1)
part(timber, c, (0, 0, 5.15), (.03, .03, .7), shape='cyl', v=6, name='TinyPole'); part(roofR, c, (.22, 0, 5.35), (.4, .03, .22), name='Pennant')
# D: long barn
d = empty(sc, 'House_D', (18, 0, 0))
part(wall2, d, (0, 0, .85), (3.4, 2.0, 1.7), bevel=.04)
prism(roofG, d, (0, 0, 1.7), 3.8, 2.4, 1.2).rotation_euler = (0, 0, 0)
prism(roofG, d, (0, 0, 1.7), 2.4, 3.8, 1.2).rotation_euler = (0, 0, R90)
part(door, d, (0, -1.01, .55), (.9, .06, 1.1)); windows(d, (-1.1, 1.1), 1.05, -1.02)
# well
e = empty(sc, 'Well', (24, 0, 0))
part(stone, e, (0, 0, .4), (.75, .75, .8), shape='cyl', v=16)
part(mat('VWater', '#5fc5e0'), e, (0, 0, .78), (.62, .62, .04), shape='cyl', v=16)
for x in (-.6, .6): part(timber, e, (x, 0, 1.2), (.07, .07, 1.0), shape='cyl', v=8)
prism(roofR, e, (0, 0, 1.65), 1.7, 1.2, .6)
out('village')
