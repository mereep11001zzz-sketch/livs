#!/usr/bin/env python3
"""Independent read-back verification of global candidate IDs, grids and source totals."""
import sys,json,csv,numpy as np
from pathlib import Path
D,P,C,O=map(Path,sys.argv[1:5])
t={r['raw_id']:r for r in csv.DictReader(open(C,encoding='utf-8-sig'))}
names=list(csv.DictReader(open(D/'world-cities-r01/names.tsv'),delimiter='\t'));ids={r['id']:i+1 for i,r in enumerate(names)}
old=list(csv.DictReader(open(D/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];p=np.load(P);u=p['urban_population'];r=p['rural_population'];cm=np.load(O/'catchment-maps.npz');om=cm['old_hub_index'];nm=cm['new_hub_index']
hubs=json.load(open(O/'hubs.json'));countries=json.load(open(O/'countries.json'));comps=json.load(open(O/'components.json'));v=json.load(open(O/'validation.json'))
h={z['hub_id']:z for z in hubs}; m={z['map_index']:z for z in hubs}
check_count=0
def ck(c,msg):
 global check_count
 check_count+=1
 if not c: raise AssertionError(msg)
ck(len(h)==len(m)==len(hubs),'unique keys')
ck(len(old)==356,'old size')
ck((u.sum(),r.sum())==(350000000,150000000),'world total')
ck(not ((u==0)&((om!=0)|(nm!=0))).any(),'zero population assignment')
for x in old:
 q=h[x['hub_id']];ck(q['kind']=='retained' and q['cell_id']==int(x['cell_id']) and q['country_id']==x['country_id'],'old '+x['hub_id'])
for z in hubs:
 seq=z['map_index']; idx=ids[z['country_id']]
 ck(a.ravel()[z['cell_id']]==idx,'site country')
 ck(int(u[nm==seq].sum())==z['land_connected_catchment_urban'],'catchment pop')
 ck(not (a[nm==seq]!=idx).any(),'country assignment')
 if z['kind']=='retained':ck(not (a[om==seq]!=idx).any(),'old country assignment')
 else:ck(not (om==seq).any(),'old candidate leakage')
for x in countries:
 cid=x['country_id']; mask=a==ids[cid]; cc=t[cid]
 ck(int(u[mask].sum())==int(cc['candidate_urban'])==x['urban'],'country urban')
 ck(int(r[mask].sum())==int(cc['candidate_rural'])==x['rural'],'country rural')
 ck(int(u[mask&(om==0)].sum())==x['old_unconnected_urban'],'old no link')
 ck(int(u[mask&(nm==0)].sum())==x['new_unconnected_urban'],'new no link')
 co=[z for z in comps if z['country_id']==cid]
 ck(sum(z['urban'] for z in co)==x['urban'] and sum(z['rural'] for z in co)==x['rural'],'component sums')
 ck(sum(z['urban'] for z in co if z['all_hubs']==0)==x['new_unconnected_urban'],'component no link')
ck(sum(x['land_components'] for x in countries)==323,'total components')
ck(sum(x['new_hub_proposals'] for x in countries)==v['new_sites'],'new count')
ck(sum(x['new_unconnected_urban'] for x in countries)==v['new_unconnected_urban'],'global unconnected')
result={'checks':check_count,'failed':0,'old_hub_id_cell_pairs':356,'record_count':len(hubs),'countries':len(countries),'land_components':323,'verified_scope':'original grid conservation, IDs/cells, country masks, saved map/catchment and disconnected components; actual travel and capacity not verified'}
(O/'independent-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
