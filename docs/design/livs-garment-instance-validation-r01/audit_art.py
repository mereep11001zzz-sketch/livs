"""Independent comparisons of Blender outputs, selected SQLite editions and measured sections."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

from measure import Checks, demand, read, save
import wardrobe as w

HERE = Path(__file__).resolve().parent
SERVER = HERE.parents[2]/"tools/cloud/mcp/server.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_mcp(art, expected):
    reqs = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"}]
    keys = sorted(expected)
    with tempfile.TemporaryDirectory(prefix="garment-") as td:
        for i, key in enumerate(keys):
            # This filename is the standard MCP input slot. It grants no art approval.
            folder = Path(td)/key.lower()
            folder.mkdir()
            shutil.copyfile(art/(key+".blend"), folder/"approved.blend")
            reqs.append(dict(id=i+3, method="tools/call", params=dict(
                name="inspect_approved", arguments=dict(asset_id=key.lower()))))
        lines = "".join(w.wire(dict(jsonrpc="2.0", **r))+"\n" for r in reqs)
        p = subprocess.run([sys.executable, "-B", str(SERVER)], text=True,
                           input=lines, capture_output=True, timeout=240,
                           env=dict(os.environ, LIVS_MCP_ROOT=td))
        demand(p.returncode == 0, p.stderr)
        responses = {r["id"]: r["result"] for r in map(json.loads, p.stdout.splitlines())}
        names = [t["name"] for t in responses[2]["tools"]]
        demand("inspect_approved" in names, "MCP inspection unavailable")
        data = {}
        for i, key in enumerate(keys):
            r = responses[i+3]
            demand(not r["isError"], r)
            item = json.loads(r["content"][0]["text"])
            demand(item["report"] == read(Path(td)/key.lower()/"approved-inspection.json"), key)
            table = {name: info["vertices"] for name, info in expected[key]["objects"].items()}
            if key == "layers":
                table["Gauge-400x70"] = 8
            demand(item["report"]["mesh_objects"] == table, item)
            data[key] = item
        return dict(init=responses[1], method="inspect_approved", tools=names, responses=data)


def image_stats(files):
    stats = {}
    for f in sorted(files):
        with Image.open(f) as im:
            im.load()
            demand(im.format == "PNG", f)
            if im.mode == "RGBA":
                a = im.getchannel("A")
                # Visible samples and luminance range in the actual foreground.
                pixels = sum(a.histogram()[128:])
                demand(pixels > 10000 and im.size == (900, 720), f)
                bb = a.getbbox()
                stats[f.stem] = dict(size=im.size, foreground=pixels, bounds=bb,
                                      alpha_sha256=hashlib.sha256(a.tobytes()).hexdigest(),
                                      pixels_sha256=hashlib.sha256(im.tobytes()).hexdigest())
            else:
                demand(im.width >= 1200 and im.height >= 700 and len(im.getbands()) == 3, f)
                stats[f.stem] = dict(size=im.size, rgb=im.getextrema())
    return stats


def analyze(root, scratch, output):
    c = Checks()
    art, ev = root/"art", root/"evidence"
    book = read(ev/"pattern-book.json")
    original = read(art/"built.json")
    opened = read(art/"reopened.json")
    regen = read(scratch/"built.json")
    mcp = read(scratch/"mcp.json") if (scratch/"mcp.json").exists() else inspect_mcp(art, opened)
    save(output/"mcp.json", mcp)
    d = w.open_db(ev/"final.sqlite", readonly=True)
    rows = [dict(r) for r in d.execute("SELECT * FROM version ORDER BY item,edition")]
    d.close()
    keys = {r["item"]+"-"+str(r["edition"]) for r in rows}
    demand(set(book) == keys and set(opened) == keys | {"dent", "layers"}, "coverage")
    geom = {k: opened[k]["objects"][k] for k in keys}
    for row in rows:
        k = row["item"]+"-"+str(row["edition"])
        rec = geom[k]
        demand(rec["maker"] == row["maker"] and rec["source"] == row["command"]
               and rec["design"] == row["design"] and rec["edition"] == row["edition"]
               and rec["item"] == row["item"], k)
    for k in opened:
        demand((art/(k+".blend")).stat().st_size > 0, k)
    err = max(obj["max_error_mm"] for obj in geom.values())
    c.add("B01", original == opened and err <= .05 and len(mcp["responses"]) == len(opened)
          and geom["G01-4"]["mesh_sha256"] == geom["G04-1"]["mesh_sha256"]
          and geom["G01-1"]["mesh_sha256"] == geom["G02-1"]["mesh_sha256"],
          editions=sorted(geom), max_panel_error_mm=err, edited=opened["G01-4"]["objects"]["G01-4"]["design"],
          saved=sha(art/"built.json"), reopened=sha(art/"reopened.json"),
          files={k: sha(art/(k+".blend")) for k in opened})
    pictures = image_stats((root/"renders").glob("*.png"))
    c.add("B02", regen == opened and len(pictures) == 21
          and all(q["foreground"] > 10000 for q in pictures.values()),
          regenerated=sha(scratch/"built.json"), source=sha(art/"built.json"), renders=len(pictures),
          equal_mesh_edition_pairs=[["G01-1", "G02-1"], ["G01-4", "G04-1"]])
    normal, dent = geom["G01-1"], opened["dent"]["objects"]["G01-1"]
    diff = []
    for (a, y0), (b, y1) in zip(normal["section_z_minus320"], dent["section_z_minus320"], strict=True):
        demand(a == b, "section sampling")
        diff.append([a, y0, y1, round(abs(y1-y0), 5)])
    worst = max(diff, key=lambda v: v[3])
    c.add("B03", normal["projection_xz_sha256"] == dent["projection_xz_sha256"]
          and normal["seams_sha256"] == dent["seams_sha256"]
          and normal["mesh_sha256"] != dent["mesh_sha256"] and normal["max_error_mm"] <= .2
          and worst[3] > .2 and abs(worst[3]-8.) <= .05,
          worst_x_y_y_delta=worst, section_z_mm=-320, profile=diff,
          same_front_geometry=normal["projection_xz_sha256"], same_seams=normal["seams_sha256"],
          png_alpha_equal=pictures["G01-1_front"]["alpha_sha256"] == pictures["dent_front"]["alpha_sha256"],
          limit_mm=.2, rejected="dent")
    layered = w.open_db(ev/"layered.sqlite", readonly=True)
    layers = [dict(q) for q in layered.execute("SELECT id,edition,layer,wearer FROM item WHERE place='worn' ORDER BY layer")]
    layered.close()
    contact = opened["layers"]["contact"]
    gaps = [v["gap_mm"] for v in contact["gauge"]]+[contact["layer_mm"], contact["collision_mm"]]
    expected = [4.58, 0., -1.42, 19.32, -.68]
    errors = [abs(a-b) for a, b in zip(gaps, expected, strict=True)]
    c.add("H04", [s["id"] for s in layers] == ["G01", "G03"]
          and [s["layer"] for s in layers] == [0, 1] and all(x["wearer"] == "A" for x in layers)
          and {s["id"]+"-"+str(s["edition"]) for s in layers} == set(opened["layers"]["objects"])
          and max(errors) <= .05, layered_state=layers, evaluated=contact,
          max_gap_error_mm=round(max(errors), 5), method="evaluated solidified Y ray at x=0 z=-320")
    charts = image_stats(ev.glob("*.png"))
    exact = {f"G01-1_{s}" for s in ("front", "right", "left", "back", "top", "bottom", "angle", "detail")}
    exact.update(f"G01-{v}_{s}" for v in range(2, 5) for s in ("front", "angle"))
    exact.update(("G02-1_front", "G03-1_angle", "G04-1_front", "dent_front", "dent_detail",
                  "layers_angle", "layers_cut"))
    demand(set(pictures) == exact, "view inventory")
    c.add("B04", set(charts) == {"01-pattern", "02-edits", "03-layers", "04-local", "05-views", "06-wear"},
          renders=pictures, diagrams=charts)
    save(output/"blender.json", c.results)


if __name__ == "__main__":
    root, scratch = map(Path, sys.argv[1:3])
    if "--inventory" in sys.argv:
        save(scratch/"mcp.json", inspect_mcp(root/"art", read(root/"art/reopened.json")))
    else:
        analyze(root, scratch, root/"evidence")
