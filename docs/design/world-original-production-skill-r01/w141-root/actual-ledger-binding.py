"""Read-only static output from new verified actual SQLite state; exact source fixture."""
import importlib.util, json, math, sys, tempfile, struct, hashlib, copy
from pathlib import Path
P=Path(__file__).resolve().parent
root=P.parent
spec=importlib.util.spec_from_file_location("bind",P/"bind-static-state-r1.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
sys.path.insert(0,str(root/"w141-ledger"));import door_ledger as d
asset=(root/"w141-asset-aligned/FX01/asset.glb").read_bytes()
original=(root/"w141-asset/FX01/asset.glb").read_bytes()
assert m.sha(asset)==m.PIN
def canonical(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def get_points(doc,buf,node):
    mesh=doc["meshes"][node["mesh"]];assert len(mesh["primitives"])==1
    acc=doc["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]];bv=doc["bufferViews"][acc["bufferView"]]
    assert (acc["componentType"],acc["type"],bv.get("buffer",0))==(5126,"VEC3",0) and "sparse" not in acc
    offset=bv.get("byteOffset",0)+acc.get("byteOffset",0);stride=bv.get("byteStride",12)
    return [struct.unpack_from("<fff",buf,offset+i*stride) for i in range(acc["count"])]
def bounds(points):return [[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]
def close(a,b):return all(abs(x-y)<1e-6 for x,y in zip(a,b))
def footprint(b):
    doc,buf=m.read(b); idx=m.scene(doc);out={}
    for base in m.BIND.values():
        pts=get_points(doc,buf,doc["nodes"][idx[base+"-leaf"]]);bb=bounds(pts)
        out[base]={"bounds":bb,"pass":close(bb[0],[0,0,-.02]) and close(bb[1],[.95,2.05,.02])}
    return out
def from_verified(report):
    s=report["state"]
    if (s["world_id"],s["branch_id"])!=("world:w131-fixture","branch:main") or s["door_contract_sha256"]!="612c17718f0521342c9c007ddb5c4a3ece2687eb5974c6dbc5bed1b29706313e":raise ValueError("scope")
    if hashlib.sha256(canonical(s)).hexdigest()!=report["state_hash"]:raise ValueError("state hash")
    if set(s["doors"])!=set(m.BIND):raise ValueError("door IDs")
    inst=[]
    for ident,v in sorted(s["doors"].items()):
        base=m.BIND[ident];x,z=m.ORIG[base][0],m.ORIG[base][2]
        if v["design_id"]!="FX01" or v["hinge_mm"]!=[int(x*1000),int(-z*1000)]:raise ValueError("design/place")
        inst.append({"id":ident,"angle_deg":v["angle_deg"],"revision":v["revision"]})
    raw,r=m.bind(asset,{"asset_sha256":m.PIN,"instances":inst})
    r.update(ledger_state_hash=report["state_hash"],ledger_head_hash=report["head_hash"],ledger_seq=report["seq"],ledger_world=s["world_id"],ledger_branch=s["branch_id"])
    doc,buf=m.read(raw);idx=m.scene(doc)
    # Direct transform from emitted quaternion vs independent expected rectangle vertices.
    for ident,base in m.BIND.items():
        pt=get_points(doc,buf,doc["nodes"][idx[base+"-leaf"]]); q=doc["nodes"][idx[base+"-hinge"]]["rotation"]
        _,qy,_,qw=q
        rot=[[1-2*qy*qy,0,2*qy*qw],[0,1,0],[-2*qy*qw,0,1-2*qy*qy]]
        origin=m.ORIG[base]
        actual=[tuple(sum(rot[i][j]*v[j] for j in range(3))+origin[i] for i in range(3)) for v in pt]
        t=math.radians(s["doors"][ident]["angle_deg"]);c,si=math.cos(t),math.sin(t)
        corners=[(origin[0]+c*x+si*z,y,origin[2]-si*x+c*z) for x in (0,.95) for y in (0,2.05) for z in (-.02,.02)]
        dist=max(max(min(math.dist(a,b) for b in corners) for a in actual),max(min(math.dist(a,b) for a in actual) for b in corners))
        assert dist<1e-6
        r["markers"][ident]["world_mesh_corner_max_error_m"]=dist
    return raw,r
a=d.A; b=d.B
def command(r,who,i,v,rev):return d.cmd(r,who,"set_door_angle",{"door_id":i,"target_deg":v,"expected_revision":rev},0)
with tempfile.TemporaryDirectory() as td:
    f=Path(td)/"actual.sqlite"; d.create(f)
    initial=d.verify(f); raw,init=from_verified(initial);(P/"actual-initial-0-0.glb").write_bytes(raw)
    expected=[("open",d.AYA,a,90,0,"accepted"),("close",d.AYA,a,0,1,"accepted"),("unauthB",d.AYA,b,90,0,"denied"),("unauthA",d.TOMO,a,90,2,"denied"),("openA2",d.REN,a,90,2,"accepted")]
    reports=[]
    for r,who,i,v,rev,e in expected:
        pre=d.verify(f);result=d.submit(f,command(r,who,i,v,rev));assert result["status"]==e
        post=d.verify(f);raw,record=from_verified(post);reports.append({"result":result,"static":record})
        if e=="denied":
            assert pre["state_hash"]==post["state_hash"]
            assert from_verified(pre)[0]==raw
    snap=d.verify(f)
    wanted=json.loads((root/"w141-ledger/A-open-B-closed-state.json").read_text())
    assert wanted==snap
    # Field-level invalid mutations must be rejected, including shape identity.
    negatives=[]
    for label,mut in [
        ("state content tamper",lambda v:v["state"]["doors"][a].update(angle_deg=0)),
        ("foreign world",lambda v:v["state"].update(world_id="fake")),
        ("foreign branch",lambda v:v["state"].update(branch_id="fake")),
        ("wrong design",lambda v:v["state"]["doors"][a].update(design_id="bad")),
        ("wrong location",lambda v:v["state"]["doors"][a].update(hinge_mm=[99,0])),
        ("missing door",lambda v:v["state"]["doors"].pop(b))
    ]:
        s=copy.deepcopy(snap);mut(s)
        if label!="state content tamper":s["state_hash"]=hashlib.sha256(canonical(s["state"])).hexdigest()
        try:from_verified(s)
        except ValueError:negatives.append(label)
        else:raise AssertionError(label)
    aligned=footprint(asset);old=footprint(original)
    assert all(x["pass"] for x in aligned.values()) and not any(x["pass"] for x in old.values())
    raw,r=from_verified(snap);(P/"actual-final-90-0.glb").write_bytes(raw)
    (P/"actual-ledger-adapter-result.json").write_text(json.dumps({"scope":"offline actual new fixture SQLite execution -> static aligned GLB, not graphics/engine runtime","source_state_matches_saved":True,"old_geometry_rejected":old,"aligned_geometry":aligned,"initial":init,"operations":reports,"final":r,"rejected":negatives},indent=2)+"\n")
    print("actual 5 events and saved hash match; A=90 B=0; geometry footprint aligned, six rejection tests")
