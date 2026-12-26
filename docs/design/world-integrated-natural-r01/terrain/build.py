#!/usr/bin/env python3
"""W109 terrain reconciliation: immutable W108 C, exact compatible W60 merge M, local constrained correction L."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy import ndimage as ndi
s=Path(sys.argv[1]);w=Path(sys.argv[2]);src=Path(sys.argv[3]);out=Path(sys.argv[4]);work=Path(sys.argv[5]);work.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
H,W=1500,3000;N=H*W;R=1250.;area=4*np.pi*R**2/N
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(mode,key,dtype):return np.fromfile(w/f'{mode}-{key}.bin',dtype=dtype).reshape(H,W)
C=read('C','z','<i2');M=read('M','z','<i2');L=read('C','land','u1').astype(bool);O=read('C','sea','u1').astype(bool)
j=json.load(open(src/'W108-review.json'))
for name,expected in j['input_hashes'].items():
 assert fh(s/name)==expected,(name,fh(s/name),expected)
assert sha(C)==j['results']['C']['elevation_sha256'] and sha(M)==j['results']['M']['elevation_sha256']
for k in ['next','out','acc','spill','rank']:
 for mode in ['C','M']:
  keys={'next':'next_cell','out':'outlet_id','acc':'accum_cells','spill':'diagnostic_spill_m','rank':'routing_rank'};assert sha(read(mode,k,'<i4'))==j['results'][mode]['arrays_sha256'][keys[k]]
orig=np.load(s/'elevation-candidate.npz')['height_m'];W60=np.load(s/'world-water-terrain-r01_elevation-candidate.npz')['height_m'];w71=np.load(s/'island-patch.npz');a,b,c,d=w71['crop'];crop=np.s_[a:b,c:d]
ch=W60!=orig;assert ch.sum()==943 and (M!=C).sum()==936
overlap=np.zeros((H,W),bool);overlap[crop]=ch[crop];assert overlap.sum()==7
hubs=json.load(open(s/'hubs.json'));hids=np.array([h['cell_id'] for h in hubs])
terrain=json.load(open(src/'W60-terrain-comparison.json'));profiles=terrain['profiles'];rift=terrain['rift_patches']
assert terrain['source_elevation_sha256']==sha(orig) and terrain['candidate_height_sha256']==sha(W60)
paths=np.unique(np.concatenate([np.asarray(p['path'],dtype='i4') for p in profiles]))
spill=read('M','spill','<i4');depression=L&(spill>M)
# protect actual W60 channel paths and existing diagnostic storage footprint plus one edge of rim, city IDs and lowest rift cells.
protected=ndi.binary_dilation(depression,iterations=1)
protected.ravel()[paths]=True;protected.ravel()[hids]=True
for r in rift:protected.ravel()[r['lowest_cell']]=True
# Smooth abrupt cut-field transitions at rift margins only. Never move the original river/bed,
# closed depression, city center, land/water boundary, or unmodified W60 area. One conservative 3x3 Gaussian pass.
riftmask=np.zeros(N,bool);riftmask[np.concatenate([np.array(r['patch_mask_cell_ids']) for r in rift])]=True;riftmask=riftmask.reshape(H,W)
eligible=riftmask&L&~protected
cut=C.astype('i4')-M.astype('i4');sm=ndi.gaussian_filter(cut.astype('f4'),sigma=.8,mode=('nearest','wrap'),truncate=1.25)
# bounded roundoff 12m: one coarse adjustment, not actual erosion simulation.
target=np.rint(sm).astype('i4');delta=np.clip(cut-target,-12,12);Z=M.copy();Z[eligible]=(M.astype('i4')+delta)[eligible].astype('i2')
Z=np.minimum(Z,C);Z[~eligible]=M[~eligible]
assert np.array_equal(Z[~L],C[~L]) and np.all(Z[L]>0) and np.array_equal(Z[protected],M[protected])
assert not np.any((Z!=M)&~riftmask)
# compare 4-neighbour edges with spherical distance, second derivative of cut along axes in each rift patch and city window.
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*np.abs(np.diff(lat))
def q(v):return {'n':len(v),'max':float(np.max(v,initial=0)),'p95':float(np.percentile(v,95)) if len(v) else 0,'mean':float(v.mean()) if len(v) else 0}
def edge(v,mask):
 h=v.astype('i4');es=[];ds=[]
 for dy,dx in [(0,1),(1,0)]:
  keep=L&np.roll(L,(-dy,-dx),(0,1))&(mask|np.roll(mask,(-dy,-dx),(0,1)))
  if dy:keep[-1]=False
  y,x=np.where(keep);j=h[y+dy,(x+dx)%W];s=np.abs(j-h[y,x])/(ns[y] if dy else ew[y])/10;es.append(s)
  dd=np.abs(np.roll(h,(-dy,-dx),(0,1))+np.roll(h,(dy,dx),(0,1))-2*h)
  both=L&np.roll(L,(-dy,-dx),(0,1))&np.roll(L,(dy,dx),(0,1))&mask
  if dy:both[[0,-1]]=False
  ds.append(dd[both])
 return {'coarse_grade_pct':q(np.concatenate(es)),'absolute_second_difference_m':q(np.concatenate(ds))}
def local(i,rad=2):
 y,x=divmod(i,W);mask=np.zeros((H,W),bool);mask[max(0,y-rad):min(H,y+rad+1),x-rad:x+rad+1]=True;return mask
def metrics(i,vals):
 y,x=divmod(i,W);m=local(i);k=L&m;nb=np.flatnonzero(k.ravel());return {name:{'height_m':int(v.ravel()[i]),'local_land_min_m':int(v.ravel()[nb].min()),'local_land_max_m':int(v.ravel()[nb].max()),**edge(v,m)} for name,v in vals.items()}
vals={'C':C,'M':M,'L':Z};hubrows=[]
for h in hubs:
 i=h['cell_id']
 if C.ravel()[i]==M.ravel()[i]:continue
 source=[r['id'] for r in rift if i in r['patch_mask_cell_ids']] or ['W60 channel-neighbour taper (not mainstem)']
 hubrows.append({'hub_id':h['hub_id'],'cell_id':i,'longitude':h['longitude'],'latitude':h['latitude'],'source':source,'C_height_m':int(C.ravel()[i]),'M_height_m':int(M.ravel()[i]),'L_height_m':int(Z.ravel()[i]),'metric_5x5':metrics(i,vals),'M_spill_m':int(spill.ravel()[i]),'M_fill_m':max(0,int(spill.ravel()[i])-int(M.ravel()[i])),'inside_M_fill_depression':bool(depression.ravel()[i])})
riftrows=[]
for r in rift:
 mask=np.zeros(N,bool);mask[r['patch_mask_cell_ids']]=True;mask=mask.reshape(H,W)
 riftrows.append({'id':r['id'],'modified_support_cells':int(mask.sum()),'L_local_edit_cells':int(((Z!=M)&mask).sum()),'low_id':r['lowest_cell'],'low_heights_m':{k:int(v.ravel()[r['lowest_cell']]) for k,v in vals.items()},'metrics':{k:edge(v,mask) for k,v in vals.items()}})
overlaprows=[]
for i in np.flatnonzero(overlap):
 overlaprows.append({'cell_id':int(i),'W51_height':int(orig.ravel()[i]),'W60_height':int(W60.ravel()[i]),'W71_C_height':int(C.ravel()[i]),'L_height':int(Z.ravel()[i]),'new_land':bool(L.ravel()[i]),'profile_ids':[r['id'] for r in profiles if i in r['path']], 'decision':'identical prior corrections; no duplicate lowering' if L.ravel()[i] else 'now water; preserve W71 ocean; no duplicate riverbed incision'})
assert sum(r['new_land'] for r in overlaprows)==5 and all(r['W60_height']==r['L_height'] for r in overlaprows if r['new_land'])
profrows=[]
for p in profiles:
 i=np.array(p['path']);valid=L.ravel()[i];pr={}
 for k,v in vals.items():
  h=v.ravel()[i].astype('i4');edges=valid[:-1]&valid[1:]
  # Preserve W60's conditional stage when a cell had protected storage; no water surface established.
  stage=np.asarray(p['conditional_stage_m'],dtype='i4');ground=np.asarray(p['mixed_ground_m'],dtype='i4')
  effective=np.where(stage>ground,stage,h)
  pr[k]={'raw_uphill_edges':int(np.sum((np.diff(h)>0)&edges)),'conditional_stage_uphill_edges':int(np.sum((np.diff(effective)>0)&edges)),'max_raw_uphill_m':int(np.max(np.diff(h)[edges],initial=0))}
 profrows.append({'id':p['id'],'path_cells':len(i),'new_water_path_cells':int((~valid).sum()),'variants':pr})
assert all(r['variants']['M']==r['variants']['L'] for r in profrows)
# publish exact sparse difference from known C for downstream; local variant remains candidate until routing comparison.
for k,v in [('M',M),('L',Z)]:
 ix=np.flatnonzero(v.ravel()!=C.ravel()).astype('i4');p=out/f'{k}-from-C-height-patch.npz'
 np.savez_compressed(p,cell_id=ix,height_m=v.ravel()[ix])
 vv=C.ravel().copy();rr=np.load(p);vv[rr['cell_id']]=rr['height_m'];assert np.array_equal(vv,v.ravel())
# reroute L on same full grid in separate later script
for k,v in [('z',Z),('land',L),('sea',O),('lake',read('M','lake','<i4'))]:v.tofile(work/f'L-{k}.bin')
result={'status':'design only; C exact, M compatible W60 overlay, L constrained local smoothing variant. No new actual river, lake level, or urban move','revision':'8b298edab8733e044cf81ce68df84f2ab5e67f0c','inputs':{p.name:fh(p) for p in [s/'elevation-candidate.npz',s/'world-water-terrain-r01_elevation-candidate.npz',s/'island-patch.npz',src/'W60-terrain-comparison.json',src/'W108-review.json']},'all_hub_cells_unchanged':len(hids),'outer_land_mask_sha256':sha(L),'outer_ocean_mask_sha256':sha(O),'terrain_sha256':{k:sha(v) for k,v in vals.items()},'W60_total_cells':int(ch.sum()),'W60_already_applied_in_W71':5,'W60_now_ocean_exclusions':2,'M_new_height_cells':int((M!=C).sum()),'L_vs_M_local_edits':int((Z!=M).sum()),'L_vs_M_abs_max_m':int(np.max(np.abs((Z.astype('i4')-M.astype('i4'))))),'overlap_rows':overlaprows,'four_hubs':hubrows,'rift_rows':riftrows,'prior_watercourse_profiles':profrows,'profile_raw_uphill_totals':{k:sum(r['variants'][k]['raw_uphill_edges'] for r in profrows) for k in vals},'profile_conditional_uphill_totals':{k:sum(r['variants'][k]['conditional_stage_uphill_edges'] for r in profrows) for k in vals}}
(out/'terrain-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('prior_watercourse_profiles','four_hubs','inputs')},ensure_ascii=False,indent=2))
