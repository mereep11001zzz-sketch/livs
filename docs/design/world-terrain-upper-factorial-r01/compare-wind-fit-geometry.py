import numpy as np,json,pathlib,sys
p=pathlib.Path(sys.argv[1]);base=pathlib.Path(sys.argv[2]);j=json.load(open(base/'fit-review.json'));seasons=['MAM','JJA','SON','DJF'];rows=[]
for k in ['E','H','EH']:
 a=np.load(p/k/'thermal-wind-fields.npz');ue=a['upper_wind_e'];vn=a['upper_wind_n'];lo=a['wind_e'];ln=a['wind_n']
 for r in j['rows']:
  s=seasons.index(r['season']);y,x=r['cell'];delta=[float(ue[s,y,x]-lo[s,y,x]),float(vn[s,y,x]-ln[s,y,x])];err=float(np.linalg.norm(np.array(delta)-r['observed_gradient']))
  if k=='H':assert np.allclose(delta,r['candidate_delta'],atol=1e-12,rtol=0)
  rows.append({'case':k,'station':r['station'],'set':r['set'],'season':r['season'],'observed_gradient':r['observed_gradient'],'proxy_delta':delta,'vector_error':err})
scores={}
for k in ['E','H','EH']:
 scores[k]={}
 for group in ['train','holdout']:
  sel=[r for r in rows if r['set']==group and r['case']==k];ids=sorted(set(r['station'] for r in sel));means=[np.mean([r['vector_error']**2 for r in sel if r['station']==id])for id in ids];scores[k][group]=float(np.sqrt(np.mean(means)))
print(scores);assert abs(scores['H']['train']-j['sets']['train']['candidate_delta']['station_weighted_vector_rmse'])<1e-12
json.dump({'scope':'same frozen IGRA rows, terrestrial E applied without coefficient refit; effective shear proxy per km not validated pressure levels','scores':scores,'rows':rows},open(sys.argv[3],'w'),indent=2)
