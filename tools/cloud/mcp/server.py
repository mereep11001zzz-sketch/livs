#!/usr/bin/env python3
"""LIVS private stdio MCP: fixed Blender jobs. Never run user-supplied code."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("LIVS_MCP_ROOT", str(Path.home()/".cache/livs-mcp"))).expanduser().resolve()
ASSET = re.compile(r"[a-z][a-z0-9_-]{0,39}\Z")
VERSIONS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
STAGES = {
    "model_blockout": ("", "model.blend", "Create a simple editable two-part joint test mesh, not production art."),
    "define_bones": ("model.blend", "bones.blend", "Add a named two-bone hierarchy on a separate checkpoint."),
    "bind_rig": ("bones.blend", "rig.blend", "Bind the fixture mesh and add a controlled bend pose."),
    "shade_pbr": ("rig.blend", "material.blend", "Add an editable Principled BSDF node setup with GLB-compatible PBR values."),
    "inspect_rig": ("rig.blend", "inspection.json", "Read fixture hierarchy, weights and bend test from the rig."),
    "export_glb": ("material.blend", "asset.glb", "Export the checked fixture rig to binary glTF for game integration."),
    "inspect_approved": ("approved.blend", "approved-inspection.json", "Inspect a manually staged, trusted Blender project; no source overwrite."),
    "geometry_fence_v1": ("", "fence-v1.blend", "Generate an editable LIVS fence with a fixed Geometry Nodes recipe."),
    "check_fence_v1": ("fence-v1.blend", "fence-v1.json", "Reopen the editable fence and evaluate its dimensions and geometry signature."),
    "export_fence_v1": ("fence-v1.blend", "fence-v1.glb", "Reopen and export the evaluated fence as a static GLB."),
}

def tool_list():
    result = []
    for name, (_, _, desc) in STAGES.items():
        props = {"asset_id":{"type":"string","pattern":"^[a-z][a-z0-9_-]{0,39}$"}}
        if name == "model_blockout":
            props["length_m"] = {"type":"number","minimum":0.2,"maximum":3.0,"default":1}
        if name == "geometry_fence_v1":
            props.update({"posts":{"type":"integer","minimum":2,"maximum":12,"default":4},
                          "spacing_m":{"type":"number","minimum":0.25,"maximum":2,"default":0.65},
                          "height_m":{"type":"number","minimum":0.5,"maximum":2.5,"default":1}})
        if name == "shade_pbr":
            props.update({"base_color":{"type":"string","pattern":"^#[a-fA-F0-9]{6}$"},
                          "roughness":{"type":"number","minimum":0,"maximum":1},
                          "metallic":{"type":"number","minimum":0,"maximum":1}})
        result.append({"name":name,"description":desc,"inputSchema":{
            "type":"object","properties":props,"required":["asset_id"],"additionalProperties":False}})
    return result

def execute(name, params):
    if name not in STAGES or not isinstance(params, dict):
        raise ValueError("Unknown tool or invalid arguments")
    extras = set(params)-set(next(tool for tool in tool_list() if tool["name"]==name)["inputSchema"]["properties"])
    asset = params.get("asset_id")
    if extras or not isinstance(asset, str) or not ASSET.fullmatch(asset):
        raise ValueError("Use a simple project asset ID; paths and extra parameters are forbidden")
    length = params.get("length_m", 1.0)
    if type(length) not in (float,int) or not 0.2 <= length <= 3:
        raise ValueError("length_m must be 0.2 to 3")
    color=params.get("base_color","#6295ac")
    rough=params.get("roughness",0.42)
    metal=params.get("metallic",0.0)
    if not isinstance(color,str) or not re.fullmatch(r"#[a-fA-F0-9]{6}",color):
        raise ValueError("Use a #RRGGBB color")
    if any(type(x) not in (int,float) or not 0<=x<=1 for x in (rough,metal)):
        raise ValueError("PBR values must be between 0 and 1")
    posts = params.get("posts", 4)
    spacing = params.get("spacing_m", 0.65)
    height = params.get("height_m", 1.0)
    if (type(posts) is not int or not 2 <= posts <= 12 or
        type(spacing) not in (int,float) or not 0.25 <= spacing <= 2 or
        type(height) not in (int,float) or not 0.5 <= height <= 2.5):
        raise ValueError("Fence parameters outside v1 limits")
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    folder=ROOT/asset
    folder.mkdir(mode=0o700, exist_ok=True)
    if folder.is_symlink() or folder.resolve() != folder:
        raise ValueError("Invalid asset folder")
    source, output, _ = STAGES[name]
    inp=folder/source if source else None
    dst=folder/output
    if inp and (inp.is_symlink() or not inp.is_file()):
        raise ValueError("Missing safe input checkpoint: "+source)
    if dst.exists() or dst.is_symlink():
        raise ValueError("Checkpoint already exists. Use a new asset ID for a new iteration.")
    binpath = shutil.which(os.environ.get("LIVS_BLENDER","blender"))
    if not binpath:
        raise ValueError("Set LIVS_BLENDER to your installed Blender executable")
    with tempfile.TemporaryDirectory(dir=folder, prefix=".operation-") as stage:
        tmp=Path(stage)/output
        cmd=[binpath,"-b","--threads","2","--disable-autoexec","--python-exit-code","1"]
        if inp:
            cmd.append(str(inp))
        if name in {"geometry_fence_v1", "check_fence_v1", "export_fence_v1"}:
            cmd+=["--python",str(HERE/"geometry_nodes.py"),"--",name,str(tmp),str(posts),str(spacing),str(height)]
        else:
            cmd+=["--python",str(HERE/"blender_ops.py"),"--",name,str(tmp),str(length),color,str(rough),str(metal)]
        done=subprocess.run(cmd,cwd=stage,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                            timeout=90,encoding="utf-8",errors="replace")
        if done.returncode or not tmp.is_file() or tmp.stat().st_size==0:
            print(done.stdout[-2400:],file=sys.stderr)
            raise ValueError("Blender job failed; inspect private stderr")
        # Atomic no-replace publication, including overlapping calls.
        try:
            os.link(tmp,dst)
        except FileExistsError:
            raise ValueError("Checkpoint was already published")
    return {"asset_id":asset,"file":output,"bytes":dst.stat().st_size,
            "report":json.loads(dst.read_text()) if dst.suffix==".json" else None}

def main():
    initialized=False
    for line in sys.stdin.buffer:
        request=None
        try:
            if len(line)>65536:
                raise ValueError("MCP message too large")
            request=json.loads(line)
            if not isinstance(request,dict) or request.get("jsonrpc")!="2.0":
                raise ValueError("Invalid request")
            if "id" not in request:
                continue
            method=request.get("method"); args=request.get("params",{})
            if method=="initialize":
                wanted=args.get("protocolVersion")
                result={"protocolVersion":wanted if wanted in VERSIONS else "2025-06-18",
                        "capabilities":{"tools":{}},"serverInfo":{"name":"livs-blender","version":"0.2.0"}}
                initialized=True
            elif method=="ping":
                result={}
            elif not initialized:
                raise ValueError("Initialize the MCP session first")
            elif method=="tools/list":
                result={"tools":tool_list()}
            elif method=="tools/call":
                try:
                    result={"content":[{"type":"text","text":json.dumps(execute(args.get("name"),args.get("arguments",{})))}],"isError":False}
                except (ValueError,OSError,subprocess.TimeoutExpired) as e:
                    result={"content":[{"type":"text","text":str(e)}],"isError":True}
            else:
                print(json.dumps({"jsonrpc":"2.0","id":request["id"],"error":{"code":-32601,"message":"Method not found"}}),flush=True)
                continue
            ans={"result":result}
        except (ValueError,AttributeError,KeyError,TypeError):
            ans={"error":{"code":-32600,"message":"Invalid request"}}
        print(json.dumps({"jsonrpc":"2.0","id":request.get("id") if isinstance(request,dict) else None,**ans}),flush=True)

if __name__=="__main__":
    main()
