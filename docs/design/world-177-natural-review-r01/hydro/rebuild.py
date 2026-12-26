#!/usr/bin/env python3
"""Independent complete-grid diagnostic for W108; candidate, no runoff volumes or terrain change."""
import sys,subprocess,json,hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
src=Path(sys.argv[1]);output=Path(sys.argv[2]);work=Path(sys.argv[3]);output.mkdir(exist_ok=True);work.mkdir(exist_ok=True)
sha=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
W,H,R=3000,1500,1250.;N=W*H;AREA=4*np.pi*R**2/N
w=np.load(src/'elevation-candidate.npz');orig=w['height_m'];z=orig.copy();L=w['landmask'].copy();O=w['oceanmask'].copy()
minash=np.load(src/'island-patch.npz');a,b,c,d=minash['crop'];crop=np.s_[a:b,c:d];z[crop]=minash['height_m'];L[crop]=minash['landmask'];O[crop]=minash['oceanmask']
assert sha(L)=='0a14fa40da75828416592a1c593a9859f3bb003083916b87c0585e002f6efcb6'
assert sha(O)=='ca7e3535f312b0866187a4da7016559075558b4258c7c645fa89b68ce1dc8eb6'
p=np.load(src/'world-restored-region-comparison-r01_terrain_terrain-C-patch.npz');t=np.load(src/'combined-land-topology.npz');LC=t['landmask'];OC=t['largest_ocean_4near'];ZC=z.copy();ZC[p['rows'],p['cols']]=p['height_m'];A=LC&~L;lost=O&~OC&~LC
assert A.sum()==31755 and lost.sum()==2 and not (L&~LC).any() and np.array_equal(z[L],ZC[L])
assert np.all(ZC[LC]>0) and np.all(ZC[OC]<0) and np.all(ZC[~(LC|OC)]==-32768)
w60=np.load(src/'world-water-terrain-r01_elevation-candidate.npz');W60=w60['height_m'];ch=W60!=orig;assert ch.sum()==943 and (w['landmask']==w60['landmask']).all() and np.all(w['landmask'][ch])
hubs=np.array([h['cell_id'] for h in json.loads((src/'hubs.json').read_text())]);ch71=ch.copy();ch71[crop]=False
ZM=ZC.copy();ZM[ch71]=W60[ch71];same_hubs=(z.ravel()[hubs]==ZC.ravel()[hubs]);assert same_hubs.all()
# Stable terminal IDs based on minimum flat water cell (not transient numerical labels), +N+1.
def lake_ids(l,o):
 wet=~(l|o);labels,n=ndi.label(wet);parents=np.arange(n+1,dtype=np.int32)
 def rt(i):
  while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
  return i
 for a,b in zip(labels[:,0],labels[:,-1]):
  if a and b:parents[rt(a)]=rt(b)
 roots=np.array([rt(i) for i in range(n+1)],np.int32)[labels];idx=np.flatnonzero(wet.ravel());mins=np.full(n+1,N,dtype=np.int32)
 np.minimum.at(mins,roots.ravel()[idx],idx)
 result=np.zeros(N,np.int32);result[idx]=N+1+mins[roots.ravel()[idx]];return result.reshape(H,W)
exe=work/'route';subprocess.run(['g++','-std=c++17','-O3',str(Path(__file__).with_name('route.cpp')),'-o',str(exe)],check=True)
res={};datasets={}
reg=np.zeros((H,W),np.uint8)
for n,i in [('central',1),('arabia',3)]:
 k=np.load(src/(n+'.npz'));reg[k['rows'],k['cols']]=i
k=np.load(src/'east-C2-hybrid.npz');yy,xx=np.where(k['added_land']);reg[k['rows'][yy],k['cols'][xx]]=2
assert np.array_equal(reg>0,A)
for name,elev,l,o in [('old',z,L,O),('C',ZC,LC,OC),('M',ZM,LC,OC)]:
 lake=lake_ids(l,o);base=str(work/name)
 for k,v in [('z',elev),('land',l),('sea',o),('lake',lake)]:v.tofile(base+'-'+k+'.bin')
 subprocess.run([str(exe),base,base],check=True)
 arrays={k:np.fromfile(base+'-'+j+'.bin',dtype=np.int32).reshape(H,W) for k,j in [('next_cell','next'),('outlet_id','out'),('accum_cells','acc'),('diagnostic_spill_m','spill'),('routing_rank','rank')]}
 n=arrays['next_cell'].ravel();out=arrays['outlet_id'].ravel();acc=arrays['accum_cells'].ravel();spill=arrays['diagnostic_spill_m'].ravel();rank=arrays['routing_rank'].ravel();ef=elev.ravel();land=l.ravel();ix=np.flatnonzero(land);inter=ix[n[ix]>=0];terminal=ix[n[ix]<0];j=n[inter]
 # independent vectorized validation, actual domain 4.5 million grid cells.
 dr=np.abs(inter//W-j//W);dc=np.abs(inter%W-j%W);dc=np.minimum(dc,W-dc);diag=(dr==1)&(dc==1)
 assert (dr<=1).all() and (dc<=1).all() and ((dr+dc)>0).all() and land[j].all()
 assert land[(inter[diag]//W)*W+j[diag]%W].all() and land[(j[diag]//W)*W+inter[diag]%W].all()
 assert (rank[j]<rank[inter]).all() and (spill[j]<=spill[inter]).all() and (spill[ix]>=ef[ix]).all() and (out[j]==out[inter]).all()
 assert (out[ix]>0).all() and (out[~land]==0).all() and (acc[~land]==0).all() and (n[~land]==-1).all()
 mass=np.bincount(n[inter],weights=acc[inter],minlength=N).astype(np.int64);assert np.array_equal(acc[ix].astype(np.int64),mass[ix]+1) and int(acc[terminal].sum())==len(ix)
 # validate each terminal's actual adjacency and ID, using periodic x.
 for i in terminal:
  y,x=divmod(int(i),W);nb=[y*W+(x-1)%W,y*W+(x+1)%W]
  if y:nb.append(i-W)
  if y<H-1:nb.append(i+W)
  ss=o.ravel()[nb].any();lk=lake.ravel()[nb];lk=lk[lk>0];want=i+1 if ss else int(lk.min());assert out[i]==want
 d=spill[ix]-ef[ix];sea_land=out[ix]<=N; uphill=ef[j]>ef[inter]
 result={'land_cells':len(ix),'ocean_cells':int(o.sum()),'unknown_water_cells':int(lake.astype(bool).sum()),'sea_terminal_basins':len(np.unique(out[ix][sea_land])),'unresolved_water_terminal_basins':len(np.unique(out[ix][~sea_land])),'land_to_sea_cells':int(sea_land.sum()),'land_to_unresolved_water_cells':int((~sea_land).sum()),'terminal_count':len(terminal),'terminal_accumulation_sum':int(acc[terminal].sum()),'interior_edges':len(inter),'invalid_edges':0,'raw_uphill_edges_spill_only':int(uphill.sum()),'raw_uphill_max_m':int((ef[j][uphill].astype('i4')-ef[inter][uphill]).max(initial=0)),'positive_fill_cells':int((d>0).sum()),'positive_fill_sum_m_cells':int(d.sum()),'max_diagnostic_fill_m':int(d.max()),'elevation_sha256':sha(elev),'arrays_sha256':{k:sha(a) for k,a in arrays.items()},'depressions':[],'new_regions':{}}
 delta=np.zeros(N,np.int32);delta[ix]=d
 for regname,ri in [('Central',1),('East',2),('Arabia',3)]:
  inds=np.flatnonzero((reg==ri).ravel())
  if name=='old':continue
  result['new_regions'][regname]={'cells':len(inds),'sea_outlet_cells':int((out[inds]<=N).sum()),'unresolved_lake_outlet_cells':int((out[inds]>N).sum()),'unique_terminal_outlets':len(np.unique(out[inds])),'positive_fill_cells':int((delta[inds]>0).sum()),'max_diagnostic_fill_m':int(delta[inds].max()),'new_land_raw_uphill_edges':int(np.count_nonzero(np.isin(inter[uphill],inds)))}
 # region depression summaries, conservative actual cell catchments to isolated inland water are not lake volumes.
 mask=(delta.reshape(H,W)>0);labs,cnt=ndi.label(mask);keys,sizes=np.unique(labs[(reg>0)&mask],return_counts=True)
 for key,local in zip(keys,sizes):
  if local<20:continue
  idx=np.flatnonzero(labs.ravel()==key);ii=int(idx[np.argmin(ef[idx])]);result['depressions'].append({'lowest_cell_id':ii,'min_elevation_m':int(ef[ii]),'spill_m_at_low':int(spill[ii]),'new_land_cell_count':int(local),'total_cells_4near':len(idx),'area_km2':round(len(idx)*AREA,3),'max_diagnostic_raise_m':int(delta[idx].max())})
 result['depressions'].sort(key=lambda v:v['new_land_cell_count'],reverse=True)
 result['new_isolated_water_catchments']=[]
 if name!='old':
  for i in np.flatnonzero(lost.ravel()):
   term=int(lake.ravel()[i]);catch=np.flatnonzero(out==term);result['new_isolated_water_catchments'].append({'water_cell_id':int(i),'stable_outlet_id':term,'catchment_cells':len(catch),'catchment_km2':round(len(catch)*AREA,3),'restored_land_catchment_cells':int(A.ravel()[catch].sum()),'water_level':'unknown'})
 res[name]=result;datasets[name]=arrays;print(name,result['land_cells'],result['land_to_unresolved_water_cells'],result['positive_fill_cells'],result['raw_uphill_edges_spill_only'],flush=True)
# C compared with old and M compared with C, all old land routes and outlet/acc changes reported.
comparisons={}
for name,fromname in [('C','old'),('M','C')]:
 f=datasets[fromname];a=datasets[name];dd={k:(v!=f[k]) for k,v in a.items() if k!='routing_rank'}
 chmask=np.logical_or.reduce(list(dd.values()));ind=np.flatnonzero(chmask.ravel())
 # Store sparse changed indices? compress separate fields via delta to avoid large repeated coordinates.
 filepaths={}
 for key,mask in dd.items():
  i=np.flatnonzero(mask.ravel()).astype('i4');v=a[key].ravel()[i]
  p=output/f'{name}-from-{fromname}-{key}-patch.npz';np.savez_compressed(p,cell_id=i,value=v);filepaths[key]={'name':p.name,'sha256':fh(p),'changed':len(i)}
  # verify from actual written patch
  q=np.load(p);re=f[key].ravel().copy();re[q['cell_id']]=q['value'];assert np.array_equal(re,a[key].ravel())
 comparisons[name]={'from':fromname,'changed_any_cells':len(ind),'old_land_with_changed_outlet':int((dd['outlet_id']&L).sum()),'old_land_with_changed_direction':int((dd['next_cell']&L).sum()),'old_land_with_changed_accumulation':int((dd['accum_cells']&L).sum()),'old_land_with_changed_spill':int((dd['diagnostic_spill_m']&L).sum()),'patches':filepaths}
# Save primary elevation exact sparse C (source), M conditional merge patch
ids=np.flatnonzero(ch71.ravel()).astype('i4');np.savez_compressed(output/'M-W60-conditional-height-patch.npz',cell_id=ids,height_m=ZM.ravel()[ids])
results={'status':'independent complete-grid topographic spill routing; no actual rivers, precipitation, lake volume or climate','fixed_revision':'cf3abd30e421bc55b65c8f9bdc6d8bc75b6976e3','full_grid':[H,W],'cell_area_km2':AREA,'W107_C_all_old_land_and_397_hubs_unchanged':True,'W60_overlay':{'all_changed_cells':int(ch.sum()),'excluded_W71_overlap_cells':int(ch[crop].sum()),'C_patch_overlap':int(ch[np.load(src/'world-restored-region-comparison-r01_terrain_terrain-C-patch.npz')['rows'],np.load(src/'world-restored-region-comparison-r01_terrain_terrain-C-patch.npz')['cols']].sum()),'conditional_overlay_cells':len(ids),'conditional_changed_hubs':[h['hub_id'] for h in json.loads((src/'hubs.json').read_text()) if ZM.ravel()[h['cell_id']]!=ZC.ravel()[h['cell_id']]],'primary_candidate':'C (unchanged); M sensitivity only'},'results':res,'patch_comparisons':comparisons,'input_hashes':{p.name:fh(p) for p in [src/'elevation-candidate.npz',src/'island-patch.npz',src/'combined-land-topology.npz',src/'world-restored-region-comparison-r01_terrain_terrain-C-patch.npz',src/'world-water-terrain-r01_elevation-candidate.npz',src/'central.npz',src/'east-C2-hybrid.npz',src/'arabia.npz',src/'hubs.json']}}
(output/'review.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
# Full reconstructed arrays remain in work for independent downstream verification. No output huge clone copies.
print(json.dumps(comparisons,ensure_ascii=False,indent=2))
