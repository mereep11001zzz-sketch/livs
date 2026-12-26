#!/usr/bin/env python3
from pathlib import Path
import sys,json,csv,hashlib
import numpy as np
from scipy import ndimage as ndi
here=Path(__file__).parent
orig=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design')
target=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/tmp/livs-w104-population/country-comparison.json')
out=Path(sys.argv[3]) if len(sys.argv)>3 else here
out.mkdir(parents=True,exist_ok=True)
def digest(a):return hashlib.sha256(a.tobytes(order='C')).hexdigest()
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources={'atlas':('world-minashiro-r01/effective-atlas-candidate.npz','territorial_index','e79ad5c390e138ec36dae0162fe22f441d0f10b8c2632616ff9c2a5d970c9069'),'population':('world-population-r01/population-grid.npz','population','fc8bdbdee2a08ad7223308c680f3105756712fad64fe890b240531f491c8280b'),'urban':('world-cities-r01/urban-grid.npz','urban_population','6a3324951585109a9775eb5a8615c4f4eee9fb230e5fe09b47a7456596719247')}
prov={}
arrays={}
for k,(path,field,expected) in sources.items():
 f=orig/path
 a=np.load(f)[field]
 sha=digest(a); assert sha==expected,(k,sha)
 arrays[k]=a
 prov[k]={'relative_path':path,'field':field,'sha256_ndarray':sha,'sha256_file':filehash(f),'shape':a.shape,'dtype':str(a.dtype)}
atlas=arrays['atlas'];oldp=arrays['population'];oldu=arrays['urban'];oldr=oldp-oldu
assert atlas.shape==oldp.shape==oldu.shape==(1500,3000)
assert (oldr>=0).all()
R=1250; cell_area=4*np.pi*R**2/atlas.size
base=json.loads(target.read_text()); rows=base['rows']
assert len(rows)==172 and base['version']=='WORLD104-population-audit-v1'
assert base['summary']['counts']['matched_proxy_countries']==165 and 'P063' in base['summary']['counts']['no_disjoint_reference'], 'screened W104 only'
targets={r['raw_id']:r for r in rows}
ids=json.loads((orig/'world-borders-r01/atlas-review.json').read_text())['id_grid_index']
assert set(ids[1:173])==set(targets)
assert sum(r['candidate_population'] for r in rows)==500_000_000
assert sum(r['candidate_urban'] for r in rows)==350_000_000
assert sum(r['candidate_rural'] for r in rows)==150_000_000
flat=atlas.ravel(); newu=np.zeros(atlas.size,np.int32);newr=newu.copy()
# exact arithmetic. tie break row-major cell ID. Preserve each nonzero support (no new nonzero from old zero).
def alloc(old,t,idx):
 w=old.ravel()[idx].astype(np.int64); s=int(w.sum())
 assert s>0 or t==0
 if s==0:return np.zeros(len(idx),np.int32)
 n=w*t; a=n//s; rem=n%s; residual=t-int(a.sum())
 eligible=np.flatnonzero(w>0)
 assert residual<=len(eligible)
 if residual:
  order=np.lexsort((idx[eligible],-rem[eligible]))
  a[eligible[order[:residual]]]+=1
 assert int(a.sum())==t and not np.any((a>0)&(w==0))
 return a.astype(np.int32)
for k in range(1,173):
 rid=ids[k];row=targets[rid];idx=np.flatnonzero(flat==k)
 assert len(idx)==row['land_cells'],(rid,len(idx),row['land_cells'])
 assert oldp.ravel()[idx].sum()==row['baseline_population']
 assert oldu.ravel()[idx].sum()==row['baseline_urban']
 assert row['candidate_urban']+row['candidate_rural']==row['candidate_population']
 newu[idx]=alloc(oldu,row['candidate_urban'],idx)
 newr[idx]=alloc(oldr,row['candidate_rural'],idx)
u=newu.reshape(atlas.shape);r=newr.reshape(atlas.shape);p=u+r
assert u.sum()==350_000_000 and r.sum()==150_000_000 and p.sum()==500_000_000
assert not np.any(p[(atlas<1)|(atlas>172)])
assert not np.any((u>0)&(oldu==0)) and not np.any((r>0)&(oldr==0))
assert np.all(u>=0) and np.all(r>=0)
np.savez_compressed(out/'population-candidate.npz',urban_population=u,rural_population=r)
# Source proof and basic schema available before component diagnostics.
prov['W104_target']={'file_name':target.name,'sha256_file':filehash(target),'version':base['version'],'scenario':'recommended75 screened P063 excluded'}
(out/'grid-manifest.json').write_text(json.dumps({'version':'WORLD105-GRID-R01','sources':prov,'fields':{'urban_population':{'sha256_ndarray':digest(u),'dtype':'int32','shape':list(u.shape),'sum':int(u.sum())},'rural_population':{'sha256_ndarray':digest(r),'dtype':'int32','shape':list(r.shape),'sum':int(r.sum())}},'derived_population_sum':int(p.sum()),'candidate_npz_sha256':filehash(out/'population-candidate.npz'),'semantics':'country masked integer counts per equal-area W71 cell; urban/rural may coexist in a cell, no physical land use, boundary or city catchment inferred','allocation':'exact largest remainder old W73 urban counts; old W72 population minus W73 for rural; country-by-country; no cross-border or old-zero support expansion'},ensure_ascii=False,indent=2)+'\n')
print('grid ready', (out/'population-candidate.npz').stat().st_size, flush=True)
# Connected components on existing country mask, four neighbors incl longitude wrap; no diagonal or polar joins.
def components(k,idx):
 iy,ix=np.divmod(idx,atlas.shape[1]); y0,y1=int(iy.min()),int(iy.max())+1;x0,x1=int(ix.min()),int(ix.max())+1
 mask=atlas[y0:y1,x0:x1]==k
 lab,n=ndi.label(mask,structure=np.array([[0,1,0],[1,1,1],[0,1,0]],np.uint8))
 if x0==0 and x1==atlas.shape[1]:
  # Seam wrap for country cells at adjacent first/last columns in same row.
  parent=np.arange(n+1)
  def root(x):
   while x!=parent[x]:parent[x]=parent[parent[x]];x=parent[x]
   return x
  for a,b in zip(lab[:,0],lab[:,-1]):
   if a and b:
    aa=root(a);bb=root(b);parent[max(aa,bb)]=min(aa,bb)
  roots=np.array([root(a) for a in range(n+1)])
  lab=roots[lab]
 l=lab[iy-y0,ix-x0]
 unique, inv=np.unique(l,return_inverse=True)
 cc=np.bincount(inv); up=np.bincount(inv,weights=u.ravel()[idx]).astype(np.int64);rp=np.bincount(inv,weights=r.ravel()[idx]).astype(np.int64)
 pp=np.bincount(inv,weights=oldp.ravel()[idx]).astype(np.int64)
 # row-major minimum cell ID remains reproducible component key, not island ID.
 mins=np.full(len(unique),np.iinfo(np.int64).max);np.minimum.at(mins,inv,idx)
 ret=[{'component_min_cell_id':int(mins[i]),'land_cells':int(cc[i]),'population':int(up[i]+rp[i]),'urban':int(up[i]),'rural':int(rp[i]),'old_population':int(pp[i])} for i in np.argsort(-cc,kind='stable')]
 return ret
summary=[];allcomponents=[]
for k in range(1,173):
 rid=ids[k];row=targets[rid];idx=np.flatnonzero(flat==k)
 pp=p.ravel()[idx];uu=u.ravel()[idx];rr=r.ravel()[idx]
 comp=components(k,idx)
 assert sum(x['population'] for x in comp)==row['candidate_population'] and sum(x['land_cells'] for x in comp)==len(idx)
 top=sorted(range(len(idx)),key=lambda i:(-int(pp[i]),int(idx[i])))[:3]
 peak=[{'cell_id':int(idx[i]),'population':int(pp[i]),'urban':int(uu[i]),'rural':int(rr[i])} for i in top]
 wf=row['W88_urban_footprint_km2_candidate_not_actual'];diag=round(int(uu.sum())/wf,3) if wf else None
 s={'raw_id':rid,'name_ja':row['name_ja'],'country_grid_index':k,'land_cells':len(idx),'area_km2':row['area_km2'],'population':int(pp.sum()),'urban':int(uu.sum()),'rural':int(rr.sum()),'old_population':row['baseline_population'],'old_urban':row['baseline_urban'],'population_positive_cells':int(np.count_nonzero(pp)),'urban_positive_cells':int(np.count_nonzero(uu)),'rural_positive_cells':int(np.count_nonzero(rr)),'peak_population_cell':int(pp.max()),'peak_urban_cell':int(uu.max()),'peak_density_per_km2':round(float(pp.max())/cell_area,3),'peak_old_population_cell':int(oldp.ravel()[idx].max()),'cells_with_pop_density_ge_500':int((pp>=500*cell_area).sum()),'cells_with_pop_density_ge_2000':int((pp>=2000*cell_area).sum()),'top_three_cells':peak,'component_count':len(comp),'components_population_without_old_support':0,'largest_components':comp[:8],'baseline_hub_count':row['baseline_hub_count'],'candidate_avg_urban_per_old_hub_diagnostic':row['candidate_avg_urban_per_old_hub_diagnostic_only'],'W88_urban_footprint_km2_candidate_not_actual':wf,'candidate_urban_per_old_W88_footprint_diagnostic':diag,'W104_flags':row['flags'],'status':'counts allocated; no actual settlement, housing capacity, transport or natural supply acceptance'}
 summary.append(s);allcomponents.extend({'raw_id':rid,**c} for c in comp)
assert sum(s['urban'] for s in summary)==350_000_000 and sum(s['rural'] for s in summary)==150_000_000 and len(summary)==172
(out/'country-grid-summary.json').write_text(json.dumps({'schema_version':'WORLD105-GRID-R01','cell_area_km2':cell_area,'rows':summary},ensure_ascii=False,indent=2)+'\n')
with (out/'country-grid-summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(summary[0]));wr.writeheader();wr.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in s.items()} for s in summary)
with (out/'country-components.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(allcomponents[0]));wr.writeheader();wr.writerows(allcomponents)
# Reload and independently validate array hashes and all country totals.
check=np.load(out/'population-candidate.npz')
ok={'shape_exact':check['urban_population'].shape==check['rural_population'].shape==atlas.shape,'dtype_int32':check['urban_population'].dtype==check['rural_population'].dtype==np.int32,'reload_equal':np.array_equal(check['urban_population'],u) and np.array_equal(check['rural_population'],r),'all_172_country_totals_exact':all(s['population']==targets[s['raw_id']]['candidate_population'] and s['urban']==targets[s['raw_id']]['candidate_urban'] and s['rural']==targets[s['raw_id']]['candidate_rural'] for s in summary),'no_outside_country_population':not np.any(p[(atlas<1)|(atlas>172)]),'no_negative':bool((u>=0).all() and (r>=0).all()),'no_new_support':not np.any((u>0)&(oldu==0)) and not np.any((r>0)&(oldr==0)),'world_totals_exact':bool(u.sum()==350_000_000 and r.sum()==150_000_000 and p.sum()==500_000_000),'old_array_hashes_equal':all(digest(arrays[k])==v[2] for k,v in sources.items()),'all_component_population_and_area_preserved':sum(c['population'] for c in allcomponents)==500_000_000 and sum(c['land_cells'] for c in allcomponents)==int(np.count_nonzero((atlas>=1)&(atlas<=172))),'P063_screened':next(s for s in summary if s['raw_id']=='P063')['population']==203}
assert all(ok.values()),ok
(out/'validation.json').write_text(json.dumps({'passed':len(ok),'failed':[],'checks':{k:bool(v) for k,v in ok.items()},'country_count':172,'components':len(allcomponents),'cell_area_km2':cell_area,'world_population':int(p.sum()),'world_urban':int(u.sum()),'world_rural':int(r.sum()),'positive_cells':{'population':int(np.count_nonzero(p)),'urban':int(np.count_nonzero(u)),'rural':int(np.count_nonzero(r))},'artifact_sizes':{f.name:f.stat().st_size for f in out.iterdir() if f.is_file()}},ensure_ascii=False,indent=2)+'\n')
print('done',len(ok),len(allcomponents))
