"""Fixed LIVS Geometry Nodes recipes, invoked only by the private Blender MCP."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy

GROUP = "LIVS Fence v1"
OBJECT = "LIVS_Fence"
INPUTS = {
    "Posts": ("NodeSocketInt", 4, 2, 12),
    "Spacing (m)": ("NodeSocketFloat", 0.65, 0.25, 2.0),
    "Height (m)": ("NodeSocketFloat", 1.0, 0.5, 2.5),
}
POST = 0.12
RAIL = 0.08

def check(condition, label):
    if not condition:
        raise ValueError(label)

def build(posts, spacing, height):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    mesh = bpy.data.meshes.new(OBJECT)
    obj = bpy.data.objects.new(OBJECT, mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj["livs_recipe"] = GROUP
    group = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    sockets = {}
    for name, (kind, default, lo, hi) in INPUTS.items():
        socket = group.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
        socket.default_value, socket.min_value, socket.max_value = default, lo, hi
        sockets[name] = socket.identifier
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = group.nodes, group.links
    def node(kind, label, x, y):
        n = nodes.new(kind)
        n.label, n.location = label, (x, y)
        return n
    def arg(dest, source):
        if isinstance(source, bpy.types.NodeSocket):
            links.new(source, dest)
        else:
            dest.default_value = source
    def mathn(op, label, a, b, x, y):
        n = node("ShaderNodeMath", label, x, y)
        n.operation = op
        arg(n.inputs[0], a)
        arg(n.inputs[1], b)
        return n.outputs[0]
    def vector(label, values, x, y):
        n = node("ShaderNodeCombineXYZ", label, x, y)
        for dest, src in zip(n.inputs, values):
            arg(dest, src)
        return n.outputs[0]
    def line(label, count, start, offset, y):
        n = node("GeometryNodeMeshLine", label, 100, y)
        n.mode = "OFFSET"
        arg(n.inputs["Count"], count)
        arg(n.inputs["Start Location"], start)
        arg(n.inputs["Offset"], offset)
        return n.outputs["Mesh"]
    def cube(label, size, y):
        n = node("GeometryNodeMeshCube", label, 100, y)
        arg(n.inputs["Size"], size)
        return n.outputs["Mesh"]
    def copies(label, points, prototype, y):
        n = node("GeometryNodeInstanceOnPoints", label, 350, y)
        arg(n.inputs["Points"], points)
        arg(n.inputs["Instance"], prototype)
        return n.outputs["Instances"]
    inp = node("NodeGroupInput", "Editable fence parameters", -900, 400)
    N, S, H = (inp.outputs[key] for key in INPUTS)
    half_h = mathn("MULTIPLY", "Post center height", H, 0.5, -650, 520)
    quarter = mathn("MULTIPLY", "Lower rail height", H, 0.25, -650, -540)
    cap = mathn("SUBTRACT", "Number of spaces", N, 1, -680, -800)
    span = mathn("MULTIPLY", "Span between outer post centers", cap, S, -470, -800)
    rail_len = mathn("ADD", "Rail ends inset inside posts", span, POST * 0.5, -260, -800)
    rail_x = mathn("MULTIPLY", "Rail horizontal midpoint", span, 0.5, -250, -540)
    post_pts = line("Post positions", N, vector("Feet on z=0", (0, 0, half_h), -120, 600),
                    vector("Post spacing", (S, 0, 0), -120, 330), 630)
    post_mesh = cube("Post profile", vector("Post dimensions", (POST, POST, H), -120, 70), 320)
    posts_geo = copies("Repeat posts", post_pts, post_mesh, 500)
    rail_pts = line("Two rail positions", 2,
                    vector("Lower rail origin", (rail_x, 0, quarter), -100, -220),
                    vector("Rail separation", (0, 0, half_h), -100, -430), -120)
    rail_mesh = cube("Rail profile", vector("Rail dimensions", (rail_len, RAIL, RAIL), -100, -780), -520)
    rails_geo = copies("Repeat rails", rail_pts, rail_mesh, -220)
    join = node("GeometryNodeJoinGeometry", "Assemble fence", 570, 300)
    arg(join.inputs[0], posts_geo)
    arg(join.inputs[0], rails_geo)
    realize = node("GeometryNodeRealizeInstances", "Mesh for portable export", 780, 300)
    arg(realize.inputs["Geometry"], join.outputs["Geometry"])
    out = node("NodeGroupOutput", "Evaluated geometry", 1000, 300)
    arg(out.inputs["Geometry"], realize.outputs["Geometry"])
    mod = obj.modifiers.new("Fence Parameters", "NODES")
    mod.node_group = group
    for key, value in zip(INPUTS, (posts, spacing, height)):
        mod[sockets[key]] = value
    return obj

def inspect():
    obj = bpy.data.objects.get(OBJECT)
    check(obj is not None and obj.get("livs_recipe") == GROUP, "not a LIVS Fence v1 project")
    mod = obj.modifiers.get("Fence Parameters")
    check(mod and mod.node_group and mod.node_group.name == GROUP, "editable v1 node group missing")
    sockets = {s.name: s.identifier for s in mod.node_group.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}
    params = {key: mod[sockets[key]] for key in INPUTS}
    n, step, height = params.values()
    check(type(n) is int and 2 <= n <= 12 and 0.25 <= step <= 2 and 0.5 <= height <= 2.5, "parameters outside v1 limits")
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        coords = [tuple(v.co) for v in mesh.vertices]
        check(len(coords) == 8 * (n + 2) and len(mesh.polygons) == 6 * (n + 2), "post/rail counts do not match recipe")
        lower = [min(v[i] for v in coords) for i in range(3)]
        upper = [max(v[i] for v in coords) for i in range(3)]
        bounds = [-POST/2, -POST/2, 0, (n-1)*step+POST/2, POST/2, height]
        check(all(math.isclose(a, b, abs_tol=2e-6) for a, b in zip(lower + upper, bounds)), "unexpected dimensions or floor contact")
        rails_x = [x for x, y, _ in coords if math.isclose(abs(y), RAIL / 2, abs_tol=2e-6)]
        inset = POST / 4
        check(bool(rails_x) and math.isclose(min(rails_x), lower[0] + inset, abs_tol=2e-6)
              and math.isclose(max(rails_x), upper[0] - inset, abs_tol=2e-6), "rail caps must end inside the posts")
        coords = [tuple(round(x, 5) + 0.0 for x in p) for p in coords]
        representation = sorted(tuple(sorted(coords[i] for i in f.vertices)) for f in mesh.polygons)
        digest = hashlib.sha256(json.dumps(representation, separators=(",", ":")).encode()).hexdigest()
        return {"recipe": GROUP, "blender": bpy.app.version_string, "parameters": params,
                "nodes": len(mod.node_group.nodes), "links": len(mod.node_group.links),
                "vertices": len(coords), "faces": len(mesh.polygons),
                "bounds_m": [[round(x, 5) + 0.0 for x in v] for v in (lower, upper)],
                "geometry_sha256": digest, "scope": "editable fence geometry; no game/runtime test"}
    finally:
        evaluated.to_mesh_clear()

def main():
    action, filename, *params = sys.argv[sys.argv.index("--")+1:]
    path = Path(filename)
    if action == "geometry_fence_v1":
        n, step, height = int(params[0]), float(params[1]), float(params[2])
        check(2 <= n <= 12 and 0.25 <= step <= 2 and 0.5 <= height <= 2.5, "out of bounds")
        build(n, step, height)
        print(json.dumps(inspect(), sort_keys=True))
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
    elif action == "check_fence_v1":
        path.write_text(json.dumps(inspect(), sort_keys=True), encoding="utf-8")
    elif action == "export_fence_v1":
        print(json.dumps(inspect(), sort_keys=True))
        bpy.ops.object.select_all(action="DESELECT")
        obj = bpy.data.objects[OBJECT]
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        result = bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                    export_yup=True, export_apply=True, export_skins=False,
                    export_animations=False, export_morph=False)
        check("FINISHED" in result, "GLB export failed")
    else:
        raise ValueError("unknown versioned Geometry Nodes action")

if __name__ == "__main__":
    main()
