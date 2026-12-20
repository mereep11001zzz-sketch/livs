"""Integration smoke through MCP stdio, not direct calls to the server."""
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
from tempfile import TemporaryDirectory

with TemporaryDirectory() as dest:
    proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name("server.py"))],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,
        env=dict(os.environ,LIVS_MCP_ROOT=dest))
    def call(i,method,params=None):
        proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":method,"params":params or {}})+"\n")
        proc.stdin.flush()
        response=json.loads(proc.stdout.readline())
        assert response["id"]==i and "result" in response,response
        return response["result"]
    try:
        assert call(1,"initialize",{"protocolVersion":"2025-06-18"})["capabilities"]=={"tools":{}}
        names={tool["name"] for tool in call(2,"tools/list")["tools"]}
        assert {"model_blockout","define_bones","bind_rig","shade_pbr","inspect_rig",
                "export_glb","inspect_approved"} <= names
        def job(i,name,asset="demo",**extras):
            return call(i,"tools/call",{"name":name,"arguments":{"asset_id":asset,**extras}})
        assert job(3,"model_blockout","../outside")["isError"]
        assert job(4,"bind_rig")["isError"]
        assert not job(5,"model_blockout",length_m=0.8)["isError"]
        assert job(6,"model_blockout")["isError"]
        for i,name in enumerate(("define_bones","bind_rig","inspect_rig","shade_pbr","export_glb"),7):
            result=job(i,name)
            assert not result["isError"],result
        report=json.loads((Path(dest)/"demo/inspection.json").read_text())
        assert report["weight_sums_ok"] and report["max_bend_displacement_m"]>0.01
        assert (Path(dest)/"demo/asset.glb").read_bytes()[:8]==b"glTF\x02\x00\x00\x00"
        print("PASS MCP initialize/list → mesh → bones → rig → deformation inspection → GLB")
        print(json.dumps(report))
        godot=os.environ.get("LIVS_GODOT")
        if godot:
            project=Path(dest)/"verify"
            project.mkdir()
            (project/"project.godot").write_text('config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
            shutil.copyfile(Path(dest)/"demo/asset.glb",project/"asset.glb")
            shutil.copyfile(Path(__file__).with_name("verify_game.gd"),project/"verify_game.gd")
            subprocess.run([godot,"--headless","--path",str(project),"--import"],check=True,timeout=90,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            game=subprocess.check_output([godot,"--headless","--path",str(project),
                "--script","res://verify_game.gd"],stderr=subprocess.STDOUT,text=True,timeout=45)
            assert "LIVS_MCP_GODOT_PASS" in game,game
            print("PASS GLB reimport, bones, animation and PBR in Godot")
        else:
            print("Godot import NOT_RUN (set LIVS_GODOT)")
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
