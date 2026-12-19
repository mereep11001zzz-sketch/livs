"""Independent checks from the submitted Win64 logs and archives. Standard Python 3."""
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile

if not __debug__:
    raise RuntimeError("Assertions must be enabled")
root = Path(__file__).resolve().parent
ev = root / "evidence"
dist = root / "dist"
manifest = dist/"LIVS-P1-LAB.05-Win64.json"
def read(path):
    return json.loads(path.read_bytes())

def entry(data):
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}

def near(x,y,tol=2e-5):
    return abs(x-y)<tol

def geom(a,b):
    return math.dist(a,b)<2e-5

def camera(x):
    return [x[k] for k in ("camera","axis","offset","size","zoom","orbit","light","view")]

m = read(manifest)
assert m["source"]=="2f069691978376ed517cf828a51db59ac40b517f"
assert m["build"]=="P1-LAB.05" and m["godot"].startswith("4.5.1.stable")
path = manifest.with_suffix(".zip")
assert entry(path.read_bytes())==m["zip"]
with ZipFile(path) as z:
    assert sorted(z.namelist())==sorted(m["files"])
    for name,expected in m["files"].items():
        assert entry(z.read(name))==expected
    assert z.read("LIVS.exe")[:2]==b"MZ"
    assert z.read("LIVS.pck")[:4]==b"GDPC"
print("PASS Win64",m["zip"])
with ZipFile(ev/"P1-LAB05-Cloud-Logs.zip") as z:
    assert z.testzip() is None
    found = [name for name in z.namelist() if name.endswith(manifest.name)]
    assert len(found)==1 and json.loads(z.read(found[0]))==m
    report = "\n".join(z.read(n).decode() for n in z.namelist() if n.endswith(".log"))
    for word in ("P1_COMPARE_SMOKE_PASS","P1_INVALID_PASS","P1_ACTION_CONTACT_PASS","P1_RESTART_PROBE_PASS","WIN64_EXPORT_ONLY",m["source"]):
        assert word in report,word
print("PASS Cloud manifest, source and test markers")

versions = [read(ev/"03-manifest.json"),read(ev/"04-manifest.json"),m,m]
boots = [read(ev/(k+".json")) for k in ("03-run","04-run","05-run","05-restore")]
assert len({b["pid"] for b in boots})==4
for b,v in zip(boots,versions):
    assert b["link_sha256"]==boots[0]["link_sha256"] and b["link_path"]==boots[0]["link_path"]
    assert b["exe"]==boots[0]["exe"] and b["exe"].lower().startswith("d:")
    assert b["exe_sha256"]==v["files"]["LIVS.exe"]["sha256"]
    assert b["pck_sha256"]==v["files"]["LIVS.pck"]["sha256"]
    assert b["build"]==v["build"] and b["exit"]==0 and b["last_event"]=="escape"
    print("PASS launch",b["build"],b["pid"],b["exe"],b["startup_ms"],"ms")
assert len({b["pck_sha256"] for b in boots})==3
assert (ev/"p0-before.log").read_bytes()==(ev/"p0-after.log").read_bytes()
assert (ev/"before.png").read_bytes()==(ev/"after.png").read_bytes()
print("PASS P0 files and shortcut, cursor drawing unchanged")

def records(label,boot):
    lines = [json.loads(line) for line in (ev/(label+".jsonl")).read_bytes().splitlines()]
    draws = [r for r in lines if r["event"]=="draw"]
    assert lines[-1]["event"]=="escape" and lines[-1]["frames"]==len(draws)
    for i,r in enumerate(draws):
        assert r["n"]==i and r["pid"]==boot["pid"] and r["build"]==m["build"]
        assert r["exe"]==boot["exe"].replace(chr(92),"/")
        assert geom(r["shape"],[(1,1,1),(.79,1.13,.85)][r["id"]])
        assert min(r["samples"])>100
        assert abs(min(r["shoe"]))<.0001 and min(r["shoe"])>=-.0001
        if not r["walk"]:
            assert max(r["shoe"])<.0001
    return draws

frames = records("05-run",boots[2])
restored = records("05-restore",boots[3])
def select(stage,v=None,t=None,seq=frames):
    result = [x for x in seq if x["phase"]==stage and (v is None or v==x["id"]) and (t is None or t==x["trial"])]
    assert result,(stage,v,t)
    return result

for i in range(7):
    a,b = [select("view-"+str(i),v)[-1] for v in range(2)]
    assert camera(a)==camera(b) and a["floor"]==b["floor"] and a["view"]==i
    print("PASS view",i,a["n"],b["n"],a["size"])
anchor,drag,wheel,switch,reset = [select(stage)[-1] for stage in ("anchor","drag","wheel","switch","reset")]
assert abs(anchor["orbit"]-drag["orbit"])>.3 and wheel["zoom"]<drag["zoom"]
assert wheel["id"]!=switch["id"] and camera(wheel)==camera(switch) and camera(reset)==camera(anchor)
assert {"drag","wheel","Space+","Tab+","F12+"}<={k for x in frames for k in x["keys"]}

def verify_faces(x):
    c = x["contact"]
    if not c["visible"]:
        return
    tx,ty,tz = c["center"]
    for name,sign in (("left",-1),("right",1)):
        px,py,pz = c[name+"_pad"]
        dy = max(0,min(py+.06,ty+.085)-max(py-.06,ty-.085))
        dz = max(0,min(pz+.1,tz+.075)-max(pz-.1,tz-.075))
        gap = sign*(px-tx)-.107
        assert near(c[name+"_m"],gap) and near(c[name+"_area"],dy*dz)
        # A signed gap along a single axis alone is ambiguous in the negative trial.
        assert not (dy>2e-5 and dz>2e-5 and abs(px-tx)<.107-2e-5),("penetration",x["n"])
        if x["grip"] in (3,4):
            assert abs(gap)<2e-5 and near(dy*dz,.0174)
            assert c["bridge_gap_m"]>0 and c["strut_gap_m"]>0 and c["valid"]
            assert math.dist(c["center"],c["shoulder"])<=.7
    assert near(math.dist(c["center"],c["shoulder"]),c["reach_m"])

for f in frames:
    verify_faces(f)
for v in range(2):
    walk = select("walk",v)
    stop = select("stop",v)
    assert math.dist(walk[0]["floor"],walk[-1]["floor"])>1.4
    assert all(not x["walk"] and geom(x["floor"],stop[-1]["floor"]) for x in stop[1:])
    assert all(max(f["shoe"][side] for f in walk)>.04 for side in (0,1))
    crouch,rise,arm,idle = [select(k,v)[-1] for k in ("crouch","rise","raise","idle")]
    assert crouch["stance"]>.99 and rise["stance"]<.001 and crouch["body_y"]<rise["body_y"]-.025
    assert math.dist(arm["arm"],idle["arm"])>1 and idle["lift"]<.001
    blink = select("blink",v)
    close = min(blink,key=lambda x:x["eye"])
    for side in (-1,1):
        assert any(.15<r["eye"]<.85 and (r["n"]-close["n"])*side>0 for r in blink)
    assert close["eye"]<.12 and blink[-1]["eye"]>.99
    assert select("jaw-open",v)[-1]["mouth"]>2 and select("jaw-close",v)[-1]["mouth"]<.7
    assert any(r["lift"]>.97 and r["stance"]>.97 and r["mouth"]>2 and r["eye"]<.15 for r in select("combined-blink",v))
    print("PASS body",v,"shoe samples",walk[0]["samples"],"blink",close["n"],"drop m",rise["body_y"]-crouch["body_y"])
    for t in range(3):
        stages = [select(k,v,t) for k in ("approach","grip","carry","release","detached")]
        begin,hold,move,fall,end = [s[-1] for s in stages]
        events = [k for s in stages for x in s for k in x["keys"] if k in ["G+","H+"]]
        assert events==["G+","H+","G+","H+"]
        pos = begin["contact"]["center"]
        assert geom(pos,(-.67,.76,1.53) if t==1 else (.48,.76,1.27))
        assert geom(begin["floor"],(-1.15,0,1.01) if t else (0,0,.75))
        if t==2:
            assert hold["grip"]==6 and hold["contact"]["reach_m"]>.7
            for seq in stages:
                assert all(x["grip"] not in (3,4) and geom(x["contact"]["center"],pos) for x in seq)
        else:
            assert hold["grip"]==3 and move["grip"]==4 and end["grip"]==5
            assert geom(hold["contact"]["center"],pos)
            carried = move["contact"]["center"]
            assert geom(carried,[p+d for p,d in zip(pos,(.12,.16,-.08))])
            assert geom(end["contact"]["center"],(carried[0],.085,carried[2]))
            assert math.dist(end["contact"]["hand"],end["contact"]["center"])>.25
            assert all(geom(x["contact"]["center"],end["contact"]["center"]) for x in stages[-1])
            if t:
                assert near(select("grip",v,0)[-1]["contact"]["reach_m"],hold["contact"]["reach_m"])
        c=hold["contact"]
        print("PASS grip",v,t,"frames",[s[-1]["n"] for s in stages],"reach",c["reach_m"],
              "gaps",c["left_m"],c["right_m"],"areas",c["left_area"],c["right_area"])
saved = select("saved")[0]
assert saved["grip"]==3 and saved["save"]=="Saved" and saved["blink"]>0
assert saved["stance"]>.95 and saved["lift"]>.95 and saved["jaw"]>.95
profile = read(ev/"05-save.json")
assert profile==dict(schema=2,variant=1,preset=3,orbit=.513,zoom=.88)
for r in [restored[0],restored[-1]]:
    assert r["id"]==saved["id"] and r["save"]=="Loaded" and camera(r)==camera(saved)
    assert r["grip"]==r["trial"]==0 and max(r["blink"],r["jaw"],r["lift"],r["stance"])<.001
    assert r["eye"]>.99 and r["mode"] and not r["walk"]
assert select("other",seq=restored)[-1]["id"]==0
print("PASS transient save and restart",saved["n"],len(frames),len(restored))
print("Sole support deviation max m",max(abs(min(r["shoe"])) for r in frames))
print("No pad penetration in",len(frames),"recorded frames")
