"""Counterfactual for the outer tarsal support, on the outside of variant C."""
import sys
from pathlib import Path
import json
import argparse
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import layer

primary=layer.select

def soften(p,candidate):
    from portrait import eye_uv, aperture, HEAD_ADVANCE, plane, lens, RY, RZ
    from supports import globe
    from field import gate, g
    ids,delta=primary(p,'C')
    x,y,z=p[ids].T
    y -= HEAD_ADVANCE
    u,v=eye_uv(x,z)
    d=y-globe(u,v)
    w=y-plane(u,v)-lens(u,v)
    r=aperture(u,np.sign(x))[2]
    # Ease the outer face only, between the front of the tarsus and skin.
    ctrl=.108*g((r-.896)/.046)*gate(d,1.40,4.45)*gate(r,.773,.814)*gate(r,.987,.942)
    k=ctrl>0.
    dv=delta[:,2]*(1.-ctrl)
    w2=np.sqrt(np.maximum(0.,w*w+(RY/RZ)**2*(v*v-(v+dv)**2)))
    dy=(w2-np.abs(w)+plane(u,v+dv)-plane(u,v)+lens(u,v+dv)-lens(u,v))*gate(d,9.68,2.78)
    print('Control count',int(k.sum()),'max rise mm',float(np.max(dv-delta[:,2])),flush=True)
    delta[k,1]=dy[k]
    delta[k,2]=dv[k]
    return ids,delta

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('f01',type=Path)
    ap.add_argument('surface',type=Path)
    ap.add_argument('output',type=Path)
    cfg=ap.parse_args()
    layer.select=soften
    layer.create(cfg.f01.resolve(),cfg.surface,cfg.output,'D')
    target=cfg.output/'layer.json'
    info=json.loads(target.read_text())
    info['refine_sha256']=layer.digest(Path(__file__))
    target.write_text(json.dumps(info,indent=2)+'\n')
