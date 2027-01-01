"""Geometry-only independent analytic edge integrals, not fitted to nonlinear cases."""
import json,sys,numpy as np
from pathlib import Path
from run import geometry,unit
from curl import EdgeIntegral
P=Path(__file__).parent;rows=[];R=1250000;a=unit(np.array([.61,-.42,.665]));b=unit(np.array([-.42,.23,.87]))
for l in (2,3,4):
 m=geometry(l,R);M=EdgeIntegral(m,40/R);p=M.p;n=M.n;mid=M.mid;L=M.L;th=m['theta'];fields=[('solid_rotation',np.cross(a,p),-L*(n@a)),('quadratic_toroidal',(p@a)[:,None]*np.cross(b,p),-2*R*np.sin(th/2)*(mid@a)*(n@b)),('gradient_tangent',a-(p@a)[:,None]*p,2*R*np.sin(th/2)*(M.t@a))]
 for name,u,exact in fields:
  near=sum(C@u[:,k] for k,C in enumerate(M.C));old=L*np.sum((M.F@u)*M.t,axis=1);scale=np.linalg.norm(exact);raw=M.B@near
  nd=near.copy();nd[0]*=-1
  row=dict(level=l,case=name,gauss_error_relative=float(np.linalg.norm(near-exact)/scale),legacy_error_relative=float(np.linalg.norm(old-exact)/scale),sign_control_relative=float(np.linalg.norm(nd-exact)/scale),closed_sum_relative=float(abs(raw.sum())/max(np.sum(abs(raw)),1e-30)),cell_circulation_rms=float(np.sqrt(np.mean(raw**2))),reproduction_geometry=M.curl_geometry_diag);rows.append(row);print(row,flush=True)
(P/'EDGE-CHECKS.json').write_text(json.dumps(rows,indent=2)+'\n')
