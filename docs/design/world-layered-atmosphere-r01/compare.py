"""Independent W112 read-back against pinned W111 L/D and exact W110 criteria."""
import sys,pathlib,json,hashlib,numpy as np
s,b,c,o=map(pathlib.Path,sys.argv[1:5]);o.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
folders={'L':b,'D':c/'D','G':pathlib.Path(sys.argv[5])/'G','GL':pathlib.Path(sys.argv[5])/'GL'}
paths={k:(p if p.suffix=='.npz' else p/'climate-candidate.npz') for k,p in folders.items()}
rbase=json.load(open(s/'L-review.json'));reviews={'L':rbase,**{k:json.load(open(folders[k]/'review.json')) for k in ['D','G','GL']}}
A={k:{n:a for n,a in np.load(p).items()} for k,p in paths.items()}
checks={}
def ck(k,v):checks[k]=bool(v);assert checks[k],k
L=A['L']['land_fraction'];H,W=L.shape;Y,X=np.meshgrid(np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)),(np.arange(W)+.5)*360/W-180,indexing='ij')
anchors=json.load(open(s/'calibration-review.json'))['candidate'];prior={x['id']:x for x in json.load(open(s/'balanced-review.json'))['regions']};assert len(anchors)==len(prior)==17
owner=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'];groups={ref:np.where(owner==175+i) for i,ref in enumerate(['OMN','ARE','KWT','QAT','PSX'])}
res=[]
for k,z in A.items():
 r=reviews[k]
 ck(k+'_sha',sha(paths[k])==r['output_sha256'])
 ck(k+'_masks',all(np.array_equal(z[x],A['L'][x]) for x in ['land_fraction','ocean_fraction','inland_fraction']))
 ck(k+'_height',r['native_height_sha256']==(rbase if k=='L' else reviews['D'])['native_height_sha256'])
 ck(k+'_finite',all(np.isfinite(v).all() for v in z.values() if v.dtype.kind in 'fi'))
 ck(k+'_precip_nonnegative',(z['precip']>=0).all())
 ck(k+'_mass_12',len(r['mass_checks'])==12 and max(abs(r[n]) for n in ['maximum_atmosphere_residual_mm_cell','maximum_land_residual_mm_cell','maximum_precip_partition_residual_mm_cell'])<1e-6)
 ck(k+'_partition',float(np.max(np.abs(z['precip']-z['land_P']-z['ocean_P']-z['inland_P'])))<1e-5)
 ck(k+'_ocean_boundary_temperature',np.array_equal(z['sea_temperature'],A['D']['sea_temperature']))
 stats=[]
 for p in anchors:
  lo,la=p['lon_lat'];d=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.radians(Y-la)/2)**2+np.cos(np.radians(Y))*np.cos(np.radians(la))*np.sin(np.radians(X-lo)/2)**2),0,1));m=(d<=p['radius_km'])&(L>=.5)
  P=[float(np.average(v[m],weights=L[m])) for v in z['precip']];T=[float(np.average(v[m],weights=L[m])) for v in z['temperature']]
  vals={'p':sum(P),'p_min':min(P),'warm':max(T),'cold':min(T),'summer_winter_ratio':P[1]/max(P[3],.1)}
  flags={n:lo<=vals[n]<=hi for n,(lo,hi) in prior[p['id']]['criteria'].items()}
  stats.append({'id':p['id'],'P':P,'T':T,'values':vals,'flags':flags,'pass':all(flags.values())})
 ck(k+'_old17',sum(x['pass'] for x in stats)==r['new_region_pass'])
 new=[]
 for ref,(yy,xx) in groups.items():
  P=z['precip'][:,yy//5,xx//5];T=z['land_temperature'][:,yy//5,xx//5]
  new.append({'reference':ref,'P_model_year':float(P.sum(0).mean()),'P_season':P.mean(1).tolist(),'T_coarse_season':T.mean(1).tolist()})
 ck(k+'_new5',all(abs(a['P_model_year']-sum(next(q['mean_precip_mm'] for q in r['new_countries'] if q['reference']==a['reference'])))<1e-7 for a in new))
 res.append({'case':k,'sha256':sha(paths[k]),'pass17':sum(x['pass'] for x in stats),'pass5':r['new_contrast_pass'],'failed17':[x['id'] for x in stats if not x['pass']],'old17':stats,'new5':new})
# G global structure; GL local coupling. Same geometry and boundary. No claims of full factorial.
by={a['case']:a for a in res};delta=[]
for ref in groups:
 v=lambda k:next(x['P_model_year'] for x in by[k]['new5'] if x['reference']==ref)
 delta.append({'reference':ref,'D-L':v('D')-v('L'),'G-D':v('G')-v('D'),'GL-G':v('GL')-v('G'),'GL-D':v('GL')-v('D')})
json.dump({'checks':checks,'count':len(checks),'all_pass':all(checks.values()),'cases':res,'stage_deltas':delta},open(o/'comparison.json','w'),ensure_ascii=False,indent=2)
print([(x['case'],x['pass17'],x['pass5'],[(a['reference'],round(a['P_model_year'])) for a in x['new5']]) for x in res])
