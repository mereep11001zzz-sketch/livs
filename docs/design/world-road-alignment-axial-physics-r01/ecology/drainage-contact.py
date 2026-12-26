#!/usr/bin/env python3
"""Same road contact cells and nearby water geometry. Candidate drainage only, not hydraulic flow or flood."""
import pathlib,sys,json,hashlib,numpy as np
from scipy import ndimage
b=pathlib.Path(sys.argv[1]);source=pathlib.Path(sys.argv[2]);o=pathlib.Path(sys.argv[3]);o.mkdir(exist_ok=True,parents=True);names=sys.argv[4:]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
q=np.load(source);ids=np.unique(np.r_[q['cell_a'],q['cell_b']]).astype('i4');assert len(ids)==28004
land=np.fromfile(b/'D-land.bin','u1').reshape(1500,3000).astype(bool);assert land.ravel()[ids].all()
m=np.zeros(4500000,bool);m[ids]=True;m=m.reshape(1500,3000);near=ndimage.maximum_filter(m.astype(np.uint8),size=7,mode=('nearest','wrap')).astype(bool)&land
summary={};arrays={};base=None
for n in names:
 z=np.fromfile(b/f'{n}-z.bin','<i2').reshape(1500,3000);acc=np.fromfile(b/f'{n}-acc.bin','<i4').reshape(1500,3000);spill=np.fromfile(b/f'{n}-spill.bin','<i4').reshape(1500,3000);nxt=np.fromfile(b/f'{n}-next.bin','<i4').reshape(1500,3000);out=np.fromfile(b/f'{n}-out.bin','<i4').reshape(1500,3000)
 assert np.all(spill[land]>=z[land]) and acc[land].min()>0
 ac=acc.ravel()[ids];sp=(spill-z).ravel()[ids];over=ndimage.maximum_filter(acc,size=7,mode=('nearest','wrap')).ravel()[ids]
 vals={'road_cells_acc100':ac>=100,'road_cells_acc1000':ac>=1000,'road_cells_positive_spill':sp>0,'road_cells_near7x7_acc100':over>=100,'road_cells_near7x7_acc1000':over>=1000}
 if base is None:base=vals
 r={'road_geometry_contact_counts':{k:int(v.sum()) for k,v in vals.items()},'new_vs_D':{k:int((v&~base[k]).sum()) for k,v in vals.items()},'removed_vs_D':{k:int((base[k]&~v).sum()) for k,v in vals.items()},'nearby_land_with_acc100':int(np.sum(near&(acc>=100))),'nearby_land_with_acc1000':int(np.sum(near&(acc>=1000))),'nearby_land_positive_spill':int(np.sum(near&(spill>z))), 'road_positive_spill_height_p50_p95_max_m':np.percentile(sp[sp>0],[50,95,100]).tolist() if (sp>0).any() else [0,0,0], 'source_sha256':{k:sha(b/f'{n}-{k}.bin') for k in ['z','acc','spill','next','out']}}
 # Exact road contact cells retained, count flags not route capacity. Basin/catchment IDs and height remain fixed per candidate.
 for k,a0 in [('accum_cells',ac),('spill_above_ground_m',sp),('near7x7_max_accum',over),('next_cell',nxt.ravel()[ids]),('outlet_id',out.ravel()[ids])]:arrays[n+'_'+k]=a0.astype('i4')
 summary[n]=r
np.savez_compressed(o/'road-drainage-contact-cells.npz',cell_id=ids,**arrays)
report={'same_frozen_unique_road_nodes':len(ids),'same_neighborhood_land_cells':int(near.sum()),'source_road_contract_sha256':sha(source),'cases':summary,'readiness':'Drainage contact/catchment screening only: older W109 thresholds 100/1000 native accumulation cells and positive diagnostic spill; identify newly changed need-for-crossing or geotechnical survey at unchanged roads. Do not force old convergences to persist in legitimate F/K topography or infer actual flood depth, discharge, culvert capacity, water availability or final road design. Need actual hydrology and local engineered route verification for decisions.','arrays_sha256':sha(o/'road-drainage-contact-cells.npz'),'adopted':False}
(o/'drainage-contact-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({n:summary[n] for n in names},indent=2))
