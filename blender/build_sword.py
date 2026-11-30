"""Original cartoon sword for the site. Chunky shapes that read well with toon shading
and ink outlines. Z up, guard centre at origin, blade toward +Z, front faces -Y."""
import bpy, bmesh, math, sys, os

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def link(o): scn.collection.objects.link(o); return o
def mat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = .6; return m
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def active(): return bpy.context.active_object
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def to_mesh(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); return active()
def apply(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)

M = {n: mat(n, srgb(c)) for n, c in {
    'Blade': '#b8c7ec', 'BladeEdge': '#f2f6ff', 'BladeRidge': '#8fa2d6',
    'Gold': '#f6c445', 'GoldDark': '#d8952c', 'Gem': '#2fe0c6',
    'Grip': '#7a4bd1', 'GripWrap': '#5a31a8'}.items()}

# ---------- blade: chunky diamond section, straight cartoon taper ----------
L, W0, T0, Z0 = .70, .052, .011, .03
def w_at(t):
    w = W0 * (1 - .12 * t)
    if t > .80: w *= 1 - (t - .80) / .20
    return max(w, 1e-5)
N = 60
bm = bmesh.new()
# section (x, y) as fractions of half width / half thickness, loop around
SEC = [(-1, 0), (-.72, .55), (-.06, 1), (.06, 1), (.72, .55), (1, 0), (.72, -.55), (.06, -1), (-.06, -1), (-.72, -.55)]
MATS = ['BladeEdge', 'Blade', 'BladeRidge', 'Blade', 'BladeEdge', 'BladeEdge', 'Blade', 'BladeRidge', 'Blade', 'BladeEdge']
slots = ['Blade', 'BladeEdge', 'BladeRidge']
rings = []
for i in range(N + 1):
    t = i / N; w = w_at(t); th = T0 * (1 - .35 * t) * (w / (W0 * (1 - .12 * t)))
    rings.append([bm.verts.new((sx * w, -sy * th, Z0 + t * L)) for sx, sy in SEC])
K = len(SEC)
for i in range(N):
    for j in range(K):
        a, b, c, d = rings[i][j], rings[i][(j + 1) % K], rings[i + 1][(j + 1) % K], rings[i + 1][j]
        try:
            f = bm.faces.new((a, b, c, d)); f.material_index = slots.index(MATS[j])
        except ValueError: pass
bm.faces.new(rings[0][::-1])
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
me = bpy.data.meshes.new('Blade'); bm.to_mesh(me); bm.free()
blade = link(bpy.data.objects.new('Blade', me))
for s in slots: blade.data.materials.append(M[s])

# ---------- guard: thick arms that curl back at the ends ----------
def curl_curve(sign):
    pts = []
    for k in range(60):
        s = k / 59
        if s < .62:  # straight-ish arm, slight rise
            u = s / .62; x = .035 + u * .10; z = .006 * math.sin(u * math.pi * .5)
        else:        # spiral curl downward and inward
            u = (s - .62) / .38; ang = u * math.pi * 1.6; r = .028 * (1 - .55 * u)
            x = .135 + r * math.sin(ang); z = .006 + .028 - r * math.cos(ang) - .028 + .0
            z = .006 + (.028 - r * math.cos(ang)) * -1 + .028 * 0 + (r * 0)
            z = .006 - (r * (1 - math.cos(ang)))
        pts.append((sign * x, 0, z))
    return pts
for sign in (-1, 1):
    cu = bpy.data.curves.new('Arm', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); pts = curl_curve(sign); sp.points.add(len(pts) - 1)
    for p, (x, y, z) in zip(sp.points, pts):
        p.co = (x, y, z, 1)
    for k, p in enumerate(sp.points):
        s = k / (len(pts) - 1); p.radius = 1.0 - .45 * s
    cu.bevel_mode = 'ROUND'; cu.bevel_depth = .0185; cu.bevel_resolution = 4; cu.resolution_u = 2
    cu.use_fill_caps = True
    arm = to_mesh(link(bpy.data.objects.new('Arm', cu))); arm.scale = (1, 1.15, 1)
    arm.data.materials.append(M['Gold']); smooth(arm)
    # little ball on the curl tip
    tip = pts[-1]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.0135, segments=24, ring_count=12, location=tip)
    b = active(); b.data.materials.append(M['Gold']); smooth(b)

# central gem holder: a fat ring with a disc behind
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.047, depth=.034, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
disc = active(); bv = disc.modifiers.new('b', 'BEVEL'); bv.width = .011; bv.segments = 6
apply(disc); disc.data.materials.append(M['Gold']); smooth(disc)
for y in (-.0172, .0172):
    bpy.ops.mesh.primitive_torus_add(major_radius=.034, minor_radius=.0062, major_segments=48, minor_segments=12,
                                     location=(0, y, 0), rotation=(math.pi / 2, 0, 0))
    r = active(); r.data.materials.append(M['GoldDark']); smooth(r)
    # big cabochon gem
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.029, segments=40, ring_count=20, location=(0, y, 0))
    g = active(); g.name = 'Gem_Front' if y < 0 else 'Gem_Back'; g.scale = (1, .55, 1)
    g.data.materials.append(M['Gem']); smooth(g)

# ---------- grip with wrap bands ----------
GT, GB = -.045, -.215
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.0185, depth=GT - GB, location=(0, 0, (GT + GB) / 2))
grip = active(); grip.data.materials.append(M['Grip']); smooth(grip)
n = 6
for k in range(n):
    z = GT - .012 - k * (GT - GB - .024) / (n - 1)
    bpy.ops.mesh.primitive_torus_add(major_radius=.0192, minor_radius=.0052, major_segments=32, minor_segments=10,
                                     location=(0, 0, z), rotation=(math.radians(14), 0, 0))
    w = active(); w.data.materials.append(M['GripWrap']); smooth(w)
for z, r in ((GT + .002, .024), (GB - .002, .025)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=.014, location=(0, 0, z))
    c = active(); bv = c.modifiers.new('b', 'BEVEL'); bv.width = .005; bv.segments = 4
    apply(c); c.data.materials.append(M['GoldDark']); smooth(c)

# ---------- pommel: gold ball with a small gem ----------
bpy.ops.mesh.primitive_uv_sphere_add(radius=.034, segments=40, ring_count=20, location=(0, 0, GB - .036))
p = active(); p.scale = (1, .9, 1); p.data.materials.append(M['Gold']); smooth(p)
for y in (-.03, .03):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.0135, segments=24, ring_count=12, location=(0, y, GB - .036))
    g = active(); g.name = 'Gem_Pommel'; g.scale = (1, .6, 1); g.data.materials.append(M['Gem']); smooth(g)

root = link(bpy.data.objects.new('Sword', None))
for o in scn.objects:
    if o is not root and o.parent is None: o.parent = root

if '--render' in sys.argv:
    from mathutils import Vector
    cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); scn.camera = cam
    cd.lens = 60; cam.location = (0, -2.2, .25); cam.rotation_euler = (math.radians(90), 0, 0)
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = 3; lo = link(bpy.data.objects.new('s', ld)); lo.rotation_euler = (math.radians(50), math.radians(-30), 0)
    scn.world = bpy.data.worlds.new('w'); scn.world.color = (.9, .6, .5)
    scn.render.engine = 'CYCLES'; scn.cycles.samples = 16
    scn.render.resolution_x, scn.render.resolution_y = 500, 1000
    scn.render.filepath = os.path.join(OUT, 'toon_preview.png'); bpy.ops.render.render(write_still=True)
    for o in list(scn.objects):
        if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)

bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'toon_sword.glb'), export_format='GLB', export_apply=True, export_yup=True)
print('exported', os.path.getsize(os.path.join(OUT, 'toon_sword.glb')))
