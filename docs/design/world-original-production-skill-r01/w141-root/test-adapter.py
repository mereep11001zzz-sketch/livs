import importlib.util, json, copy
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("bind",P/"bind-static-state.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
b=(P.parent/"w141-asset/FX01/asset.glb").read_bytes()
ids=list(m.BIND)
def state(a,b):
    return {"asset_sha256":m.PIN,"instances":[{"id":ids[0],"angle_deg":a,"revision":1},{"id":ids[1],"angle_deg":b,"revision":0}]}
rows=[]
for a,beta in [(0,0),(90,0),(0,90),(45,0),(0,45),(37,81),(90,90)]:
    s=state(a,beta);o,r=m.bind(b,s);o2,_=m.bind(b,s);assert o==o2
    assert [r["markers"][i]["angle_deg"] for i in ids]==[a,beta]
    rows.append({"test":f"static {a}/{beta}","result":"PASS","report":r})
    if (a,beta) in [(0,0),(90,0)]:
        (P/f"synthetic-state-{a}-{beta}.json").write_text(json.dumps(s,indent=2)+"\n")
        (P/f"synthetic-pose-{a}-{beta}.glb").write_bytes(o)
s=state(90,0);bad=[]
for key,mut in [
    ("wrong revision",lambda s:s.update(asset_sha256="0"*64)),
    ("duplicate",lambda s:s["instances"].append(s["instances"][0])),
    ("missing",lambda s:s["instances"].pop()),
    ("wrong ID",lambda s:s["instances"][0].update(id="fake")),
    ("negative angle",lambda s:s["instances"][0].update(angle_deg=-1)),
    ("float angle",lambda s:s["instances"][0].update(angle_deg=90.0)),
    ("boolean revision",lambda s:s["instances"][0].update(revision=True)),
    ("negative revision",lambda s:s["instances"][0].update(revision=-1))
]:
    q=copy.deepcopy(s);mut(q)
    try:m.bind(b,q)
    except ValueError: rows.append({"test":key,"result":"PASS"})
    else:raise AssertionError(key)
try:m.bind(b[:-1]+bytes([b[-1]^1]),s)
except ValueError:rows.append({"test":"asset byte tamper","result":"PASS"})
else:raise AssertionError("tamper")
# Detect actual exported geometry vs separately defined ledger dimensions; do not collapse the distinction.
source=json.loads((P.parent/"w141-asset/FX01/source-truth.json").read_text())
points=[p for t in source["nodes"]["FX01-A-leaf"]["triangles"] for p in t["xyz"]]
mesh_width=[min(p[1] for p in points)*1000,max(p[1] for p in points)*1000]
ledger=json.loads((P.parent/"w141-ledger/acceptance.json").read_text())["fixture"]["leaf_rectangle_hinge_relative_mm"]["thickness"]
rows.append({"test":"visual asset vs collision thickness/offset","result":"FAIL_FOR_INTEGRATION","authored_blender_depth_mm":mesh_width,"ledger_plane_mm":ledger,"note":"45mm one-sided vs 40mm centered; cannot assert same collision volume"})
(P/"adapter-tests.json").write_text(json.dumps({"author_only":True,"tests":rows},indent=2)+"\n")
print(len(rows)-1,"PASS, 1 real cross-lane geometry mismatch")
