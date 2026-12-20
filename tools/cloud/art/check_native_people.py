#!/usr/bin/env python3
"""Validate the two synthetic native skin fixtures, before runtime import."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

FILES=("NativeSyntheticM-M01.glb","NativeSyntheticF-F01.glb")
BONES={"Hips","Spine","Neck","Head"} | {
    f"{part}.{side}" for part in ("Thigh","Shin","Foot","UpperArm","Forearm","Hand") for side in "LR"
}

def need(condition, message):
    if not condition:
        raise ValueError(message)

def inspect(path):
    data=path.read_bytes()
    need(len(data)>=28 and struct.unpack_from("<4sII",data)==(b"glTF",2,len(data)), "wrong header")
    length,typ=struct.unpack_from("<I4s",data,12)
    need(typ==b"JSON" and length+28 <= len(data),"JSON missing")
    doc=json.loads(data[20:20+length])
    size,kind=struct.unpack_from("<I4s",data,20+length)
    need(kind==b"BIN\x00" and 28+length+size==len(data),"embedded BIN missing")
    raw=data[28+length:]
    need(len(doc["buffers"])==1 and "uri" not in doc["buffers"][0], "embedded buffers required")
    need(not doc.get("animations") and not doc.get("extensionsRequired") and not doc.get("images"), "unexpected import dependency")
    nodes=doc["nodes"]
    skinned=[n for n in nodes if "skin" in n and "mesh" in n]
    need(len(skinned)==1 and len(doc["skins"])==1,"exactly one skinned mesh expected")
    node=skinned[0]
    skin=doc["skins"][node["skin"]]
    joint_names={nodes[j].get("name") for j in skin["joints"]}
    need(joint_names==BONES,"incorrect bone contract")
    accessors=doc["accessors"]
    bind=accessors[skin["inverseBindMatrices"]]
    need(bind["type"]=="MAT4" and bind["count"]==16 and bind["componentType"]==5126,"invalid bind contract")
    colored=[]
    bounds=[]
    weighted=0
    blended=0
    def read(aid, lanes, names):
        a=accessors[aid]
        v=doc["bufferViews"][a["bufferView"]]
        fmt="<"+str(lanes)+names[a["componentType"]]
        stride=v.get("byteStride",struct.calcsize(fmt))
        off=v.get("byteOffset",0)+a.get("byteOffset",0)
        return (struct.unpack_from(fmt,raw,off+i*stride) for i in range(a["count"]))
    for p in doc["meshes"][node["mesh"]]["primitives"]:
        a=p["attributes"]
        need(p.get("mode",4)==4 and "indices" in p and {"POSITION","NORMAL","JOINTS_0","WEIGHTS_0"} <= set(a), "missing skin features")
        need(all(accessors[a[key]]["count"]==accessors[a["POSITION"]]["count"] for key in ("JOINTS_0","WEIGHTS_0")), "unaligned skin inputs")
        positions=accessors[a["POSITION"]]
        bounds.append((positions["min"],positions["max"]))
        need("material" in p,"color fixture lost its material")
        m=doc["materials"][p["material"]]["pbrMetallicRoughness"]
        colored.append(m.get("baseColorFactor",[1,1,1,1]))
        joints=read(a["JOINTS_0"],4,{5121:"B",5123:"H",5125:"I"})
        weights=read(a["WEIGHTS_0"],4,{5126:"f"})
        for ids,ws in zip(joints,weights):
            need(all(0<=i<16 for i in ids) and all(0<=w<=1 for w in ws) and abs(sum(ws)-1)<2e-5,"bad joint/weight input")
            blended+=int(sum(w>1e-6 for w in ws)>1)
            weighted+=1
    need(len(colored)>=6 and blended>40, "no material variation or genuine multibone weighting")
    lo=[min(b[0][i] for b in bounds) for i in range(3)]
    hi=[max(b[1][i] for b in bounds) for i in range(3)]
    need(0<=lo[1]<.001 and 1.5<hi[1]<2.0 and lo[2]<0<hi[2],"expected meter scale, Y-up and ground")
    return {"file":path.name,"sha256":hashlib.sha256(data).hexdigest(),"joint_count":len(joint_names),
            "expanded_vertices":weighted,"blended_vertices":blended,"bounds_m":[lo,hi],
            "material_variants":colored}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    m,f=(inspect(args.directory / name) for name in FILES)
    need(m["bounds_m"][1][1]-f["bounds_m"][1][1]>.09,"independent height expected")
    need(m["sha256"]!=f["sha256"] and m["material_variants"]!=f["material_variants"],"independent fixture expected")
    print(json.dumps({"status":"PASS","scope":"GLB authoring contract, not native rendering or art approval","assets":[m,f]},indent=2))

if __name__=="__main__":
    main()

