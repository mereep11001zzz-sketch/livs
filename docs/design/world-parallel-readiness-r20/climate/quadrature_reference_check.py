"""Independent spectral absolute-vorticity momentum normal edge flux.
Direct independent harmonic quadrature gradient and 12-point edge integration.
Compare all candidate targets on the same exact-state mean samples.
"""
import json,sys,numpy as np
from pathlib import Path
from run import geometry
from product_transport import ProductPVStep
from quadrature_flux import QuadraturePV
from cell_reference import FastEval,average_field
from spectral import Spectral,C,S,axis
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;om=S/R;b.axis=axis;M=QuadraturePV(geometry(l,R),om);A=M.A;ref=Spectral(24);rows=[]
x,w=np.polynomial.legendre.leggauss(12);ang=x[:,None]*M.m['theta'][None,:]/2;qp=np.cos(ang)[...,None]*M.mid+np.sin(ang)[...,None]*M.t;N=len(M.a)
for name in ['wave_B','wave_C']:
 r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);co=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);fast=FastEval(ref,co)
 h,u,bot,pv,_=average_field(M,fast);z=M.vert(u);q=(z+M.f)/h
 # independent vorticity on spectral grid: spectral derivatives, no LIVS curl.
 val,g=ref.synth(co,True);U=np.moveaxis(val[1:],0,-1);U-=np.sum(U*ref.p,axis=-1)[...,None]*ref.p
 curl=np.stack([g[3,:,:,1]-g[2,:,:,2],g[1,:,:,2]-g[3,:,:,0],g[2,:,:,0]-g[1,:,:,1]],axis=-1);za=np.sum(curl*ref.p,axis=-1)/R+2*om*ref.mu
 prod=za[...,None]*U;coeff=ref.analysis(np.concatenate([np.ones_like(za)[None],np.moveaxis(prod,-1,0)],axis=0));ev=FastEval(ref,coeff)
 edge=ev(qp.reshape(-1,3))[:,1:].reshape(12,-1,3);true=M.L*.5*np.sum(w[:,None]*np.sum(edge*M.n,axis=-1),axis=0)
 flux=M.L*np.sum((M.F@(h[:,None]*u))*M.n,axis=1);avg=.5*(q[M.a]+q[M.b]);dq=q[M.a]-q[M.b];change=M.F@q-avg;ww=flux*dq;d=-(M.B@flux)/A
 corrected=change-float(np.dot(ww,change))/max(np.dot(ww,ww),1e-60)*ww
 raw=M.L*np.sum((M.F@((z+M.f)[:,None]*u))*M.n,axis=1)
 for lab,F in [('centered',flux*avg),('moment_raw',flux*(avg+change)),('moment_corrected',flux*(avg+corrected)),('product_raw',raw),('product_corrected',ProductPVStep.target_flux(M,h,u,z,flux)),('quadrature_corrected',M.target_flux(h,u,z,flux))]:
  dz=-(M.B@F)/A;re=-(M.B@true)/A;x1=A*q*dz;y=-.5*A*q*q*d;rows.append(dict(case=name,target=lab,edge_relative=float(np.linalg.norm(F-true)/np.linalg.norm(true)),divergence_relative=float(b.rms(dz-re,A)/b.rms(re,A)),enstrophy_tendency_relative=float(abs(x1.sum()+y.sum())/(np.sum(abs(x1)+abs(y))+1e-30))))
(P/f'QUADRATURE-REFERENCE-{l}.json').write_text(json.dumps(dict(level=l,cells=len(A),checks=rows),indent=2)+'\n');print(l,rows,flush=True)
