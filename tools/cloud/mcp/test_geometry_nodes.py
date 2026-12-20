#!/usr/bin/env python3
"""Exercise versioned fence recipe over actual stdio; validates static GLB v1."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

MCP = Path(__file__).resolve().parent
sys.path.insert(0, str(MCP.parent))
from art_glb import inspect_glb


def smoke(root):
    with subprocess.Popen([sys.executable, "-B", str(MCP / "server.py")],
                          env={**os.environ, "LIVS_MCP_ROOT": str(root)},
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf-8") as proc:
        seq = 0

        def request(method, params=None):
            nonlocal seq
            seq += 1
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": seq, "method": method, "params": params or {}}) + "\n")
            proc.stdin.flush()
            body = json.loads(proc.stdout.readline())
            assert body["id"] == seq, body
            return body["result"]

        def run(name, asset, error=False, **params):
            result = request("tools/call", {"name": name, "arguments": {"asset_id": asset, **params}})
            assert result["isError"] == error, result
            content = result["content"][0]["text"]
            return content if error else json.loads(content)

        try:
            request("initialize", {"protocolVersion": "2025-06-18"})
            names = {x["name"] for x in request("tools/list")["tools"]}
            assert {"model_blockout", "define_bones", "bind_rig", "shade_pbr", "inspect_rig",
                    "export_glb", "inspect_approved"} <= names
            assert "outside v1 limits" in run("geometry_fence_v1", "bad_range", error=True, posts=13)
            assert "extra parameters" in run("geometry_fence_v1", "bad_injection", error=True, python="no")
            for asset, arguments in (("base", {}), ("duplicate", {}),
                                     ("height_only", {"height_m": 1.25}),
                                     ("count_only", {"posts": 6}),
                                     ("spacing_only", {"spacing_m": 0.9})):
                run("geometry_fence_v1", asset, **arguments)
            reports = {asset: run("check_fence_v1", asset)["report"]
                       for asset in ("base", "duplicate", "height_only", "count_only", "spacing_only")}
            base = reports["base"]
            assert base["geometry_sha256"] == reports["duplicate"]["geometry_sha256"]
            assert reports["height_only"]["bounds_m"][1] == [base["bounds_m"][1][0], base["bounds_m"][1][1], 1.25]
            assert reports["height_only"]["bounds_m"][0] == base["bounds_m"][0]
            assert reports["height_only"]["vertices"] == base["vertices"]
            assert reports["count_only"]["vertices"] == base["vertices"] + 16
            assert reports["count_only"]["bounds_m"][1][1:] == base["bounds_m"][1][1:]
            assert reports["spacing_only"]["vertices"] == base["vertices"]
            assert reports["spacing_only"]["bounds_m"][1] == [2.76, *base["bounds_m"][1][1:]]
            assert len({reports[k]["geometry_sha256"] for k in reports if k != "duplicate"}) == 4
            assert "already exists" in run("geometry_fence_v1", "base", error=True)
            exports = {}
            for key in ("base", "duplicate", "height_only", "count_only", "spacing_only"):
                run("export_fence_v1", key)
                exports[key] = inspect_glb(root / key / "fence-v1.glb")
                assert exports[key]["mesh_nodes"] == {"LIVS_Fence": 1}
            return {"status": "PASS", "saved_editable_checkpoint": True, "variants": reports, "glb": exports,
                    "guardrails": ["range", "reject script field", "no overwrite", "legacy seven names"]}
        finally:
            proc.stdin.close()
            proc.wait(timeout=15)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="livs-gn-smoke-") as tmp:
        print(json.dumps(smoke(Path(tmp)), ensure_ascii=False, indent=2))
