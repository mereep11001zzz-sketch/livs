"""Read final-year layer contributions at fixed geographic sample membership; no fitted targets."""
import numpy as np,pathlib,sys,json
s,cl,o=map(pathlib.Path,sys.argv[1:4]);a=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'];A={}
for i,r in enumerate(['OMN','ARE','KWT','QAT','PSX']):
 yy,xx=np.where(a==175+i);n=yy//5*600+xx//5;cid,count=np.unique(n,return_counts=True);A[r]=(cid,count)
# frozen regional sample IDs from W111 old broad 17+5 evaluation.
r=json.load(open('/tmp/livs-w111-regions/regional-verification.json'))['comparison'][0]['broad_17_plus_5']['sites']; L=np.load('/tmp/livs-w110-baseline/climate-candidate.npz')['land_fraction'].ravel()
for reg in r:
 ids=np.array(reg['coarse_cells']);A[reg['id']]=(ids,L[ids])
result=[]
for c in ['G','GL']:
 x=np.load(cl/c/'layer-diagnostics.npz');y=np.load(cl/c/'climate-candidate.npz')
 X={k:x[k].reshape(4,-1) for k in ['up','down','low_cond','upper_cond','upper_reevap','local_cooling','local_lift','local_lee','up_frac','down_frac']};P=y['precip'].reshape(4,-1)
 for name,(ids,w) in A.items():
  mean=lambda z:np.average(z[:,ids],weights=w,axis=1)
  ps=mean(P);lo=mean(X['low_cond']);hi=mean(X['upper_cond']);re=mean(X['upper_reevap']);assert np.allclose(lo+hi-re,ps,rtol=0,atol=1e-8)
  result.append({'case':c,'site':name,'P':ps.tolist(),'low_surface':lo.tolist(),'upper_gross':hi.tolist(),'upper_reevap':re.tolist(),'upper_net':(hi-re).tolist(),'surface_upper_fraction':float((hi-re).sum()/ps.sum()),'up':mean(X['up']).tolist(),'down':mean(X['down']).tolist(),'local_cooling':mean(X['local_cooling']).tolist(),'local_lift':mean(X['local_lift']).tolist(),'local_lee':mean(X['local_lee']).tolist()})
json.dump({'scope':'Fixed sample layer contribution; not tagged source or atmospheric calibration. Same underlying coarse grid; native samples weighted by count.', 'rows':result},open(o/'layer-site-diagnosis.json','w'),indent=2)
print([(q['case'],q['site'],round(sum(q['P']),1),round(q['surface_upper_fraction'],3)) for q in result if q['site'] in ['OMN','ARE','KWT','QAT','PSX','C3-T','C3-D','C5-T','C5-S','C6-D']])
