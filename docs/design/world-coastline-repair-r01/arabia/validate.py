import numpy as np,json,hashlib
from scipy import ndimage as ndi
from pathlib import Path
P=Path(__file__).parent;S=P.parent/'livs-w106-source';R=json.load(open(P/'review.json'));L=np.load(S/'effective-physical.npz')['landmask'];atl=np.load(P/'effective-atlas-candidate.npz')['territorial_index'];hubs=json.load(open(S/'W105-hubs.json'))
hi=np.array([x['cell_id'] for x in hubs]);path=np.array(R['source_route_cells']);oldSea,_=ndi.label(~L,ndi.generate_binary_structure(2,1));sz=np.bincount(oldSea.ravel());mo=1+sz[1:].argmax();tests=[];rep={}
def check(name,ok): tests.append({'check':name,'pass':bool(ok)})
check('397 old hub records',len(hi)==397)
for v,d in R['variants'].items():
 z=np.load(P/(v+'-patch.npz'));r,c,l=z['rows'],z['cols'],z['land'];new=L.copy();new[r,c]=l
 check(v+' sparse fields aligned',r.ndim==1 and r.shape==c.shape==l.shape)
 check(v+' changed cells unique',len(np.unique(r*3000+c))==len(r))
 check(v+' actual changes only',np.all(L[r,c]!=l))
 check(v+' existing land/territory retained',np.all(new[L]) and np.all(new[atl>0]))
 check(v+' no 397 hub location changes',np.all(new.flat[hi]==L.flat[hi]))
 check(v+' source cut only',d['outside_cut_changes']==0)
 check(v+' no R04 gulf deletion overwritten',d['R04_removed_water_restored']==0)
 check(v+' no old components joined',not d['old_land_merged'])
 check(v+' continuous water route',d['corridor_four_neighbor_continuity'])
 seas,_=ndi.label(~new,ndi.generate_binary_structure(2,1));ss=np.bincount(seas.ravel());mn=1+ss[1:].argmax()
 # same largest ocean connection (no seam joining needed in this local map test, actual depths unknown)
 rp=seas[path[:,0],path[:,1]];op=oldSea[path[:,0],path[:,1]]
 check(v+' route belongs to continuous largest ocean',np.all(rp==mn) and np.all(op==mo))
 check(v+' whole world land within 35–40%',.35<=new.mean()<=.40)
 check(v+' nine reference coverages',len(d['target_coverage'])==9)
 check(v+' added cells count agrees',len(r)==d['added_cells'])
 rep[v]={'land_fraction_pct':100*float(new.mean()),'route_largest_ocean': bool(np.all(rp==mn)), 'route_length_cells':len(path), 'ocean_component_cells':int(ss[mn]), 'ocean_cells_previous_largest_retained':int(((oldSea==mo)&(seas==mn)).sum()),'ocean_cells_stranded_from_old_largest':int(((oldSea==mo)&~new&(seas!=mn)).sum()),'hubs_unchanged':len(hi)}
check('C preferred bytes equal', (P/'preferred-patch.npz').read_bytes()==(P/'C-patch.npz').read_bytes())
q={'checks':tests,'passed':sum(x['pass'] for x in tests),'failed':[x['check'] for x in tests if not x['pass']],'metrics':rep,'patch_sha256':hashlib.sha256((P/'preferred-patch.npz').read_bytes()).hexdigest(),'limitations':'raster topology only, no marine navigability, terrain, geopolitical allocation or supply acceptance'}
(P/'validation.json').write_text(json.dumps(q,ensure_ascii=False,indent=2));print(q)
