"""Puffy cartoon garments for Vael. Each builder makes a garment lying in the XZ plane (front faces -Y),
about 1 unit wide, origin at the hanging point (top centre). Pillowy look: flat outline -> solidify -> subsurf."""
import bpy, bmesh, math
Q = {"step": .035, "seg": 4}

def _dense(pts, step=None):
    step = step or Q['step']
    out = []
    for i in range(len(pts)):
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % len(pts)]
        n = max(1, int(math.hypot(x1 - x0, z1 - z0) / step))
        for k in range(n): out.append((x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n))
    # light Chaikin pass so corners round off without shrinking the silhouette much
    sm = []
    for i in range(len(out)):
        (x0, z0), (x1, z1) = out[i], out[(i + 1) % len(out)]
        sm += [(x0 * .75 + x1 * .25, z0 * .75 + z1 * .25), (x0 * .25 + x1 * .75, z0 * .25 + z1 * .75)]
    return sm

def _poly(name, pts, mat, parent, thick=.12, sub=2, crease_edge=False):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in _dense(pts)]
    f = bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.y > 0: bmesh.ops.reverse_faces(bm, faces=[f])
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, thick, 0))
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, -thick / 2, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    b = o.modifiers.new('b', 'BEVEL'); b.width = thick * .45; b.segments = Q['seg']; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50); b.profile = .7
    bpy.ops.object.modifier_apply(modifier='b')
    for p in o.data.polygons: p.use_smooth = True
    try: o.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    o.data.materials.append(mat); return o

def _plane(name, w, h, mat, parent, loc):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    uv = me.uv_layers.new();
    for li, (u, v) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = (u, v)
    if me.polygons[0].normal.y > 0: me.flip_normals()
    o.data.materials.append(mat); return o

def tee(parent, mat, print_mat=None, name='Tee', trim=None):
    pts = [(-.12, 0), (-.22, -.02), (-.5, -.12), (-.62, -.38), (-.42, -.48), (-.34, -.4), (-.34, -1.0), (0, -1.02),
           (.34, -1.0), (.34, -.4), (.42, -.48), (.62, -.38), (.5, -.12), (.22, -.02), (.12, 0), (0, -.1)]
    o = _poly(name, pts, mat, parent, thick=.1)
    t = trim or mat
    _poly(name + 'Collar', [(-.15, .0), (-.1, -.02), (0, -.12), (.1, -.02), (.15, .0), (.1, -.07), (0, -.17), (-.1, -.07)], t, parent, thick=.12)
    for sx in (-1, 1): _poly(name + 'Hem', [(sx * .62, -.38), (sx * .42, -.48), (sx * .45, -.52), (sx * .65, -.42)], t, parent, thick=.11)
    _poly(name + 'Hem', [(-.34, -.95), (.34, -.95), (.34, -1.0), (0, -1.02), (-.34, -1.0)], t, parent, thick=.11)
    if print_mat: _plane(name + 'Print', .34, .34, print_mat, parent, (0, -.12, -.42))
    return o

def hoodie(parent, mat, print_mat=None, name='Hoodie', pocket_mat=None):
    pts = [(-.14, 0), (-.26, -.04), (-.54, -.14), (-.72, -.7), (-.7, -.98), (-.52, -.98), (-.48, -.62), (-.4, -.5),
           (-.4, -1.08), (0, -1.1), (.4, -1.08), (.4, -.5), (.48, -.62), (.52, -.98), (.7, -.98), (.72, -.7), (.54, -.14), (.26, -.04), (.14, 0), (0, -.12)]
    o = _poly(name, pts, mat, parent, thick=.12)
    hood = [(-.24, -.02), (-.28, .12), (-.18, .26), (0, .3), (.18, .26), (.28, .12), (.24, -.02), (0, -.16)]
    h = _poly(name + 'Hood', hood, mat, parent, thick=.1, sub=2); h.location = (0, .07, -.02)
    for sx in (-1, 1): _poly(name + 'Cuff', [(sx * .7, -.92), (sx * .52, -.92), (sx * .52, -.98), (sx * .7, -.98)], pocket_mat or mat, parent, thick=.13)
    _poly(name + 'Band', [(-.4, -1.0), (.4, -1.0), (.4, -1.08), (0, -1.1), (-.4, -1.08)], pocket_mat or mat, parent, thick=.13)
    pk = [(-.28, -.72), (.28, -.72), (.34, -.98), (-.34, -.98)]
    _poly(name + 'Pocket', pk, pocket_mat or mat, parent, thick=.03, sub=1).location = (0, -.075, 0)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.012, depth=.26, location=(sx * .06, -.12, -.24)); s = bpy.context.active_object
        s.parent = parent; s.data.materials.append(pocket_mat or mat); s.name = name + 'String'
    if print_mat: _plane(name + 'Print', .32, .26, print_mat, parent, (0, -.14, -.4))
    return o

def pants(parent, mat, name='Pants', trim=None):
    pts = [(-.36, 0), (.36, 0), (.4, -.3), (.44, -1.25), (.12, -1.27), (.04, -.42), (0, -.4), (-.04, -.42), (-.12, -1.27), (-.44, -1.25), (-.4, -.3)]
    o = _poly(name, pts, mat, parent, thick=.12)
    t = trim or mat
    _poly(name + 'Waist', [(-.37, .01), (.37, .01), (.375, -.08), (-.375, -.08)], t, parent, thick=.14)
    for sx in (-1, 1): _poly(name + 'Cuff', [(sx * .44, -1.18), (sx * .12, -1.2), (sx * .12, -1.27), (sx * .44, -1.25)], t, parent, thick=.14)
    _poly(name + 'Fly', [(-.012, -.08), (.012, -.08), (.012, -.34), (-.012, -.34)], t, parent, thick=.13)
    return o

def sock(parent, mat, stripe=None, name='Sock'):
    pts = [(-.11, 0), (.11, 0), (.12, -.42), (.16, -.5), (.36, -.52), (.4, -.62), (.32, -.7), (.02, -.7), (-.12, -.62)]
    o = _poly(name, pts, mat, parent, thick=.1, sub=2)
    if stripe:
        _poly(name + 'Band', [(-.115, .0), (.115, .0), (.115, -.1), (-.115, -.1)], stripe, parent, thick=.12, sub=1).location = (0, 0, -.06)
    return o

def hanger(parent, wood, metal, name='Hanger'):
    bpy.ops.mesh.primitive_torus_add(major_radius=.06, minor_radius=.01, location=(0, 0, .14)); h = bpy.context.active_object
    h.rotation_euler = (math.pi / 2, 0, 0); h.parent = parent; h.data.materials.append(metal); h.name = name + 'Hook'
    pts = [(-.48, -.1), (0, .04), (.48, -.1), (.46, -.13), (0, .0), (-.46, -.13)]
    bar = _poly(name, pts, wood, parent, thick=.04, sub=1)
    return bar
