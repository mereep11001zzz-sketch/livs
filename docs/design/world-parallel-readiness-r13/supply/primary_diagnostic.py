from pathlib import Path
import csv,json,numpy as np
from exact import direct_inverse,vec_va
D=Path(__file__).resolve().parent;R=D.parents[1]
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
g='N03-LOCAL-UNION';nd=[x for x in T(R/'parallel-r12/supply/subcell-geometry.tsv') if x['group']==g];p=np.array([[float(x[k]) for k in ('center_z_m','NW_m','NE_m','SE_m','SW_m')] for x in nd]);A=np.array([float(x['area_m2']) for x in nd]);pmin=p.min(axis=1)
r=T(D/'N03-LOCAL-UNION-D4-mid-curve16-ns8-init0-cells.tsv');errs=[];wet=[];depth=[];delta=[];res=[];best=None
for m in range(1,13):
 rr=[x for x in r if int(x['month'])==m];assert len(rr)==len(nd)
 h=np.array([float(x['stage_m']) for x in rr]);v=np.array([float(x['volume_m3']) for x in rr]);vv,_=vec_va(h,p,A);ex=direct_inverse(v,p,A,h);ev,_=vec_va(ex,p,A);_,a1=vec_va(ex-.001,p,A);errs.append(float(abs(vv-v).sum())/max(1,float(v.sum())));wet.append(float(a1.sum()));d=ex-pmin;idx=int(d.argmax());depth.append(float(d[idx]));delta.append(float(abs(ex-h).max()));res.append(float(np.max(abs(ev-v)/np.maximum(1,v))))
 if best is None or d[idx]>best['depth_m']:
  best=dict(month=m,cell=nd[idx]['cell_id'],depth_m=float(d[idx]),center_m=float(p[idx,0]),min_m=float(pmin[idx]),exactstage_m=float(ex[idx]),modelstage_m=float(h[idx]),relief_m=float(p[idx,0]-pmin[idx]),above_center_m=float(ex[idx]-p[idx,0]),inverse_delta_m=float(ex[idx]-h[idx]),volume_m3=float(v[idx]))
r=T(D/'route-monthly.tsv');out=dict(scope='completed N03 D4 primary 16-section 3h, independent direct inverse, before other sensitivity cases finished',max_capacity_L1_relative=max(errs),max_exact_wet_1mm_area_m2=max(wet),max_inv_relative_residual=max(res),max_inverse_stage_difference_m=max(delta),deepest=best,actual_eligible_m3=0,qualified=False)
for dt in (6,3):
 rr=[x for x in r if x['group']==g and x['geometry']=='mid' and int(x['resolution'])==16 and x['connectivity']=='D4' and float(x['dt_h'])==dt and x['year']=='2' and x['initial']=='empty'];out[f'dt{dt}_boundary_candidate_m3']=sum(float(x['boundary_m3']) for x in rr);out[f'dt{dt}_storage_end_m3']=float(rr[-1]['storage_end_m3'])
(D/'PRIMARY-DIAGNOSTIC.json').write_text(json.dumps(out,indent=2)+'\n')
