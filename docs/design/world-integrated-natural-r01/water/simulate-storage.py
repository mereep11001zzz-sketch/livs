#!/usr/bin/env python3
"""Reapply W61 design sensitivity to selected new L known-bed diagnostic depressions, not existing unknown-bed water masks."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage
p=argparse.ArgumentParser();p.add_argument('--route-dir',type=Path,required=True);p.add_argument('--prefix',required=True);p.add_argument('--climate',type=Path,required=True);p.add_argument('--water',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
H,W=1500,3000;N=H*W;A=4*np.pi*1250**2/N
def g(k,d):return np.fromfile(a.route_dir/(a.prefix+'-'+k+'.bin'),dtype=d)
land=g('land','u1').astype(bool);h=g('z','i2');f=g('spill','i4');to=g('next','i4');out=g('out','i4');rank=g('rank','i4')
ids=np.flatnonzero(land);order=ids[np.argsort(rank[ids])]
assert np.all(rank[to[ids[to[ids]>=0]]]<rank[ids[to[ids]>=0]])
mask=(land&(f>h)).reshape(H,W);lab,n=ndimage.label(mask);parent=np.arange(n+1,dtype='i4')
def rt(x):
 while parent[x]!=x:x=parent[x]
 return x
for x,y in zip(lab[:,0],lab[:,-1]):
 if x and y:parent[rt(x)]=rt(y)
lab=np.asarray([rt(i) for i in range(n+1)],dtype='i4')[lab].ravel()
counts=np.bincount(lab);C=np.load(a.climate);S=np.load(a.water);L=S['land_fraction'];run=S['runoff'];rain=C['precip'];T=C['temperature']
models={};missing=[];rift={}
for k in np.flatnonzero(counts[1:])+1:
 q=np.flatnonzero(lab==k);bed=h[q];spill=np.unique(f[q]);i=q[np.argmin(bed)];lat=float(np.degrees(np.arcsin(1-2*(i//W+.5)/H)))
 if abs(lat)>=70 or len(spill)!=1:continue
 if (len(q),int(bed.min()),int(spill[0]))==(144,1423,1505):rift[k]='G04-L01'
 if (len(q),int(bed.min()),int(spill[0]))==(139,1226,1281):rift[k]='G04-L02'
 models[int(k)]={'ids':q,'minimum_cell':int(q[0]),'low_cell':int(i),'lat':lat,'spill':float(spill[0]),'id':rift.get(k,'L-'+str(int(q[0])))}
keep=set(sorted(models,key=lambda k:-len(models[k]['ids']))[:8])|set(rift)
models={k:models[k] for k in sorted(keep)}
def make_tags():
 tag=np.where(np.isin(lab,list(models)),lab,0).astype('i4')
 for i in order:
  j=to[i]
  if not tag[i] and j>=0:tag[i]=tag[j]
 return tag
# Different exits may all reach same terminal, allowing a network path. Reject multicomponent branch ambiguity.
while True:
 tag=make_tags();bad=[]
 for k,m in models.items():
  q=m['ids']; ex=q[(to[q]<0)|((to[q]>=0)&(lab[np.maximum(to[q],0)]!=k))]
  dest=set()
  for j in ex:
   nxt=to[j]
   if nxt>=0 and tag[nxt] in models:dest.add(int(tag[nxt]))
   else:dest.add('terminal-'+str(int(out[j])))
  if len(dest)!=1 or k in dest:
   bad.append(k);missing.append({'id':m['id'],'destinations':sorted(map(str,dest)),'reason':'multiple/recursive exit destinations; no arbitrary overflow allocation'})
  else:m['target']=next(iter(dest))
 if not bad:break
 for k in bad:del models[k]
assert models and all(r in [m['id'] for m in models.values()] for r in ['G04-L01','G04-L02'])
routing_tag=tag;ci=(ids//W//5)*(W//5)+ids%W//5;depth=run.reshape(4,-1)[:,ci]/L.ravel()[ci]*A/1e6
for k,m in models.items():
 q=m['ids'];q=q[np.argsort(h[q],kind='stable')];bed=h[q].astype(float);cap=(m['spill']-bed).sum()*A/1000
 lvl=np.unique(np.r_[bed,m['spill']]);vol=np.array([np.maximum(v-bed,0).sum()*A/1000 for v in lvl])
 assert np.all(np.diff(vol)>0) and abs(vol[-1]-cap)<1e-10
 cy=q//W//5;cx=q%W//5;rf=run[:,cy,cx]/L[cy,cx]*A/1e6;pr=rain[:,cy,cx]*A/1e6;tt=T[:,cy,cx]
 e=1.25*128*np.clip(.65+.12*np.maximum(tt,0),.15,4.2)*np.clip((tt+2)/4,.1,1)*A/1e6
 use=(routing_tag[ids]==k)&(lab[ids]!=k)
 ext=depth[:,use].sum(1)
 m.update(bed=bed,cap=float(cap),curve_z=lvl,curve_v=vol,external=ext,catchment_cells=int((routing_tag[ids]==k).sum()),dry_runoff=np.c_[np.zeros(4),np.cumsum(rf,1)],rain=np.c_[np.zeros(4),np.cumsum(pr,1)],evap=np.c_[np.zeros(4),np.cumsum(e,1)])
seq=[];remain=set(models)
while remain:
 before=len(remain)
 for k in sorted(remain):
  if not any(models[j]['target']==k for j in remain):
   seq.append(k);remain.remove(k)
 assert len(remain)<before
def stage(m,v):return float(np.interp(v,m['curve_v'],m['curve_z']))
def test(label,mult,seep,full):
 V={k:(m['cap'] if full else 0.0) for k,m in models.items()};residual=0;stable=False
 for cy in range(160):
  prior=V.copy();annual={k:[] for k in models}
  for j in range(4):
   start=V.copy();d={k:dict(external=0.,upstream=0.,dry_runoff=0.,rain=0.,evap=0.,seep=0.,overflow=0.,min_v=V[k],max_v=V[k]) for k in models}
   terminals=0.
   for step in range(12):
    incoming={k:0. for k in models}
    for k in seq:
     m=models[k];n=int(np.searchsorted(m['bed'],stage(m,V[k]),side='left'));ext=m['external'][j]/12;up=incoming[k];dry=(m['dry_runoff'][j,-1]-m['dry_runoff'][j,n])/12;pr=m['rain'][j,n]/12
     available=V[k]+ext+up+dry+pr
     ev=min(available,m['evap'][j,n]*mult/12);ss=min(available-ev,seep*n*A/1e6/12);v=available-ev-ss
     spill=max(0.,v-m['cap']);V[k]=v-spill
     if m['target'] in models:incoming[m['target']]+=spill
     else:terminals+=spill
     rr=d[k]
     for key,val in [('external',ext),('upstream',up),('dry_runoff',dry),('rain',pr),('evap',ev),('seep',ss),('overflow',spill)]:rr[key]+=val
     rr['min_v']=min(rr['min_v'],V[k]);rr['max_v']=max(rr['max_v'],V[k])
   for k in models:
    r=d[k];r['start_volume']=start[k];r['end_volume']=V[k]
    eps=start[k]+r['external']+r['upstream']+r['dry_runoff']+r['rain']-r['evap']-r['seep']-r['overflow']-V[k]
    assert abs(eps)<1e-8;residual=max(residual,abs(eps));annual[k].append(r)
   eps=sum(start.values())+sum(r['external']+r['dry_runoff']+r['rain']-r['evap']-r['seep'] for r in d.values())-terminals-sum(V.values())
   assert abs(eps)<1e-8;residual=max(residual,abs(eps))
  change=max(abs(V[k]-prior[k])/max(models[k]['cap'],1.) for k in models)
  if change<1e-5 and cy>=8:stable=True;break
 result={}
 for k,m in models.items():
  rr=annual[k];mn=stage(m,min(x['min_v'] for x in rr))-m['bed'][0];mx=stage(m,max(x['max_v'] for x in rr))-m['bed'][0]
  cl='no resolved water' if mx<.25 else 'seasonally inundated' if mn<.25 else 'persistent shallow water' if mn<2 else 'persistent water'
  result[m['id']]={'min_depth_m':float(mn),'max_depth_m':float(mx),'screen_class_only':cl,'cycle_change_fraction':abs(V[k]-prior[k])/max(m['cap'],1.),'seasonal':rr}
 return {'scenario':label,'initial_full':full,'cycles':cy+1,'stable':stable,'max_residual_km3':residual,'results':result}
runs=[test(*x,full) for x in [('lower_loss',.75,0.),('reference',1.,20.),('higher_loss',1.25,60.)] for full in [False,True]]
rows=[]
for k,m in models.items():
 states=[r['results'][m['id']] for r in runs];rows.append({'id':m['id'],'min_cell':m['minimum_cell'],'low_cell':m['low_cell'],'land_cells':len(m['ids']),'catchment_cells_first_storage':m['catchment_cells'],'capacity_km3_to_diagnostic_spill':m['cap'],'spill_m':m['spill'],'target':models[m['target']]['id'] if m['target'] in models else m['target'],'screen_classes':sorted(set(x['screen_class_only'] for x in states)),'all_runs_site_stable':bool(all(x['cycle_change_fraction']<1e-5 for x in states)),'actual_lake_class':None})
rep={'status':'W61 analogous selected bed-known L diagnostic depression model only; max 160 repeated model cycles, no actual bed calibration, existing real water bodies unknown; 2 isolated water cells excluded bed sentinel. Not combined with W59 potential runoff to claim actual routed supply.','source_climate_sha256':hashlib.sha256(a.climate.read_bytes()).hexdigest(),'source_water_sha256':hashlib.sha256(a.water.read_bytes()).hexdigest(),'source_routing_prefix':a.prefix,'sites':rows,'excluded_ambiguous_exit':missing,'runs':runs,'mass_balance_max_abs_residual_km3':max(r['max_residual_km3'] for r in runs)}
a.output.write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n')
print('W61 selected sites',len(rows),'excluded',len(missing),'residual',rep['mass_balance_max_abs_residual_km3'])
for x in rows:print(x['id'],x['capacity_km3_to_diagnostic_spill'],x['screen_classes'],x['all_runs_site_stable'])

