#!/usr/bin/env python3
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();s=a.source
files=['elevation-candidate.npz','island-patch.npz','terrain-C-patch.npz','L-from-C-height-patch.npz','territorial-allocation-candidate.npz','combined-land-topology.npz']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
z=np.load(s/files[0])['height_m'].copy();v=np.load(s/files[1]);y0,y1,x0,x1=v['crop'];z[y0:y1,x0:x1]=v['height_m'];v=np.load(s/files[2]);z[v['rows'],v['cols']]=v['height_m'];v=np.load(s/files[3]);z.ravel()[v['cell_id']]=v['height_m'];g=np.load(s/files[4])['territorial_index_candidate'];o=np.load(s/files[5])['largest_ocean_4near'];land=np.load(s/files[5])['landmask'];assert np.all(land[np.isin(g,[175,176,177,178,179])]);assert np.all(z[land]>0)
r,c=np.indices(g.shape,sparse=True);dist=distance_transform_edt(~o)
masks={'OMN':g==175,'ARE':g==176,'KWT':g==177,'QAT':g==178,'PSX':g==179,
'OMN_south_coast':(g==175)&(r>=530)&(c>=1835)&(c<=1860)&(dist<=3),
'OMN_south_interior':(g==175)&(r>=515)&(r<530)&(c>=1835)&(c<=1860)&(dist>=7),
'OMN_south_ridge_search':(g==175)&(r>=515)&(c>=1835)&(c<=1860)&(dist>3)&(dist<=12),
'OMN_hajar':(g==175)&(r>=445)&(r<475)&(z>=400),
'OMN_hajar_interior':(g==175)&(r>=445)&(r<475)&(z<=100)&(c<=1865),
'ARE_NE':(g==176)&(r<450)&(c>=1860)&(z>=250),
'ARE_SW':(g==176)&(r>=455)&(c<1855)&(z<=100),
'PSX_west':(g==179)&(c<=1714),'PSX_east':(g==179)&(c>1714)}
rows={}
for k,m in masks.items():
 i=np.flatnonzero(m);y=i//3000;x=i%3000;ci=(y//5)*600+x//5
 lon=(x+.5)*360/3000-180;lat=np.degrees(np.arcsin(1-2*(y+.5)/1500))
 h=z.ravel()[i];assert len(i)
 hold=((y//5+x//5)%2)==1
 rows[k]={'cell_ids':i.tolist(),'coarse_ids':np.unique(ci).tolist(),'coarse_weights':np.unique(ci,return_counts=True)[1].tolist(),'holdout_cell_ids':i[hold].tolist(),'heldout_coarse_ids':np.unique(ci[hold]).tolist(),'replicate_even_cell_ids':i[~hold].tolist(),'fine_cells':len(i),'coarse_cells':len(np.unique(ci)),'coarse_holdout_cells':len(np.unique(ci[hold])),'mean_lon_lat':[float(lon.mean()),float(lat.mean())],'bbox_grid':[int(y.min()),int(y.max()),int(x.min()),int(x.max())],'bbox_lon_lat':[float(lon.min()),float(lon.max()),float(lat.min()),float(lat.max())],'height_m_min_mean_max':[int(h.min()),float(h.mean()),int(h.max())],'height_m':h.tolist(),'mean_grid_distance_to_sea':float(dist.ravel()[i].mean())}
assert [rows[k]['fine_cells'] for k in ['OMN','ARE','KWT','QAT','PSX']]==[2954,780,137,125,47]
pairs=[('OMN_south_coast','OMN_south_interior'),('OMN_hajar','OMN_hajar_interior'),('ARE_NE','ARE_SW')]
assert all(not(set(rows[x]['coarse_ids'])&set(rows[y]['coarse_ids'])) for x,y in pairs)
assert all(rows[k]['coarse_holdout_cells']>=2 for pair in pairs for k in pair)
data={'source_commit':'aa8ecba','geometry_sources_sha256':{f:sha(s/f) for f in files},'height_L_decoded_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'selection':'geometry-only, exact group fine IDs, no climate data loaded; heldout checkerboard odd coarse rows+cols','groups':rows,'coarse_disjoint_pairs':pairs}
a.output.write_text(json.dumps(data,indent=2)+'\n')
for k,x in rows.items():print(k,x['fine_cells'],x['coarse_cells'],x['coarse_holdout_cells'],x['height_m_min_mean_max'],x['mean_lon_lat'])

