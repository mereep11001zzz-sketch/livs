"""Offline diagnostic: exact FX01 original binary + explicit actual instance state.
Not a general importer, renderer, collision or live simulation."""
import argparse, copy, hashlib, json, math, struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
PIN="de50fa86a0392f31fddaa4e8773e54425d8ae80f087ad464982d26e69f168543"
BIND={"object:w141-fx01-A":"FX01-A","object:w141-fx01-B":"FX01-B"}
ORIG={"FX01-A":[0,0,0],"FX01-B":[3,0,0]}
def sha(b): return hashlib.sha256(b).hexdigest()
def strict_json(b):
    def hook(pairs):
        d={}
        for k,v in pairs:
            if k in d: raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=hook,parse_constant=lambda s: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
def read(b):
    if len(b)<28 or struct.unpack_from("<4sII",b)!= (b"glTF",2,len(b)): raise ValueError("GLB header")
    j,kind=struct.unpack_from("<II",b,12)
    if kind!=0x4E4F534A or j%4 or j+28>len(b): raise ValueError("GLB JSON")
    d=strict_json(b[20:20+j])
    n,k=struct.unpack_from("<II",b,20+j)
    if k!=0x004E4942 or n%4 or 28+j+n!=len(b): raise ValueError("GLB BIN")
    return d,b[28+j:]
def write(d,binb):
    j=json.dumps(d,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    j+=b" "*(-len(j)%4)
    return struct.pack("<4sII",b"glTF",2,28+len(j)+len(binb))+struct.pack("<II",len(j),0x4E4F534A)+j+struct.pack("<II",len(binb),0x004E4942)+binb
def near(a,b,tol=1e-6):
    return len(a)==len(b) and all(abs(x-y)<=tol for x,y in zip(a,b))
def scene(d):
    nodes=d["nodes"]; index={n["extras"]["assetId"]:i for i,n in enumerate(nodes)}
    if len(index)!=8 or len(nodes)!=8: raise ValueError("node identity")
    for base in BIND.values():
        i=index[base]; h=index[base+"-hinge"]; l=index[base+"-latch"]; leaf=index[base+"-leaf"]
        if nodes[i]["children"]!=[h] or set(nodes[h]["children"])!={l,leaf}: raise ValueError("hierarchy")
        if not near(nodes[i].get("translation",[0,0,0]),ORIG[base]): raise ValueError("origin")
        if not near(nodes[l]["translation"],[.95,1,0]): raise ValueError("latch")
    if set(d["scenes"][d["scene"]]["nodes"])!={index[b] for b in BIND.values()}: raise ValueError("root scene")
    return index
def normalize(state):
    if set(state)!={"asset_sha256","instances"} or state["asset_sha256"]!=PIN: raise ValueError("asset revision")
    seen={}
    for i in state["instances"]:
        if set(i)!={"id","angle_deg","revision"} or i["id"] not in BIND or i["id"] in seen: raise ValueError("state identity")
        if type(i["angle_deg"]) is not int or not 0<=i["angle_deg"]<=90 or type(i["revision"]) is not int or i["revision"]<0: raise ValueError("state value")
        seen[i["id"]]=i
    if set(seen)!=set(BIND): raise ValueError("missing instance")
    return seen
def bind(blob,state):
    if sha(blob)!=PIN: raise ValueError("asset pin")
    d,b=read(blob); idx=scene(d); st=normalize(state)
    d2=copy.deepcopy(d)
    for ident,base in BIND.items():
        a=math.radians(st[ident]["angle_deg"])/2
        d2["nodes"][idx[base+"-hinge"]]["rotation"]=[0,math.sin(a),0,math.cos(a)]
    raw=write(d2,b); check,b2=read(raw)
    if b2!=b: raise ValueError("binary modified")
    allowed={idx[x+"-hinge"] for x in BIND.values()}
    if any(n!=m for k,(n,m) in enumerate(zip(d["nodes"],check["nodes"])) if k not in allowed): raise ValueError("unrelated node")
    if {k:v for k,v in d.items() if k!="nodes"}!={k:v for k,v in check.items() if k!="nodes"}: raise ValueError("unrelated asset metadata")
    markers={}
    for ident,base in BIND.items():
        root,hinge,latch=(check["nodes"][idx[n]] for n in [base,base+"-hinge",base+"-latch"])
        x,y,z=latch["translation"]; qx,qy,qz,qw=hinge["rotation"]
        # independent direct quaternion rotation of authored latch point (not supplied marker formula).
        c=[qy*z-qz*y,qz*x-qx*z,qx*y-qy*x]
        c2=[qy*c[2]-qz*c[1],qz*c[0]-qx*c[2],qx*c[1]-qy*c[0]]
        p=[v+2*qw*a+2*b for v,a,b in zip([x,y,z],c,c2)]
        theta=math.radians(st[ident]["angle_deg"])
        expected=[.95*math.cos(theta),1,-.95*math.sin(theta)]
        if not near(p,expected): raise ValueError("marker mismatch")
        markers[ident]={"node":base,"angle_deg":st[ident]["angle_deg"],"revision":st[ident]["revision"],"hinge_relative_m":p,"world_m":[a+b for a,b in zip(root.get("translation",[0,0,0]),p)]}
    return raw,{"source_sha256":PIN,"output_sha256":sha(raw),"geometry_buffer_sha256":sha(b),"markers":markers,"scope":"static pose binding only; collision geometry mismatch; no engine or live display"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("asset");p.add_argument("state");p.add_argument("output");p.add_argument("report")
    a=p.parse_args()
    out,rep=bind(Path(a.asset).read_bytes(),strict_json(Path(a.state).read_bytes()))
    Path(a.output).write_bytes(out);Path(a.report).write_text(json.dumps(rep,indent=2)+"\n")
