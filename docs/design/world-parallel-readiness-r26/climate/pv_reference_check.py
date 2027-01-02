"""Independent locked spectral field: mean pointwise PV vs circulation/mean depth.
No LIVS dynamics or pressure geometry solve. Distinct diagnostics, not gate replacement.
"""
import json,sys
from pathlib import Path
import numpy as np
from spectral import Spectral,C,axis,S
from cell_reference import FastEval
from cell_moments import B,W
from run import geometry,unit
P=Path(__file__).parent;name=sys.argv[1];ref=Spectral(24);r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);coef=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);fast=FastEval(ref,coef);der=fast.spline.derivative();modes=np.arange(ref.L+1);fac=np.where(modes==0,1.,2.)
def evaluate(p,gradient=False):
 th=np.arccos(np.clip(p[:,2],-1,1));la=np.arctan2(p[:,1],p[:,0]);out=np.empty((len(p),4));g=np.empty((len(p),4,3)) if gradient else None
 for i in range(0,len(p),4096):
  sl=slice(i,i+4096);phase=np.exp(1j*la[sl,None,None]*modes[None,None,:])*fac;z=fast.spline(th[sl]);out[sl]=np.sum((z*phase).real,axis=2)
  if gradient:
   dt=np.sum((der(th[sl])*phase).real,axis=2);dl=np.sum((z*phase*(1j*modes)).real,axis=2);sn=np.maximum(np.sin(th[sl]),1e-12);et=np.stack([np.cos(th[sl])*np.cos(la[sl]),np.cos(th[sl])*np.sin(la[sl]),-np.sin(th[sl])],axis=1);el=np.stack([-np.sin(la[sl]),np.cos(la[sl]),0*la[sl]],axis=1);g[sl]=dt[...,None]*et[:,None,:]+dl[...,None]*el[:,None,:]/sn[:,None,None]
 return (out,g) if gradient else out
rng=np.random.default_rng(8721);pp=unit(rng.normal(size=(512,3)));a,ga=evaluate(pp,True);b,gb=ref.evaluate(coef,pp,True);err=dict(value_linf=float(np.max(abs(a-b.T))),gradient_linf=float(np.max(abs(ga-np.moveaxis(gb,0,1)))));assert err['gradient_linf']<1e-5,err
runs=[];R=1250000
for l in (2,3,4,5):
 m=geometry(l,R);p=m['p'];ids=np.r_[m['a'],m['b']];a=p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1));N=len(p)
 raw=B[:,0,None,None]*a+B[:,1,None,None]*b+B[:,2,None,None]*c;nr=np.linalg.norm(raw,axis=-1);q=raw/nr[...,None];jac=abs(np.sum(a*np.cross(b,c),axis=1))[None,:]/nr**3;w=W[:,None]*jac;area=np.bincount(ids,weights=w.sum(axis=0),minlength=N);qf=q.reshape(-1,3);v,g=evaluate(qf,True);h=v[:,0];curl=np.stack([g[:,3,1]-g[:,2,2],g[:,1,2]-g[:,3,0],g[:,2,0]-g[:,1,1]],axis=1);z=np.sum(curl*qf,axis=1)+2*S*(qf@axis);pv=z/h/R
 avg=lambda x:np.bincount(ids,weights=np.sum(w*x.reshape(7,-1),axis=0),minlength=N)/area
 mp=avg(pv);mh=avg(h);mz=avg(z)/R;ratio=mz/mh
 # independent edge circulation ratio as in prior mean reference, verify quadrature closure vs area integral
 x,gq=np.polynomial.legendre.leggauss(8);mi=unit(m['q0']+m['q1']);n=unit(p[m['b']]-p[m['a']]);t=np.cross(mi,n);ang=x[:,None]*m['theta'][None,:]/2;qp=np.cos(ang)[...,None]*mi+np.sin(ang)[...,None]*t;tan=-np.sin(ang)[...,None]*mi+np.cos(ang)[...,None]*t;u=evaluate(qp.reshape(-1,3))[:,1:].reshape(8,-1,3);circ=m['L']*.5*np.sum(gq[:,None]*np.sum(u*tan,axis=-1),axis=0);favg=avg(2*S*(qf@axis))/R;edge=(m['B']@circ/m['A']+favg)/mh
 rms=lambda x:float(np.sqrt(np.dot(m['A'],x*x)/m['A'].sum()));row=dict(level=l,cells=N,mean_pointwise_vs_ratio_relative=rms(mp-ratio)/rms(mp),edge_ratio_vs_area_ratio_relative=rms(edge-ratio)/rms(ratio),mean_pointwise_abs_rms=rms(mp),sample_gradient_check=err);runs.append(row);print(name,row,flush=True)
(P/f'PV-REFERENCE-{name}.json').write_text(json.dumps(runs,indent=2)+'\n')
