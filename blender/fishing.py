"""Fishing kit: jetty, rod (with 'Tip' empty), bobber, and catches (Fish_Cod, Fish_Carp, Fish_Perch, Fish_Yabby, Fish_Boot).
Exports fishing.glb with each piece as a top-level node at the origin. -Y in Blender = +Z in three.js."""
import bpy, math, sys, os, random
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = math.radians; random.seed(4)
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, hexc):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(hexc), 1); return m
M = {n: mat(n, c) for n, c in {
    'Plank': '#b07a4c', 'PlankDark': '#8a5a36', 'Post': '#6e4a30', 'Rope': '#e8d3a2',
    'RodWood': '#9a6a3e', 'Grip': '#3a2a35', 'Reel': '#c9ccd6', 'RodTip': '#e2475b',
    'BobRed': '#e2475b', 'BobWhite': '#fffaf0',
    'Cod': '#6f8a4a', 'CodBelly': '#e9e3c4', 'CodSpot': '#3f5a2a', 'Carp': '#c9a24a', 'CarpBelly': '#f3e2b0',
    'Perch': '#f2c23a', 'PerchFin': '#e2803a', 'Yabby': '#3a6ea8', 'YabbyClaw': '#2c568a', 'Boot': '#5c3a24', 'BootSole': '#2a2024',
    'Eye': '#1f1629', 'EyeWhite': '#fffaf0', 'Lace': '#e8d3a2', 'Fin': '#d8b860'}.items()}
def link(o): sc.collection.objects.link(o); return o
def empty(name, loc=(0, 0, 0), parent=None):
    e = link(bpy.data.objects.new(name, None)); e.location = loc; e.parent = parent; return e
def finish(o, m, parent, loc, smooth=True):
    o.data.materials.clear(); o.data.materials.append(M[m]); o.parent = parent; o.location = loc
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def part(op, m, parent, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), smooth=True, **kw):
    op(location=(0, 0, 0), **kw); o = bpy.context.active_object
    o.scale = scale; o.rotation_euler = rot; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(o, m, parent, loc, smooth)
sphere = lambda **k: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1, **k)
cyl = lambda **k: bpy.ops.mesh.primitive_cylinder_add(vertices=12, **k)
cone = lambda **k: bpy.ops.mesh.primitive_cone_add(**{'vertices': 12, **k})
box = lambda **k: bpy.ops.mesh.primitive_cube_add(size=1, **k)
_n = [0]
def skin(m, parent, loc, pts, edges, radii, sub=2):
    _n[0] += 1; me = bpy.data.meshes.new('SK%d' % _n[0]); me.from_pydata(pts, edges, []); me.update()
    o = link(bpy.data.objects.new(me.name, me))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    o.modifiers.new('skin', 'SKIN'); sv = me.skin_vertices[0].data
    for i, r in enumerate(radii): sv[i].radius = r if isinstance(r, tuple) else (r, r)
    sv[0].use_root = True
    ss = o.modifiers.new('ss', 'SUBSURF'); ss.levels = sub
    bpy.ops.object.modifier_apply(modifier='skin'); bpy.ops.object.modifier_apply(modifier='ss')
    return finish(o, m, parent, loc)
chain = lambda n: [(i, i + 1) for i in range(n - 1)]
def eyes(parent, x, y, z, s):
    for sx in (-1, 1):
        part(sphere, 'EyeWhite', parent, (sx * x, y, z), (s * .5, s, s))
        part(sphere, 'Eye', parent, (sx * (x + s * .3), y - s * .25, z), (s * .3, s * .55, s * .55))

# ---- jetty: runs along -Y from the shore (origin) out over the water ----
jet = empty('Jetty')
L, W = 3.6, 1.15
for i in range(int(L / .3)):
    y = -.15 - i * .3
    part(box, 'Plank' if i % 3 else 'PlankDark', jet, (random.uniform(-.02, .02), y, .42), (W + random.uniform(-.06, .06), .27, .07), rot=(0, 0, R(random.uniform(-2, 2))), smooth=False)
for sx in (-1, 1):
    part(box, 'PlankDark', jet, (sx * (W / 2 - .08), -L / 2, .35), (.1, L, .08), smooth=False)
    for y in (-.2, -L / 2, -L + .2):
        part(cyl, 'Post', jet, (sx * (W / 2 + .02), y, .2), radius=.08, depth=.9)
        part(bpy.ops.mesh.primitive_torus_add, 'Rope', jet, (sx * (W / 2 + .02), y, .32), major_radius=.09, minor_radius=.02)
    part(cyl, 'Post', jet, (sx * (W / 2 + .02), -L + .2, .75), radius=.06, depth=.7)          # tall end posts
part(box, 'Plank', jet, (0, -L + .2, 1.08), (W + .2, .12, .07), smooth=False)                  # little rail at the end
part(cyl, 'Rope', jet, (W / 2 - .2, -L + .5, .5), radius=.12, depth=.08)                         # coiled rope
part(bpy.ops.mesh.primitive_torus_add, 'Rope', jet, (W / 2 - .2, -L + .5, .52), major_radius=.12, minor_radius=.03)
part(cyl, 'PlankDark', jet, (-W / 2 + .25, -L + .45, .6), radius=.17, depth=.3)                  # bait bucket
part(bpy.ops.mesh.primitive_torus_add, 'Grip', jet, (-W / 2 + .25, -L + .45, .76), major_radius=.17, minor_radius=.02)

# ---- rod: grip at origin, pointing along -Y, tip up a bit ----
rod = empty('Rod')
skin('RodWood', rod, (0, 0, 0), [(0, .1, 0), (0, -.6, .12), (0, -1.3, .3), (0, -1.9, .5)], chain(4), [.03, .022, .014, .008], sub=1)
part(cyl, 'Grip', rod, (0, .05, -.005), rot=(R(80), 0, 0), radius=.04, depth=.3)
part(cyl, 'Reel', rod, (.06, -.05, -.03), rot=(0, R(90), 0), radius=.06, depth=.04)
part(cyl, 'Grip', rod, (.09, -.05, -.03), rot=(0, R(90), 0), radius=.015, depth=.05)
part(sphere, 'RodTip', rod, (0, -1.9, .5), (.025, .025, .025))
empty('Tip', (0, -1.92, .5), rod)

# ---- bobber ----
bob = empty('Bobber')
part(sphere, 'BobRed', bob, (0, 0, .05), (.11, .11, .1))
part(sphere, 'BobWhite', bob, (0, 0, -.03), (.105, .105, .08))
part(cyl, 'BobRed', bob, (0, 0, .17), radius=.015, depth=.12)

# ---- catches: all about 0.6-0.9 long, nose to -Y ----
def fish(name, body, belly, fin, length, fat, spots=None, whisk=False):
    f = empty(name)
    skin(body, f, (0, 0, 0), [(0, .5 * length, 0), (0, .25 * length, 0), (0, -.1 * length, 0), (0, -.38 * length, 0), (0, -.5 * length, -.01)], chain(5),
         [(.02, .04), (fat * .55, fat * .8), (fat * .7, fat), (fat * .5, fat * .7), (fat * .2, fat * .3)])
    part(sphere, belly, f, (0, -.08 * length, -fat * .45), (fat * .55, length * .32, fat * .4))
    part(cone, fin, f, (0, .62 * length, 0), (.25, 1, 1), rot=(R(90), 0, 0), radius1=fat * .9, depth=length * .25, vertices=3)   # tail
    part(cone, fin, f, (0, -.02 * length, fat * .95), (.2, 1.3, 1), radius1=fat * .45, depth=fat * .8, vertices=3)                  # dorsal
    for sx in (-1, 1):
        part(sphere, fin, f, (sx * fat * .6, -.22 * length, -fat * .3), (.02, fat * .35, fat * .18), rot=(0, 0, R(sx * 30)))
    eyes(f, fat * .45, -.4 * length, fat * .25, fat * .22)
    if spots:
        for k in range(9):
            a = random.uniform(-.9, .9); yy = random.uniform(-.3, .35) * length
            part(sphere, spots, f, (math.sin(a) * fat * .66, yy, math.cos(a) * fat * .8), (fat * .1, fat * .1, fat * .1))
    if whisk:
        for sx in (-1, 1):
            skin(fin, f, (0, 0, 0), [(sx * fat * .2, -.5 * length, -fat * .15), (sx * fat * .5, -.56 * length, -fat * .4)], chain(2), [.012, .005], sub=1)
    return f
fish('Fish_Cod', 'Cod', 'CodBelly', 'Fin', .9, .2, spots='CodSpot')
fish('Fish_Carp', 'Carp', 'CarpBelly', 'Fin', .75, .18, whisk=True)
fish('Fish_Perch', 'Perch', 'CodBelly', 'PerchFin', .6, .17)
# yabby: little crayfish
y = empty('Fish_Yabby')
skin('Yabby', y, (0, 0, 0), [(0, .3, 0), (0, .15, .01), (0, -.02, .02), (0, -.16, .02)], chain(4), [(.04, .02), (.06, .045), (.075, .06), (.06, .05)])
for sx in (-1, 1):
    skin('YabbyClaw', y, (0, 0, 0), [(sx * .06, -.1, 0), (sx * .14, -.2, .02), (sx * .14, -.3, .03)], chain(3), [.02, .025, (.05, .03)])
    for k in range(3):
        skin('Yabby', y, (0, 0, 0), [(sx * .05, .02 * k - .02, -.02), (sx * .12, .02 * k, -.07)], chain(2), [.012, .008], sub=1)
    skin('YabbyClaw', y, (0, 0, 0), [(sx * .02, -.18, .04), (sx * .1, -.38, .1)], chain(2), [.006, .003], sub=1)   # feelers
part(cone, 'YabbyClaw', y, (0, .34, 0), (1, 1, .3), rot=(R(-90), 0, 0), radius1=.06, depth=.08, vertices=5)
eyes(y, .03, -.17, .06, .022)
# the classic old boot
b = empty('Fish_Boot')
skin('Boot', b, (0, 0, 0), [(0, .08, .3), (0, .08, .12), (0, -.04, .05), (0, -.22, .05)], chain(4), [(.09, .1), (.1, .11), (.1, .1), (.08, .07)])
part(box, 'BootSole', b, (0, -.06, -.02), (.2, .44, .04), smooth=False)
for k in range(3):
    part(cyl, 'Lace', b, (0, -.05 + k * .06, .16 + k * .04), rot=(0, R(90), 0), radius=.008, depth=.2)
part(sphere, 'Fin', b, (.05, -.2, .13), (.06, .02, .04), rot=(0, R(20), R(30)))   # weed hanging off it

if '--render' in sys.argv:
    xs = {'Jetty': (-2.5, 0), 'Rod': (0, 1.5), 'Bobber': (1.2, 0), 'Fish_Cod': (0, -1), 'Fish_Carp': (1, -1), 'Fish_Perch': (2, -1), 'Fish_Yabby': (3, -1), 'Fish_Boot': (2.6, 0)}
    for n, (x, z) in xs.items():
        bpy.data.objects[n].location = (x, 0, z)
        if n.startswith('Fish'): bpy.data.objects[n].rotation_euler = (0, 0, R(90))
    cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); sc.camera = cam
    cd.type = 'ORTHO'; cd.ortho_scale = 4.2; cam.location = (1.5, -8, -.6); cam.rotation_euler = (R(84), 0, R(8))
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3.5; lo = link(bpy.data.objects.new('s', ld)); lo.rotation_euler = (R(40), R(-20), R(30))
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.75, .85, .95)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 900, 600
    sc.render.filepath = os.path.join(OUT, 'fishing_preview.png'); bpy.ops.render.render(write_still=True)
    sys.exit(0)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'fishing.glb'), export_format='GLB', export_yup=True)
print('exported fishing')
