from pathlib import Path
import json,hashlib,copy,numpy as np
P=Path(__file__).resolve().parent;D=P.parent;a=json.loads((P/'atlas-review.json').read_text())
z=np.load(P/'atlas-candidate.npz')['territorial_index'];r=np.load(D/'world-resources-r01/resources-candidate.npz');L=r['landmask'];ref=np.load(P/'reference-raster.npz');core=ref['source_warped_core'];raw=ref['source_filled_same_land'];w=np.load(D/'world-water-terrain-r01/routed/watershed-candidate.npz');h=np.load(D/'world-water-terrain-r01/elevation-candidate.npz')['height_m']
N=json.loads((D/'world-nations-r01/nations-review.json').read_text())['countries'];Nmap={n['id']:n for n in N}
hsh=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
assert a['grid_hash']==hsh(z) and a['land_hash']==hsh(L) and a['source_core_hash']==hsh(core) and a['source_filled_hash']==hsh(raw) and a['natural_height_hash']==hsh(h) and a['outlet_hash']==hsh(w['outlet_id'])
ids=a['id_grid_index'];counts=np.bincount(z.ravel(),minlength=len(ids))
def check(a):
 assert 150<=a['country_count']<=200 and a['country_count']==len(a['territories'])==172
 assert len({x['id'] for x in a['territories']})==172 and a['named_prototypes']==30 and a['anonymous_regions']==142
 assert np.array_equal(z>0,L)
 for n in N:assert ids[int(z.ravel()[n['cell_id']])]==n['id']
 for x in a['territories']:assert counts[ids.index(x['id'])]==x['cell_count'] and x['status'].startswith('territorial candidate')
 assert a['territorial_candidate_cells']+a['c7_reserved_cells']+a['unresolved_microisland_cells']==a['land_cells']==int(L.sum())
 assert a['c7_reserved_cells']==counts[ids.index('C7-RESERVED')] and a['unresolved_microisland_cells']==counts[ids.index('ISLE-UNRESOLVED')]
 assert a['calendar_global_ratification_verified']==False and a['political_layer_does_not_determine_language'] and not a['minashiro_island_target_3_to_4_confirmed']
 assert Nmap['N03']['family_candidate_id']==Nmap['N04']['family_candidate_id'] and ids.index('N03')!=ids.index('N04')
 assert len({Nmap[x]['family_candidate_id'] for x in ['N06','N07','N08']})==3 and len({ids.index(x) for x in ['N06','N07','N08']})==3
 assert [len(x) for x in a['earlier_exchange_sample_groups']]==[11,4,2]
check(a);neg=[]
for label,fn in [('国数の改変',lambda z:z.update(country_count=30)),('暫定国域を正式採用',lambda z:z['territories'][0].update(status='adopted')),('面積収支の欠落',lambda z:z.update(territorial_candidate_cells=0)),('暦の世界普及を確認済み扱い',lambda z:z.update(calendar_global_ratification_verified=True)),('言語と政治境界の混同',lambda z:z.update(political_layer_does_not_determine_language=False)),('ミナシロの島数を合格扱い',lambda z:z.update(minashiro_island_target_3_to_4_confirmed=True))]:
 b=copy.deepcopy(a);fn(b)
 try:check(b)
 except AssertionError:neg.append(label)
 else:raise AssertionError(label)
report={'status':'territorial candidate integrity only','regions':172,'named_anchors_preserved':30,'anonymous':142,'fixed_land_and_nature_hashes_match':True,'land_adjacencies':len(a['land_adjacencies']),'reserved_polar_cells':a['c7_reserved_cells'],'unresolved_islet_cells':4,'negative_cases_rejected':neg,'minashiro_major_land_component_count':len(a['minashiro_major_land_components_cells']),'early_exchange_groups':[11,4,2],'image_sha256':hashlib.sha256((P/'LIVS-WORLD-ATLAS-01.png').read_bytes()).hexdigest(),'territories_adopted':False}
(P/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(report)
