import json,numpy as np
from pathlib import Path
from run import geometry,unit
from cell_moments import moments,B,W
P=Path(__file__).parent;rows=[]
for l in [2,3,4,5]:
 m=geometry(l,1250000);p=m['p'];ids=np.r_[m['a'],m['b']];a=p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1));N=len(p)
 qold=moments(m);area=np.zeros(N);M1=np.zeros((N,3));M2=np.zeros((N,3,3));M3=np.zeros((N,3,3,3));ab=unit(a+b);bc=unit(b+c);ca=unit(c+a)
 # independent one-level geodesic subdivision, same quadrature, aggregate all four subtriangles
 for u,v,w in [(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)]:
  raw=B[:,0,None,None]*u+B[:,1,None,None]*v+B[:,2,None,None]*w;norm=np.linalg.norm(raw,axis=-1);q=raw/norm[...,None];jac=abs(np.sum(u*np.cross(v,w),axis=1))[None,:]/norm**3;ww=W[:,None]*jac
  np.add.at(area,ids,ww.sum(axis=0));np.add.at(M1,ids,np.einsum('qt,qti->ti',ww,q));np.add.at(M2,ids,np.einsum('qt,qti,qtj->tij',ww,q,q));np.add.at(M3,ids,np.einsum('qt,qti,qtj,qtk->tijk',ww,q,q,q))
 M1/=area[:,None];M2/=area[:,None,None];M3/=area[:,None,None,None];ex=m['A']/m['R']**2;row=dict(level=l,cells=N,unsubdivided=qold[3],subdivided_area_relative_max=float(np.max(abs(area-ex)/ex)),subdivided_area_global_relative=float(abs(area.sum()-4*np.pi)/(4*np.pi)),moment1_max_abs=float(np.max(abs(M1-qold[0]))),moment2_max_abs=float(np.max(abs(M2-qold[1]))),moment3_max_abs=float(np.max(abs(M3-qold[2]))));rows.append(row);print(row,flush=True)
(P/'QUADRATURE-CHECKS.json').write_text(json.dumps(rows,indent=2)+'\n')
