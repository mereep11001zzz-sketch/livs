"""Blender 4.3.2, headless CPU. No imported geometry, textures, or scripts."""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import read, save, demand
from pattern import offset, span, bounds, panels, check_net, net, SWATCH

CAMERAS = {
    "front": (0, -1, 0), "left": (-1, 0, 0), "right": (1, 0, 0), "back": (0, 1, 0),
    "top": (0, 0, 1), "bottom": (0, 0, -1), "angle": (.57, -1, .48),
    "detail": (1, -.48, .10)
}
GRID = 20
NAMES = ("body", "rib", "trim", "print")


def sha(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def linear(hexcode):
    def channel(i):
        s = int(hexcode[i:i+2], 16)/255
        return s/12.92 if s <= .04045 else ((s+.055)/1.055)**2.4
    return tuple(channel(i) for i in (0, 2, 4))+(1.,)


def paint(name, color, rough, cloth=True):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = linear(color)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = rough
    if cloth:
        # Small-scale value change and normal texture only. No displaced geometry.
        bsdf.inputs["Sheen Weight"].default_value = .085
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        uv = nodes.new("ShaderNodeTexCoord")
        uv.location = (-960, 200)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-730, 200)
        noise.inputs["Scale"].default_value = 370.
        noise.inputs["Detail"].default_value = 1.2
        noise.inputs["Roughness"].default_value = .6
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-420, 280)
        for i, strength in enumerate((.63, 1.28)):
            el = ramp.color_ramp.elements[i]
            el.position = (.22, .78)[i]
            el.color = tuple(min(1., v*strength) for v in mat.diffuse_color[:3])+(1.,)
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-340, -40)
        bump.inputs["Strength"].default_value = .22
        bump.inputs["Distance"].default_value = .00025
        links.new(uv.outputs["UV"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def decoration(d, part, center):
    # All decoration is a color region of an existing face. It adds no panels.
    x, _, z = center
    left, right = d["left"], d["right"]
    w = d["width"]/2
    s = (left if x < 0 else right)
    if abs(x) > w:
        cuff = w+s-abs(x)
        if cuff < 40:
            return 1
        if cuff < 60:
            return 2
        if part.endswith("under"):
            return 1
    if z < -d["hem"]+40:
        return 1
    if z < -d["hem"]+60:
        return 2
    if part.endswith("side"):
        return 1
    if z > -20 and abs(x) < d["neck"]/2+20:
        return 1
    if part == "front" and -180 < z < -140 and 80 < x < 160:
        return 2 if d["mark"] == "bar" else 0
    if -100 < z < -80:
        return 3
    if z > -80:
        return 1
    return 0


def scene_setup(tag):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    demand(len(bpy.data.objects) == 0, "empty start")
    sc = bpy.context.scene
    sc.name = tag
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "MILLIMETERS"
    sc.unit_settings.scale_length = 1.
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.seed = 104
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = 900, 720
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_stamp = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Studio")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.43, .49, .55, 1.)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .63
    for name, pos, power, size in [
        ("Key", (-1.4, -1.6, 1.4), 78, 1.7), ("Fill", (1.5, -.95, .8), 48, 1.3),
        ("Rim", (-.6, 1.6, .7), 96, 1.8), ("Bounce", (0, .1, -2.1), 30, 1.3)
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.shape, light.size = power, "DISK", size
        ob = bpy.data.objects.new(name, light)
        sc.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector((0, 0, -.31))-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    data = bpy.data.cameras.new("Orthographic")
    sc.camera = bpy.data.objects.new("Studio camera", data)
    sc.collection.objects.link(sc.camera)
    aim(sc, "angle")
    return sc


def aim(sc, direction):
    camera = sc.camera
    center, scale = (0, 0, -.33), 1.31
    if direction == "detail":
        center, scale = (.06, -.04, -.32), .31
    vector = Vector(CAMERAS[direction]).normalized()
    camera.location = Vector(center)+vector*3.1
    camera.rotation_euler = (-vector).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale


def guides(sc, host, d):
    # Visual seam guides only, excluded from physical dimensions and accounting.
    data = bpy.data.curves.new(host.name+".seam-guides", "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = .00068
    data.bevel_resolution = 0
    data.resolution_u = 1
    w, h, a, y = d["width"]/2, d["hem"], d["arm"], -d["depth"]/2-.67
    lines = [((-w+6, y, -h+9), (w-6, y, -h+9)),
             ((-w-d["left"]+6, y, -76), (w+d["right"]-6, y, -76))]
    for side, length in [(-1, d["left"]), (1, d["right"])]:
        for u, stop in [(w-6, -h+12), (w+length-8, -a+3)]:
            lines.append(((side*u, y, -5), (side*u, y, stop)))
        lines.append(((side*(w+5), y, -a+6), (side*(w+length-6), y, -a+6)))
    for a, b in lines:
        v, end = Vector(a), Vector(b)
        length = (end-v).length
        direction = (end-v).normalized()
        for j in range(0, int(length)-4, 9):
            s = data.splines.new("POLY")
            s.points.add(1)
            for endpoint, k in zip(s.points, (j, j+5)):
                endpoint.co = tuple((v+k*direction)/1000)+(1.,)
    data.materials.append(paint(host.name+".thread", "F4DCB4", .9, False))
    obj = bpy.data.objects.new(data.name, data)
    obj.parent = host
    obj["display_only"] = True
    sc.collection.objects.link(obj)


def make(sc, key, record, dz=0, fault=False):
    d = record["spec"]
    cloth = record["textile"]
    demand(cloth == SWATCH[d["cloth"]], "textile")
    labels = list(sorted(record["panels"]))
    ids, verts, faces, uv, indices, groups, palette = {}, [], [], [], [], defaultdict(set), []
    seams = set()
    for i, label in enumerate(labels):
        patch = record["panels"][label]
        pos, u, v = (patch[k] for k in ("p", "u", "v"))
        cols, rows = span(u)//GRID, span(v)//GRID
        points = {}
        for col in range(cols+1):
            for row in range(rows+1):
                xyz = offset(pos, [x*col//cols for x in u], [x*row//rows for x in v])
                if xyz not in ids:
                    ids[xyz] = len(verts)
                    x, y, z = xyz
                    if fault and label == "front":
                        r2 = ((x-60)**2+(z+320)**2)/60**2
                        y += 8.*max(0., 1.-r2)**2
                    verts.append((x/1000, y/1000, z/1000))
                idx = ids[xyz]
                points[col, row] = idx
                groups[label].add(idx)
                if col in (0, cols) or row in (0, rows):
                    seams.add(idx)
        for col in range(cols):
            for row in range(rows):
                cells = [(col, row), (col+1, row), (col+1, row+1), (col, row+1)]
                if patch["reverse"]:
                    cells.reverse()
                face = [points[k] for k in cells]
                faces.append(face)
                palette.append(decoration(d, label, [sum(verts[k][j] for k in face)*250 for j in range(3)]))
                indices.append(i)
                uv.extend([(GRID*c/1000, GRID*r/1000) for c, r in cells])
    mesh = bpy.data.meshes.new(key+".cut")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    demand(not mesh.validate(), "bad mesh")
    mesh.uv_layers.new(name="Warp V 1m")
    for loop, point in zip(mesh.uv_layers.active.data, uv):
        loop.uv = point
    face_attr = mesh.attributes.new(name="piece", type="INT", domain="FACE")
    for val, i in zip(face_attr.data, indices):
        val.value = i
    for name in NAMES:
        mesh.materials.append(paint(key+"."+name, cloth[name], cloth["roughness"]))
    for f, mat in zip(mesh.polygons, palette):
        f.material_index = mat
    obj = bpy.data.objects.new(key, mesh)
    sc.collection.objects.link(obj)
    obj.location.z = dz/1000
    for k in ("item", "edition", "design", "area_mm2", "mass_mg", "maker", "source"):
        obj[k] = record[k]
    for k, v in d.items():
        obj[k] = v
    obj["basis"] = "cut mid-surface; nominal thickness from Solidify"
    obj["control"] = "local-intrusion" if fault else "record"
    obj["record_sha256"] = sha(record)
    for name in labels:
        obj.vertex_groups.new(name=name).add(sorted(groups[name]), 1., "REPLACE")
    obj.vertex_groups.new(name="all-boundaries").add(sorted(seams), 1., "REPLACE")
    obj.vertex_groups.new(name="left-half").add([i for i, v in enumerate(verts) if v[0] < 0], 1., "REPLACE")
    mod = obj.modifiers.new("Fabric thickness", "SOLIDIFY")
    mod.thickness, mod.offset, mod.use_even_offset = cloth["mm"]/1000, 0, True
    txt = bpy.data.texts.new(key+".pattern.json")
    txt.write(json.dumps(record, indent=2, sort_keys=True))
    guides(sc, obj, d)
    return obj


def gauge():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -.32))
    ob = bpy.context.object
    ob.name = "Gauge-400x70"
    ob.scale = (.4, .07, .12)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(paint("Gauge", "D8CDB5", .82, False))
    ob["purpose"] = "rectangular gauge, not a body"
    return ob


def mm(v):
    return [round(x*1000, 4) for x in v]


def linked(graph):
    todo = set(graph)
    groups = []
    while todo:
        wave = [todo.pop()]
        seen = set(wave)
        while wave:
            node = wave.pop()
            for nb in graph[node]:
                if nb in todo:
                    wave.append(nb)
                    seen.add(nb)
                    todo.discard(nb)
        groups.append(seen)
    return groups


def inventory(obj, book):
    """Measure raw vertices and oriented edge walks, not just stored parameters."""
    mesh = obj.data
    xyz = [mm(v.co) for v in mesh.vertices]
    attrs = {k: obj[k] for k in ("item", "edition", "design", "maker", "area_mm2", "mass_mg", "source")}
    ref = book[attrs["item"]+"-"+str(attrs["edition"])]
    demand(all(ref[k] == v for k, v in attrs.items()), "wrong version")
    embedded = json.loads(bpy.data.texts[obj.name+".pattern.json"].as_string())
    demand(embedded == ref and sha(ref) == obj["record_sha256"], "design payload")
    demand(all(obj[k] == v for k, v in ref["spec"].items()), "wrong dimensions")
    labels = sorted(ref["panels"])
    zones = [d.value for d in mesh.attributes["piece"].data]
    faces = [list(f.vertices) for f in mesh.polygons]
    graph, outline = defaultdict(set), defaultdict(set)
    directions, per_panel = Counter(), defaultdict(set)
    for face, zone in zip(faces, zones):
        for a, b in zip(face, face[1:]+face[:1]):
            directions[a, b] += 1
            per_panel[labels[zone]].add((tuple(xyz[a]), tuple(xyz[b])))
            graph[a].add(b)
            graph[b].add(a)
    demand(set(directions.values()) == {1}, "double oriented edge")
    for a, b in directions:
        if (b, a) not in directions:
            outline[a].add(b)
            outline[b].add(a)
    demand(len(linked(graph)) == 1 and len(graph) == len(xyz), "island")
    rings = sorted(len(group)*GRID for group in linked(outline))
    demand(len(rings) == 4 and all(len(v) == 2 for v in outline.values()), "boundary loops")
    d = ref["spec"]
    expected = sorted(2*(u+d["depth"]) for u in (d["neck"], d["width"], d["arm"], d["arm"]))
    demand(rings == expected, ("openings", rings, expected))
    edges = ref["net"]["edges"]
    measured, seam_vertices = 0, set()
    for k, (a, b) in edges.items():
        pieces = round(math.dist(a, b)/GRID)
        pts = [tuple(x+(y-x)*i/pieces for x, y in zip(a, b)) for i in range(pieces+1)]
        for start, end in zip(pts, pts[1:]):
            demand((start, end) in per_panel[k.split(".")[0]], (k, start, end))
            measured += 1
            seam_vertices.update((start, end))
    boxes, errors = {}, {}
    for label, patch in panels(d).items():
        group_id = obj.vertex_groups[label].index
        sub = [xyz[v.index] for v in mesh.vertices if any(g.group == group_id for g in v.groups)]
        box = [[min(a), max(a)] for a in zip(*sub)]
        boxes[label] = box
        err = max(abs(a-b) for pair, target in zip(box, bounds(patch)) for a, b in zip(pair, target))
        errors[label] = round(err, 4)
    section = sorted([x, y] for x, y, z in xyz if abs(z+320) < .001 and -d["width"]/2 <= x <= d["width"]/2
                     and y < -d["depth"]/2 + 12)
    demand(len(section) == d["width"]//GRID+1, ("section", len(section)))
    uv = [[round(k, 6) for k in loop.uv] for loop in mesh.uv_layers.active.data]
    mats = [[m.name.split(".")[-1], [round(x, 6) for x in m.diffuse_color],
             round(m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value, 6)]
            for m in mesh.materials]
    for (label, rgb, roughness), expected_name in zip(mats, NAMES):
        demand(label == expected_name and rgb == [round(x, 6) for x in linear(ref["textile"][label])]
               and roughness == ref["textile"]["roughness"], "material")
    thickness = round(obj.modifiers["Fabric thickness"].thickness*1000, 5)
    demand(thickness == ref["textile"]["mm"], "thickness")
    return dict(**attrs, position_mm=mm(obj.location), vertices=len(xyz), faces=len(faces),
                edges=len(mesh.edges), openings_mm=rings, oriented_border_steps=measured,
                panel_bounds_mm=boxes, errors_mm=errors, max_error_mm=max(errors.values()),
                thickness_mm=thickness, section_z_minus320=section,
                mesh_sha256=sha([xyz, faces, zones, uv]), seams_sha256=sha(sorted(seam_vertices)),
                projection_xz_sha256=sha([[x, z] for x, y, z in xyz]),
                shading_sha256=sha([mats, [f.material_index for f in mesh.polygons], thickness]),
                control=obj["control"])


def probe_layers():
    """Independent Cycles-source measurement, including evaluated solidified faces."""
    sc = bpy.context.scene
    inside, outside, gauge_obj = (sc.objects[k] for k in ("G01-1", "G03-1", "Gauge-400x70"))

    def hit(obj, y, sign):
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        target = obj.evaluated_get(graph)
        inv = target.matrix_world.inverted()
        pt = inv @ Vector((0, y, -.32))
        vec = inv.to_3x3() @ Vector((0, sign, 0))
        ok, pos, _, _ = target.ray_cast(pt, vec, distance=3.)
        demand(ok, obj.name)
        return round((target.matrix_world @ pos).y*1000, 5)

    front = [hit(inside, 0, -1), hit(inside, -1, 1)]
    back = [hit(inside, 0, 1), hit(inside, 1, -1)]
    outer = [hit(outside, 0, -1), hit(outside, -1, 1)]
    gauges = []
    for y in (0, -4.58, -6.):
        gauge_obj.location.y = y/1000
        xy = hit(gauge_obj, -1, 1)
        gauges.append(dict(y_mm=y, surface=xy, gap_mm=round(xy-front[0], 5)))
    gauge_obj.location.y = 0
    outside.location.y = .020
    collision = round(front[1]-hit(outside, 0, -1), 5)
    outside.location.y = 0
    bpy.context.view_layer.update()
    return dict(front_y_mm=front, back_y_mm=back, outer_y_mm=outer, gauge=gauges,
                layer_mm=round(front[1]-outer[0], 5), collision_mm=collision)


def audit_scene(tag, book):
    sols = {ob.name: inventory(ob, book) for ob in bpy.context.scene.objects if "item" in ob}
    extra = probe_layers() if tag == "layers" else {}
    return dict(objects=sols, contact=extra)


def build(root, book, tags):
    root.mkdir(exist_ok=False)
    stats = {}
    for tag in tags:
        sc = scene_setup(tag)
        if tag == "layers":
            make(sc, "G01-1", book["G01-1"])
            make(sc, "G03-1", book["G03-1"], dz=20)
            gauge()
        else:
            name = "G01-1" if tag == "dent" else tag
            make(sc, name, book[name], fault=(tag == "dent"))
        bpy.context.view_layer.update()
        stats[tag] = audit_scene(tag, book)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/(tag+".blend")), compress=True)
        print("BUILD", tag, "members", len(stats[tag]["objects"]), flush=True)
    save(root/"built.json", stats)


def reopen(root, book, tags, render=False, log=None):
    stats = {}
    for tag in tags:
        bpy.ops.wm.open_mainfile(filepath=str(root/(tag+".blend")), load_ui=False, use_scripts=False)
        bpy.context.view_layer.update()
        sc = bpy.context.scene
        demand(sc.name == tag, "wrong scene")
        stats[tag] = audit_scene(tag, book)
        print("REOPEN", tag, stats[tag]["contact"], flush=True)
        if render:
            views = {
                "G01-1": list(CAMERAS), "G01-2": ["angle", "front"],
                "G01-3": ["angle", "front"], "G01-4": ["angle", "front"],
                "G02-1": ["front"], "G03-1": ["angle"], "G04-1": ["front"],
                "dent": ["detail", "front"], "layers": ["angle", "cut"]
            }[tag]
            for v in views:
                if v == "cut":
                    # Temporary display cutaway. Never written to the source file.
                    shell = sc.objects["G03-1"]
                    mod = shell.modifiers.new("Display section", "MASK")
                    mod.vertex_group, mod.invert_vertex_group = "left-half", True
                    sc.objects["G03-1.seam-guides"].hide_render = True
                aim(sc, "angle" if v == "cut" else v)
                output = root.parent/"renders"/(tag+"_"+v+".png")
                output.parent.mkdir(exist_ok=True)
                demand(not output.exists(), output)
                sc.render.filepath = str(output)
                print("RENDER", tag, v, sc.cycles.samples, flush=True)
                bpy.ops.render.render(write_still=True)
    save(log if log else root/"reopened.json", stats)


def main():
    op, root, data, *extra = sys.argv[sys.argv.index("--")+1:]
    book = read(Path(data))
    tags = sorted(book)+["dent", "layers"]
    root = Path(root)
    print("BLENDER", bpy.app.version_string, "Python", sys.version.split()[0], op, flush=True)
    if op == "build":
        build(root, book, tags)
    elif op in ("reopen", "render"):
        reopen(root, book, tags, op == "render", Path(extra[0]) if extra else None)
    else:
        raise ValueError(op)


if __name__ == "__main__":
    main()
