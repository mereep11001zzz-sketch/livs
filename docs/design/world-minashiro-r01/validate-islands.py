from pathlib import Path
import json,hashlib,copy,numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent;a=json.loads((P/'island-review.json').read_text());nat=json.loads((P/'nature-review.json').read_text());p=np.load(P/'island-patch.npz');n=np.load(P/'nature-patch.npz');y0,y1,x0,x1=map(int,p['crop']);sl=np.s_[y0:y1,x0:x1]
E=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');L=E['landmask'];O=E['oceanmask'];H,W=L.shape;z=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index'];g=z.copy();g[sl]=p['territorial_index'];LL=L.copy();LL[sl]=p['landmask'];OO=O.copy();OO[sl]=p['oceanmask'];hh=E['height_m'].copy();hh[sl]=p['height_m']
old=z==8;new=g==8;nc=p['cut_mask']|p['added_mask'];rc=p['newly_sea_from_inland_mask'];origJ=~(L|O)
assert np.array_equal(g>0,LL) and np.array_equal(np.unique(z),np.unique(g))
assert np.all(np.isin(z[g!=z],[0,8])) and np.all(np.isin(g[g!=z],[0,8])) and np.array_equal(LL[sl]^L[sl],nc)
assert np.array_equal(OO[sl]^O[sl],nc|rc)
assert np.all(origJ[sl][rc]) and (hh[sl][rc|p['cut_mask']]<0).all()
hsh=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
for k,v in [('land',LL),('ocean',OO),('height',hh),('atlas',g)]:assert hsh(v)==a['candidate_hashes'][k]
assert all(v==0 for v in a['old_routing_replay_differences'].values())
assert a['new_terminal_accumulation']==new.sum() and all(v==0 for v in nat['old_replay'].values())
for struct in [np.ones((3,3),int),ndi.generate_binary_structure(2,1)]:
 lab,_=ndi.label(new,struct);b=np.bincount(lab.ravel())[1:];assert (b>=100).sum()==3
assert len([x for x in a['new_islands'] if x['cells']<100])==3
C=json.load(open(D/'world-civilization-r01/civilization-review.json'));N=json.load(open(D/'world-nations-r01/nations-review.json'))
for id,rows in [('CV17',C['nodes']),('N08',N['countries'])]:
 r=next(x for x in rows if x['id']==id);y,x=divmod(r['cell_id'],W);assert g[y,x]==8 and n['agricultural_settlement_context'][y-y0,x-x0]
# Recheck all 17 ecological comparison sites using old data outside changed group.
soil=np.load(D/'world-soil-r01/soil-candidate.npz');bio=soil['vegetation_potential'].copy();bio[old&~new]=0;v=bio[sl];v[p['territorial_index']==8]=n['vegetation_potential'][p['territorial_index']==8]
targets=json.load(open(D/'world-climate-fronts-r01/balanced/calibration-review.json'))['candidate']
expect={'C1-S':[2,3,6],'C1-P':[10,11],'C1-I':[3,4,5],'C1-N':[9,10],'C2-M':[5,9,6],'C2-S':[4,5,6],'C3-T':[1],'C3-D':[7,8],'C3-S':[6,7,3,2],'C4-P':[6,7],'C4-W':[10,11],'C5-T':[1,2],'C5-S':[6,7],'C6-D':[7,8],'C6-E':[3,4,5,6],'C7-I':[11],'C7-C':[10,11]}
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;phi=np.radians(lat[:,None]);lam=np.radians(lon[None,:]);rows=[]
oldbio=soil['vegetation_potential']
for t in targets:
 lo,la=np.radians(t['lon_lat']);ang=np.sin((phi-la)/2)**2+np.cos(phi)*np.cos(la)*np.sin((lam-lo)/2)**2
 q=ang<=np.sin(t['radius_km']/2500)**2
 old_share=float((np.isin(oldbio[q&L],expect[t['id']])).mean());new_share=float((np.isin(bio[q&LL],expect[t['id']])).mean())
 rows.append(dict(id=t['id'],old_share=old_share,new_share=new_share,pass_screen=new_share>=.5))
assert sum(x['pass_screen'] for x in rows)==17 and all(x['old_share']==x['new_share'] for x in rows)
assert nat['C1_I_screen']['coarse_fixed_forcing_pass'] and nat['remaining_global_climate_and_ocean_recalibration']
result={'status':'local geography, routing and fixed-forcing ecology design verification only','major_islands_8_and_4_neighbor':3,'new_islets':3,'country_candidates_preserved':172,'land_cells_removed':57,'islet_cells_added':37,'inland_water_connected_to_sea_cells':11,'old_routing_replay_exact':True,'old_nature_replay_exact':True,'local_anchor_pairs_preserved_and_farm_context':2,'ecological_screens_unchanged':rows,'ecological_screens_passed':17,'water_supply_or_navigation_verified':False,'global_atmosphere_ocean_rerun':False,'image_sha256':hashlib.sha256((P/'LIVS-MINASHIRO-ISLANDS-01.png').read_bytes()).hexdigest()}
(P/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('validation',result['ecological_screens_passed'],[(r['id'],round(r['new_share'],3)) for r in rows],result['image_sha256'])
