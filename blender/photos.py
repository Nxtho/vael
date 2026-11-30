"""Product 'photos' for the Vael shop: realistic flat-lay style renders of each product in each colour.
Usage: blender python photos.py -- OUTDIR [only_id]  ->  OUTDIR/<product>-<colour>.jpg (720x900)."""
import bpy, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clothes_lib as CL
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['.']
OUT = args[0]; ONLY = args[1] if len(args) > 1 else None
HERE = os.path.dirname(os.path.abspath(__file__)); R = math.radians
COLS = {'cream': 'f4ecdc', 'butter': 'eebd4a', 'pink': 'f29ac6', 'teal': '3ccfb8', 'purple': '7650c4', 'blue': '4f7fe6', 'green': '43ad78', 'orange': 'e9803d', 'ink': '3a2c52'}
PRODUCTS = [
    ('burrow-tee', 'tee', 'burrow', ['cream', 'butter', 'pink', 'teal']), ('sword-tee', 'tee', 'sword', ['ink', 'cream', 'teal']),
    ('moose-hoodie', 'hoodie', 'moose', ['purple', 'pink', 'teal', 'butter']), ('gnome-hoodie', 'hoodie', 'gnome', ['butter', 'green', 'ink']),
    ('valley-trackies', 'pants', None, ['blue', 'green', 'cream', 'ink']), ('mushroom-socks', 'socks', None, ['butter', 'pink', 'orange']), ('pond-socks', 'socks', None, ['teal', 'blue', 'green'])]
def lin(h): c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def dark(h, k): return tuple(min(1, max(0, v * k)) for v in lin(h))
def luminance(h): r, g, b = lin(h); return .2126 * r + .7152 * g + .0722 * b

def fabric(name, rib=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .93
    for k in ('Sheen Weight', 'Sheen'):
        if k in b.inputs: b.inputs[k].default_value = .45; break
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if rib:
        w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 160; w.wave_type = 'BANDS'; w.bands_direction = 'X'
        nt.links.new(tc.outputs['Object'], w.inputs['Vector']); src = w.outputs['Fac']; strength = .35
    else:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 2
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); src = n.outputs['Fac']; strength = .22
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = .002
    nt.links.new(src, bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m
def set_col(m, rgb): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
def print_mat():
    m = bpy.data.materials.new('PrintPhoto'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .55
    img = nt.nodes.new('ShaderNodeTexImage'); img.name = 'Art'
    nt.links.new(img.outputs['Color'], b.inputs['Base Color']); nt.links.new(img.outputs['Alpha'], b.inputs['Alpha'])
    if hasattr(m, 'blend_method'): m.blend_method = 'HASHED'
    return m
def realistic(o, voxel=.01, wrinkle=.014):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    rm = o.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel
    sm0 = o.modifiers.new('sm0', 'SMOOTH'); sm0.factor = 1; sm0.iterations = 14
    for scale, s in ((.32, wrinkle * 3), (.1, wrinkle), (.035, wrinkle * .25)):
        t = bpy.data.textures.new('wr', 'CLOUDS'); t.noise_scale = scale; t.noise_depth = 2
        d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = s; d.mid_level = .5
    sm = o.modifiers.new('sm', 'SMOOTH'); sm.factor = .5; sm.iterations = 3
    for p in o.data.polygons: p.use_smooth = True
    return o

def scene_base():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', 64)); sc.render.resolution_x, sc.render.resolution_y = 720, 900
    try: sc.cycles.use_denoising = True
    except Exception: pass
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 86
    try: sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = -.55
    except Exception: pass
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (.85, .85, .88)
    # paper backdrop just behind the garment
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, .09, -.5), rotation=(R(90), 0, 0)); bd = bpy.context.active_object
    pm = bpy.data.materials.new('Paper'); pm.use_nodes = True; nt = pm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin('d8cfc1'), 1); b.inputs['Roughness'].default_value = 1
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .05
    nt.links.new(n.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal']); bd.data.materials.append(pm)
    def area(loc, size, power, rot):
        ld = bpy.data.lights.new('a', 'AREA'); ld.size = size; ld.energy = power; ld.color = (1, .97, .92)
        lo = bpy.data.objects.new('a', ld); sc.collection.objects.link(lo); lo.location = loc; lo.rotation_euler = rot
    area((-1.6, -2.4, 1.5), 2.2, 300, (R(58), 0, R(-34)))
    area((2.0, -2.2, -.8), 2.4, 70, (R(100), 0, R(40)))
    area((0, -1, 2.2), 1.5, 40, (R(20), 0, 0))
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.type = 'ORTHO'; cam.rotation_euler = (R(90), 0, 0)
    return sc, cam

def build(kind):
    sc, cam = scene_base()
    root = bpy.data.objects.new('Root', None); sc.collection.objects.link(root)
    body, trim = fabric('Body'), fabric('Rib', rib=True); pm = print_mat() if kind in ('tee', 'hoodie') else None
    CL.Q['step'] = .03; CL.Q['seg'] = 3
    if kind == 'tee':
        pts = [(-.12, 0), (-.22, -.02), (-.5, -.12), (-.62, -.38), (-.42, -.48), (-.34, -.4), (-.34, -1.0), (0, -1.02), (.34, -1.0), (.34, -.4), (.42, -.48), (.62, -.38), (.5, -.12), (.22, -.02), (.12, 0), (0, -.1)]
        o = CL._poly('Tee', pts, body, root, thick=.05); realistic(o, wrinkle=.016); host = o
        arc = [(math.cos(a) * .13, -.01 - math.sin(a) * .095) for a in [math.pi * k / 16 for k in range(17)]]
        band = arc + [(math.cos(a) * .165, .01 - math.sin(a) * .125) for a in [math.pi * (16 - k) / 16 for k in range(17)]]
        c = CL._poly('Collar', band, trim, root, thick=.085); realistic(c, voxel=.006, wrinkle=.002); cam.data.ortho_scale = 1.55; cam.location = (0, -4, -.5); art_loc, art_size = (0, -.4), .36
    elif kind == 'hoodie':
        o = CL.hoodie(root, body, None, pocket_mat=trim); realistic(o, wrinkle=.02)
        hood = [c for c in root.children if c.name.startswith('HoodieHood')]
        for h in hood: realistic(h, voxel=.01, wrinkle=.01)
        host = o; cam.data.ortho_scale = 1.72; cam.location = (0, -4, -.42); art_loc, art_size = (0, -.38), .3
    elif kind == 'pants':
        o = CL.pants(root, body, trim=trim); realistic(o, wrinkle=.02); host = None; cam.data.ortho_scale = 1.62; cam.location = (0, -4, -.63)
        for sx in (-1, 1):   # drawcord
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.008, depth=.18, location=(sx * .05, -.08, -.12), rotation=(0, R(sx * 10), 0)); c = bpy.context.active_object
            c.parent = root; c.data.materials.append(trim)
    else:
        for sx in (-1, 1):
            e = bpy.data.objects.new('S', None); sc.collection.objects.link(e); e.parent = root; e.location = (sx * .2 - .05, sx * .01, sx * -.04); e.rotation_euler = (0, 0, R(sx * 5))
            s = CL.sock(e, body, trim); realistic(s, voxel=.006, wrinkle=.008)
        cam.data.ortho_scale = 1.3; cam.location = (-.02, -4, -.4)
    root.rotation_euler = (0, R(1.5), 0)
    printobj = None
    if pm and host:
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=art_size, location=(0, 0, 0)); g = bpy.context.active_object
        g.rotation_euler = (R(90), 0, 0); bpy.ops.object.transform_apply(rotation=True); g.location = (art_loc[0], -.2, art_loc[1]); g.parent = root
        sw = g.modifiers.new('sw', 'SHRINKWRAP'); sw.target = host; sw.wrap_method = 'PROJECT'; sw.use_project_y = True; sw.use_negative_direction = True; sw.use_positive_direction = True; sw.offset = .0015
        g.data.materials.append(pm); printobj = g
    return sc, body, trim, pm

def run():
    os.makedirs(OUT, exist_ok=True)
    for kind in ('tee', 'hoodie', 'pants', 'socks'):
        items = [p for p in PRODUCTS if p[1] == kind and (not ONLY or p[0] == ONLY)]
        if not items: continue
        sc, body, trim, pm = build(kind)
        for pid, _, art, cols in items:
            for c in cols:
                set_col(body, lin(COLS[c])); set_col(trim, dark(COLS[c], .82))
                if pm:
                    tone = 'light' if luminance(COLS[c]) < .2 else 'dark'
                    img = bpy.data.images.load(os.path.join(HERE, 'prints', f'{art}_{tone}.png'), check_existing=True)
                    pm.node_tree.nodes['Art'].image = img
                sc.render.filepath = os.path.join(OUT, f'{pid}-{c}.jpg'); bpy.ops.render.render(write_still=True); print('rendered', pid, c, flush=True)
run()
