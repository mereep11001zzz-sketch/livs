from pathlib import Path
import csv,json,math,os
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from exact import cell_va,geom
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r12/supply'
if os.environ.get('R13_OUTPUT'):D=Path(os.environ['R13_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
g='N03-LOCAL-UNION';nd=sorted([x for x in T(P/'subcell-geometry.tsv') if x['group']==g],key=lambda x:int(x['index']))
r=[x for x in T(P/f'{g}-D4-mid-ns8-init0-cells.tsv') if x['month']=='1'];assert len(r)==len(nd)
z=np.array([[float(x[k]) for k in ('center_z_m','NW_m','NE_m','SE_m','SW_m')] for x in nd]);h=np.array([float(x['stage_m']) for x in r]);depth=h-z.min(axis=1)
k=int(depth.argmax());faces=[x for x in T(P/'face-crests.tsv') if x['group']==g and x['diagonal']=='0' and k in (int(x['a']),int(x['b']))];assert faces
# Choose first sorted actual adjacent pair, not the best outcome.
e=sorted(faces,key=lambda x:(int(x['a']),int(x['b'])))[0];ids=[int(e['a']),int(e['b'])];p=z[ids];A=np.array([float(nd[j]['area_m2']) for j in ids]);V=np.array([float(r[j]['volume_m3']) for j in ids]);crest=float(e['candidate_face_mid_m']);coef=10*math.sqrt(2*9.81)*(2/3)**1.5
def exact(v,i):
 lo=float(p[i].min());hi=float(p[i].max());top=cell_va(hi,p[i],A[i])[0]
 if v<=0:return lo
 if v>=top:return hi+(v-top)/A[i]
 return brentq(lambda h:cell_va(h,p[i],A[i])[0]-v,lo,hi,xtol=1e-12)
def sampled(v,i,nsub):
 levels=sorted(set(p[i]));hs=sorted(set([*levels,*[a+(b-a)*q/nsub for a,b in zip(levels,levels[1:]) for q in range(1,nsub)]]));vs=[cell_va(h,p[i],A[i])[0] for h in hs]
 if v<=0:return hs[0]
 if v>=vs[-1]:return hs[-1]+(v-vs[-1])/A[i]
 return float(np.interp(v,vs,hs))
rows=[]
for label,fn in [('direct_exact',exact),('curve4',lambda v,i:sampled(v,i,4)),('curve16',lambda v,i:sampled(v,i,16))]:
 def rhs(t,v):
  hh=[fn(v[i],i) for i in range(2)];a=int(hh[1]>hh[0]);b=1-a;out=coef*max(0,hh[a]-max(hh[b],crest))**1.5
  return np.array([-out,out]) if a==0 else np.array([out,-out])
 sol=solve_ivp(rhs,(0,86400),V,rtol=1e-10,atol=1e-3,max_step=1800);assert sol.success and (sol.y>=-1e-5).all()
 end=sol.y[:,-1];rows.append(dict(case=label,initial_m3=V.tolist(),end_m3=end.tolist(),end_stage_m=[fn(end[i],i) for i in range(2)],mass_residual_m3=float(end.sum()-V.sum()),nfev=sol.nfev,actual_qualified=False))
ref=np.array(rows[0]['end_m3'])
for q in rows:q['L1_volume_diff_vs_direct_m3']=float(abs(np.array(q['end_m3'])-ref).sum())
result=dict(scope='isolated actual DEM adjacency geometry, R12 candidate saved volume, no new source, 1 day flux only, direct exact inverse in every adaptive ODE RHS; not full catchment runtime',group=g,cell_ids=[nd[j]['cell_id'] for j in ids],candidate_midcrest_m=crest,rows=rows,actual_qualified=False)
(D/'DIRECT-PAIR-ODE.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(result,indent=2))
