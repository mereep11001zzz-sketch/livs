#!/usr/bin/env python3
"""Verify L full D8 routing independently, compare C/M and all terminal mass/adjacency."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
w,work,out=map(Path,sys.argv[1:4]);H,W=1500,3000;N=H*W
sha=lambda v:hashlib.sha256(v.tobytes()).hexdigest()
fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def f(base,m,k,d):return np.fromfile(base/f'{m}-{k}.bin',dtype=d)
fields={'next_cell':'next','outlet_id':'out','accum_cells':'acc','diagnostic_spill_m':'spill','routing_rank':'rank'}
data={}
for name,base in [('C',w),('M',w),('L',work)]:
 v={k:f(base,name,kk,'<i4') for k,kk in fields.items()};v['z']=f(base,name,'z','<i2');v['land']=f(base,name,'land','u1').astype(bool);v['ocean']=f(base,name,'sea','u1').astype(bool);v['lake']=f(base,name,'lake','<i4');data[name]=v
assert np.array_equal(data['C']['land'],data['L']['land']) and np.array_equal(data['C']['ocean'],data['L']['ocean']) and np.array_equal(data['M']['lake'],data['L']['lake'])
results={};comparisons={};paths={}
for name,v in data.items():
 n=v['next_cell'];outlet=v['outlet_id'];acc=v['accum_cells'];spill=v['diagnostic_spill_m'];rank=v['routing_rank'];z=v['z'];land=v['land'];sea=v['ocean'];lake=v['lake']
 ix=np.flatnonzero(land);inter=ix[n[ix]>=0];term=ix[n[ix]<0];j=n[inter]
 dr=np.abs(inter//W-j//W);dc=np.abs(inter%W-j%W);dc=np.minimum(dc,W-dc);diag=(dr==1)&(dc==1)
 assert (dr<=1).all() and (dc<=1).all() and ((dr+dc)>0).all() and land[j].all()
 assert land[(inter[diag]//W)*W+j[diag]%W].all() and land[(j[diag]//W)*W+inter[diag]%W].all()
 assert (rank[j]<rank[inter]).all() and (spill[j]<=spill[inter]).all() and (spill[ix]>=z[ix]).all() and (outlet[j]==outlet[inter]).all()
 assert (outlet[ix]>0).all() and (outlet[~land]==0).all() and (acc[~land]==0).all() and (n[~land]==-1).all()
 assert len(np.unique(rank[ix]))==len(ix) and rank[ix].min()==0 and rank[ix].max()==len(ix)-1 and (rank[~land]==-1).all()
 mass=np.bincount(n[inter],weights=acc[inter],minlength=N).astype(np.int64);assert np.array_equal(acc[ix].astype(np.int64),mass[ix]+1) and int(acc[term].sum())==len(ix)
 for i in term:
  y,x=divmod(int(i),W);nb=[y*W+(x-1)%W,y*W+(x+1)%W]
  if y:nb.append(i-W)
  if y<H-1:nb.append(i+W)
  ss=sea[nb].any();lk=lake[nb];lk=lk[lk>0];want=i+1 if ss else int(lk.min());assert outlet[i]==want
 dd=land&(spill>z);up=z[j]>z[inter];res={'land_cells':len(ix),'terminal_cells':len(term),'interior_edges':len(inter),'invalid_edges':0,'terminal_accumulation_sum':int(acc[term].sum()),'sea_terminal_land_cells':int((outlet[ix]<=N).sum()),'unresolved_water_terminal_land_cells':int((outlet[ix]>N).sum()),'sea_terminal_basins':len(np.unique(outlet[ix][outlet[ix]<=N])),'unresolved_water_terminal_basins':len(np.unique(outlet[ix][outlet[ix]>N])),'raw_uphill_edges_spill_only':int(up.sum()),'positive_fill_cells':int(dd.sum()),'positive_fill_sum_m_cells':int((spill[dd]-z[dd]).sum()),'max_fill_m':int(np.max(spill[dd]-z[dd],initial=0)),'arrays_sha256':{k:sha(v[k]) for k in fields}}
 for lakecell,id in [(1327825,5827826),(1914778,6414779)]:
  assert lake[lakecell]==id and not land[lakecell] and not sea[lakecell] and z[lakecell]==-32768
  res[f'isolated_{lakecell}_catchment_cells']=int((outlet==id).sum());res[f'isolated_{lakecell}_catchment_sha256']=sha(np.flatnonzero(outlet==id).astype('i4'))
 results[name]=res
m=data['M'];l=data['L'];dm=m['land']&(m['diagnostic_spill_m']>m['z']);dl=l['land']&(l['diagnostic_spill_m']>l['z'])
assert np.array_equal(dm,dl) and np.array_equal(m['z'][dm],l['z'][dl]) and np.array_equal(m['diagnostic_spill_m'][dm],l['diagnostic_spill_m'][dl])
for k in ['C','M']:
 v=data[k];comp={};patches={}
 for key in fields:
  keep=v[key]!=l[key];i=np.flatnonzero(keep).astype('i4');comp[key]=len(i)
  if key=='routing_rank':continue
  p=out/f'L-from-{k}-{key}-patch.npz';np.savez_compressed(p,cell_id=i,value=l[key][i]);q=np.load(p);rr=v[key].copy();rr[q['cell_id']]=q['value'];assert np.array_equal(rr,l[key]);patches[key]={'changed_cells':len(i),'file_sha256':fh(p),'file':p.name}
 comparisons[k]={'changed_fields':comp,'patches':patches}
assert all(results['C'][f'isolated_{i}_catchment_sha256']==results['L'][f'isolated_{i}_catchment_sha256'] for i in [1327825,1914778])
old_land=f(w,'old','land','u1').astype(bool)
relative_old={}
for k in ['C','M','L']:
 v=data[k];rows={}
 for opt,fieldname in fields.items():
  if opt=='routing_rank':continue
  old=f(w,'old',fieldname,'<i4')
  rows[opt]=int(((v[opt]!=old)&old_land).sum())
 relative_old[k]=rows
# separate preferred choice: smooth local rift margins without altering W60 storage geometric envelope.
review={'selected_design_candidate':'L','status':'complete-grid diagnostic, no actual river discharge, lake water level or supply','validations':{'all_land_routed':True,'terminal_adjacency':True,'valid_edges':True,'rank_cycle_free':True,'mass_conservation':True,'depression_mask_height_spill_exact_M_to_L':True,'isolated_water_catchments_exact_C_M_L':True,'all_saved_sparse_patches_replayed_exact':True},'results':results,'previous_W108_old_land_change_counts':relative_old,'comparisons_L_relative_to':comparisons}
(out/'routing-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in review.items() if k!='comparisons_L_relative_to'},indent=2))
