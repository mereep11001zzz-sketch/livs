#!/usr/bin/env python3
"""LIVS native v1 static asset contract: Blender authoring to uncompressed GLB."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import struct
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_glb(path):
    with path.open("rb") as stream:
        header = stream.read(12)
        require(len(header) == 12, "GLB header is truncated")
        magic, version, size = struct.unpack("<4sII", header)
        require(magic == b"glTF" and version == 2, "expected GLB v2")
        require(size == path.stat().st_size, "GLB file size mismatch")
        chunks = []
        while stream.tell() < size:
            header = stream.read(8)
            require(len(header) == 8, "GLB chunk header is truncated")
            length, kind = struct.unpack("<I4s", header)
            require(length % 4 == 0 and stream.tell() + length <= size, "invalid GLB chunk length")
            chunks.append((kind, length, stream.tell()))
            stream.seek(length, 1)
        require([chunk[0] for chunk in chunks] == [b"JSON", b"BIN\x00"], "expected JSON and embedded BIN chunks only")
        require(chunks[0][1] <= 16 * 1024 * 1024, "JSON chunk exceeds the v1 inspection limit")
        stream.seek(chunks[0][2])
        doc = json.loads(stream.read(chunks[0][1]))
    require(doc.get("asset", {}).get("version") == "2.0", "glTF version must be 2.0")
    require(not doc.get("extensionsRequired"), "required extensions are not supported by v1")
    require(not any(doc.get(feature) for feature in ("skins", "animations", "cameras")), "v1 static handoff excludes skin, animation, and camera")
    buffers = doc.get("buffers") or []
    require(len(buffers) == 1, "expected one embedded buffer")
    require(0 <= chunks[1][1] - buffers[0].get("byteLength", -4) <= 3, "buffer length does not match BIN")
    require(all("uri" not in item for key in ("buffers", "images") for item in doc.get(key, [])), "external or data URI is not allowed")
    require(all("bufferView" in image and image.get("mimeType") in {"image/png", "image/jpeg"} for image in doc.get("images", [])), "textured v1 assets must use embedded PNG or JPEG")
    meshes = doc.get("meshes") or []
    nodes = doc.get("nodes") or []
    scenes = doc.get("scenes") or []
    scene = doc.get("scene", 0)
    require(isinstance(scene, int) and 0 <= scene < len(scenes), "default scene is missing")
    active = set()
    pending = list(scenes[scene].get("nodes", []))
    while pending:
        idx = pending.pop()
        require(isinstance(idx, int) and 0 <= idx < len(nodes), "invalid scene node index")
        require(idx not in active, "default scene reuses a node or has a cycle")
        active.add(idx)
        pending.extend(nodes[idx].get("children", []))
    named = {}
    accessors = doc.get("accessors") or []
    for nid in sorted(active):
        node = nodes[nid]
        if "mesh" not in node:
            continue
        name = node.get("name")
        require(bool(name) and name not in named, "mesh nodes must have unique non-empty names")
        mid = node["mesh"]
        require(isinstance(mid, int) and 0 <= mid < len(meshes), f"{name}: invalid mesh index")
        primitives = meshes[mid].get("primitives") or []
        require(bool(primitives), f"{name}: no primitives")
        for primitive in primitives:
            require(primitive.get("mode", 4) == 4 and not primitive.get("targets"), f"{name}: only non-morph triangle meshes are supported by v1")
            require(not primitive.get("extensions"), f"{name}: primitive extensions are not supported by v1")
            aid = primitive.get("attributes", {}).get("POSITION")
            require(isinstance(aid, int) and 0 <= aid < len(accessors), f"{name}: invalid POSITION index")
            accessor = accessors[aid]
            require(accessor.get("type") == "VEC3" and accessor.get("componentType") == 5126 and accessor.get("count", 0) > 0, f"{name}: POSITION must be non-empty float VEC3")
            lower, upper = accessor.get("min", []), accessor.get("max", [])
            require(len(lower) == len(upper) == 3 and all(math.isfinite(x) and math.isfinite(y) and x <= y for x, y in zip(lower, upper)), f"{name}: invalid position bounds")
        named[name] = len(primitives)
    require(bool(named), "no named mesh nodes in the default scene")
    return {"status": "PASS", "scope": "LIVS static GLB contract only; no engine import tested", "mesh_nodes": named}


def export_asset(args):
    import bpy

    require(not args.output.is_symlink(), "refusing an output symlink")
    out = args.output.resolve()
    require(not out.exists(), f"refusing to overwrite: {out}")
    if args.blend:
        source = args.blend.resolve(strict=True)
        require(source.suffix.lower() == ".blend", "input master must be a .blend file")
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    else:
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
        obj = bpy.context.object
        obj.name = "LIVS_UnitCube"
        mat = bpy.data.materials.new("LIVS_FixtureClay")
        mat.diffuse_color = (0.31, 0.58, 0.75, 1.0)
        obj.data.materials.append(mat)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    scene = bpy.context.scene
    require(abs(scene.unit_settings.scale_length - 1.0) < 1e-8, "set Blender unit scale to 1: one Blender unit is one meter")
    targets = [obj for obj in scene.objects if (obj.name in args.node if args.node else obj.type == "MESH")]
    require(bool(targets) and all(obj.type == "MESH" for obj in targets), "choose mesh names from the active scene")
    require(not args.node or {obj.name for obj in targets} == set(args.node), "one or more requested mesh names are missing")
    require(not any(obj.find_armature() or obj.data.shape_keys for obj in targets), "v1 static handoff excludes rig and shape keys")
    require(all(obj.name in bpy.context.view_layer.objects and obj.visible_get() for obj in targets), "choose visible meshes from the active view layer")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in targets:
        obj.select_set(True)
    require(out.suffix.lower() == ".glb", "output extension must be .glb")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = bpy.ops.export_scene.gltf(
            filepath=str(out),
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_animations=False,
            export_skins=False,
            export_morph=False,
            export_cameras=False,
            export_lights=False,
        )
        require("FINISHED" in result, "Blender exporter did not finish")
        result = inspect_glb(out)
        if not args.blend:
            require("LIVS_UnitCube" in result["mesh_nodes"], "unit cube not exported")
        return result
    except Exception:
        out.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="mode", required=True)
    verify = cmds.add_parser("verify", help="check v1 static GLB; this is not a complete glTF validator")
    verify.add_argument("file", type=Path)
    export = cmds.add_parser("export", help="run inside Blender background mode")
    export.add_argument("output", type=Path)
    export.add_argument("--blend", type=Path, help="optional master; by default export an original 1 m cube")
    export.add_argument("--node", action="append", default=[], help="mesh node to export; repeat for named subset")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    report = export_asset(args) if args.mode == "export" else inspect_glb(args.file)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

