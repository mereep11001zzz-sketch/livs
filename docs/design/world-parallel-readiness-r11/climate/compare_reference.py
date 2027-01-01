import json,numpy as np
from pathlib import Path
from numpy.polynomial.legendre import legvander
from spectral import Spectral,C,axis
P=Path(__file__).parent;M=Spectral(30);results=[]
# independent transform analytic scalar gradient check
p=M.p;c=M.analysis(np.moveaxis(p,-1,0));v,g=M.synth(c,True);expected=np.eye(3)[:,None,None,:]-np.moveaxis(p,-1,0)[...,None]*p
unit_test=dict(synthesis_linf=float(np.max(abs(v-np.moveaxis(p,-1,0)))),gradient_linf=float(np.max(abs(g-expected))))
assert unit_test['synthesis_linf']<1e-10 and unit_test['gradient_linf']<1e-10
for name in ['wave_A','wave_B','wave_C']:
 rows=json.load(open(P/f'REF-{name}.json'))+[json.load(open(P/f'FINE-{name}.json'))];data=[]
 for r in rows:
  S=Spectral(r['L']);cz=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);padded=np.zeros((4,M.K),complex)
  for m,k in enumerate(S.slices):padded[:,M.slices[m].start:M.slices[m].start+k.stop-k.start]=cz[:,k]
  data.append(M.synth(padded))
 final=data[-1];mu=(M.p@axis).ravel();weight=np.broadcast_to(M.w[:,None]*(2*np.pi/M.nl),(M.nt,M.nl)).ravel();W=np.sqrt(weight);A=legvander(mu,18);h=final[0].ravel();fit=A@np.linalg.lstsq(W[:,None]*A,W*h,rcond=None)[0];nonaxis=np.sqrt(np.dot(weight,(h-fit)**2)/weight.sum())
 for r,q in zip(rows,data):
  diff=q-final;results.append(dict(case=name,L=r['L'],rtol=r['rtol'],height_error_linf_m=float(abs(diff[0]).max()),velocity_vector_error_linf_m_s=float(np.linalg.norm(diff[1:],axis=0).max()),nonaxisymmetric_or_unresolved_height_rms_m=float(nonaxis),mass_relative=r['mass_relative'],energy_relative=r['energy_relative'],pv_enstrophy_relative=r['pv_enstrophy_relative'],radial_velocity_max_m_s=r['radial_velocity_max_m_s'],max_change_height_m=r['max_change_height_m']))
(P/'REFERENCE-COMPARISON.json').write_text(json.dumps(dict(unit_test=unit_test,comparisons=results),indent=2)+'\n')
