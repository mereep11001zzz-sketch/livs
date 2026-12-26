#!/usr/bin/env python3
"""WORLD70 outline comparison: real geometry transformed to R04, targeted fictional merge/split.
No existing real-country sovereignty is imported, no actual countries adopted."""
from pathlib import Path
import json,hashlib,numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent
ref=np.load(P/'reference-raster.npz');raw=ref['source_filled_same_land'];core=ref['source_warped_core']
Z=json.loads((P/'reference-summary.json').read_text());codes=Z['codes'];ix={c:i for i,c in enumerate(codes)}
r=np.load(D/'world-resources-r01/resources-candidate.npz');L=r['landmask'];H,W=L.shape;A=4*np.pi*1250**2/L.size
w=np.load(D/'world-water-terrain-r01/routed/watershed-candidate.npz');outlet=w['outlet_id']
h=np.load(D/'world-water-terrain-r01/elevation-candidate.npz')['height_m']
ice=np.load(D/'world-c7-ice-r01/c7-ice-candidate.npz');polar_main=ice['c7_mask']&L;polar=(polar_main|(raw==ix['ATA']))&L;assert not np.any(polar&~L)
srcn=D/'world-nations-r01/nations-review.json';N=json.loads(srcn.read_text())['countries'];Nmap={n['id']:n for n in N}
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
# numeric internal working labels: real reference geometry indices only until mapped to fictional IDs.
a=raw.astype(np.int32);a[~L]=0;a[polar]=-1
# No existing geopolitical dispute or legal status implied: explicitly fictional unions for comparison.
merges=[('IRN','AFG','N02','山麓・高原の複数地域の連合候補'),('BGD','MMR','N04','異なる河川地域の政治連携候補'),('KOR','PRK','N07','半島内の地域協約による統合候補'),('CYN','CYP',None,'島内の協定・統合形状候補')]
change=[]
for old,new,n,why in merges:
 m=a==ix[old];adj=int((ndi.binary_dilation(m)&(a==ix[new])).sum());assert m.any() and adj>0,(old,new,adj)
 a[m]=ix[new];change.append(dict(kind='merge',source_reference_codes=[old,new],nation=n,reason=why,changed_cells=int(m.sum()),adjacent_cells=adj,history_adopted=False))
# France source overseas polygon(s) in C5 split deliberately; a source code never transfers ownership history.
# Restrict to actual separate C5 mainland context instead of source nationality.
m=(a==ix['FRA'])&(r['mainland_reporting']==5)
assert m.any();nxt=178;a[m]=nxt
change.append(dict(kind='detached_region',source_reference_codes=['FRA'],new_work_label=nxt,reason='別大陸の領域は独自の現地史から扱う; 現実の海外領を継承しない',changed_cells=int(m.sum()),history_adopted=False));nxt+=1
# Explicitly split two reference shapes to realize distinct WORLD69 countries.
# Weighted seed distances approximate a candidate divider only within each source region;
# within 35 km of the candidate divider, coherent watershed majority can move the line.
# No language or drainage basin automatically becomes a political border.
def split(c,n1,n2):
 global nxt
 old=ix[c];v=np.flatnonzero(a==old);yy,xx=np.divmod(v,W);ph=np.radians(lat[yy]);lm=np.radians(lon[xx])
 def dist(n):
  lo,la=np.radians(Nmap[n]['anchor_lon_lat'])
  return 2*1250*np.arcsin(np.sqrt(np.clip(np.sin((ph-la)/2)**2+np.cos(ph)*np.cos(la)*np.sin((lm-lo)/2)**2,0,1)))
 sc=dist(n1)-dist(n2);base=sc>0;bas=outlet.ravel()[v];lo,iv=np.unique(bas,return_inverse=True);tot=np.bincount(iv);n2count=np.bincount(iv,weights=base);share=n2count/tot
 # Apply only where basin is substantial and strongly favors one side, near the divider.
 adj=(abs(sc)<35)&(tot[iv]>=100)&((share[iv]>=.75)|(share[iv]<=.25))
 choose=base.copy();choose[adj]=share[iv[adj]]>=.75
 a.ravel()[v[choose]]=nxt
 for n,l in [(n1,old),(n2,nxt)]:assert a.ravel()[Nmap[n]['cell_id']]==l,(c,n,l)
 change.append(dict(kind='split',source_reference_codes=[c],nations=[n1,n2],new_work_label=nxt,reason='異なる地域史候補; 近傍の分水界を考慮した境界試案',changed_cells=int(choose.sum()),watershed_edge_adjusted_cells=int((base!=choose).sum()),history_adopted=False))
 nxt+=1
split('CAN','N20','N23');split('AUS','N28','N29')
# Independent new large reference-free islands. Very small unreferenced islets explicitly reserved, never assigned across sea.
comp,k=ndi.label(L&~polar,structure=np.ones((3,3),int))
for q in np.unique(comp[(a==0)&L&~polar]):
 if not q:continue
 v=(comp==q)&(a==0);size=int(v.sum())
 if size>=100:
  a[v]=nxt;change.append(dict(kind='new_island',new_work_label=nxt,reason='R04で追加された島の独立した領域候補; 実際の国/管轄は未決',changed_cells=size,history_adopted=False));nxt+=1
 else:a[v]=-2
assert np.all(a[L]!=0) and np.all(a[~L]==0)
assert np.array_equal(a==-1,polar)
# Stable named prototypes reserved first, other regions use anonymous IDs (not real country names).
mapping={int(a.ravel()[n['cell_id']]):n['id'] for n in N}
assert len(mapping)==30 and all(i>0 for i in mapping)
active=sorted(int(q) for q in np.unique(a) if q>0)
for i,q in enumerate([q for q in active if q not in mapping],1):mapping[q]=f'P{i:03}'
ids=['OCEAN']+[n['id'] for n in N]+[f'P{i:03}' for i in range(1,len(active)-29)]+['C7-RESERVED','ISLE-UNRESOLVED']
order={c:i for i,c in enumerate(ids)};b=np.zeros_like(a,dtype=np.uint16)
for q,id in mapping.items():b[a==q]=order[id]
b[a==-1]=order['C7-RESERVED'];b[a==-2]=order['ISLE-UNRESOLVED']
assert len(active)==len(ids)-3 and 150<=len(active)<=200
assert np.array_equal(b>0,L)
for n in N:assert ids[int(b.ravel()[n['cell_id']])]==n['id']
# Atlas entries with source reference IDs only, not actual political identity.
rows=[];parts=ndi.find_objects(a,max_label=max(active))
for q,id in sorted(mapping.items(),key=lambda z:order[z[1]]):
 m=a==q;source_counts=np.bincount(raw[m],minlength=len(codes));src=[dict(code=codes[i],cells=int(c)) for i,c in enumerate(source_counts) if c>0]
 lab,num=ndi.label(m[parts[q-1]],structure=np.ones((3,3),int));counts=np.bincount(lab.ravel())[1:]
 # Largest components are a review queue; overseas legal status is not assumed.
 entry=dict(id=id,cell_count=int(m.sum()),land_area_km2=round(float(m.sum()*A),3),reference_footprints=src,land_components_4_neighbor=int(num),major_land_components_cells=sorted([int(c) for c in counts if c>=100],reverse=True),status='territorial candidate; sovereign history, population, names and legal status not approved',name_ja=Nmap[id]['name_ja'] if id in Nmap else None,prototype_anchor=Nmap[id]['anchor_lon_lat'] if id in Nmap else None)
 rows.append(entry)
# Border adjacency through shared land edges, not maritime rights.
pairs=set()
for x,y in [(b[:,:-1],b[:,1:]),(b[:-1,:],b[1:,:]),(b[:,-1],b[:,0])]:
 m=(x!=y)&(x>0)&(y>0)&(x<order['C7-RESERVED'])&(y<order['C7-RESERVED'])
 for i,j in zip(x[m],y[m]):pairs.add(tuple(sorted((ids[int(i)],ids[int(j)]))))
# Regression: language contacts do not determine political boundary; Minashiro archipelago has two major components
# in R04 so do not declare the 3–4 main island target achieved.
assert Nmap['N03']['family_candidate_id']==Nmap['N04']['family_candidate_id']
assert len({Nmap[k]['family_candidate_id'] for k in ['N06','N07','N08']})==3
minashiro=next(x for x in rows if x['id']=='N08')
hsh=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
# historical exchange groups from old ledger are samples, not evidence of modern isolation or standard adoption
hh=json.loads((D/'world-history-r01/history-review.json').read_text())
groups={r['region_id']:{r['region_id']} for r in hh['regions']}
for e in hh['exchange_events']:
 u,v=e['regions'];g=groups[u]|groups[v]
 for k in g:groups[k]=g
gg=sorted([sorted(x) for x in {frozenset(v) for v in groups.values()}],key=lambda z:(-len(z),z))
assert [len(x) for x in gg]==[11,4,2]
# In geographical choice, still require distinct diplomatic events: later communication/transport and ratification, everyday adoption.
report=dict(status='R04 candidate layout based on transformed public-domain modern cartographic footprints; not real-world legal status and not LIVS accepted political boundaries',source_commit='3ea14ad001f58239d6d95865b2f73ace31968fd5',source_reference_blob=Z['source_blob'],country_count=len(active),named_prototypes=30,anonymous_regions=len(active)-30,land_cells=int(L.sum()),territorial_candidate_cells=int(((b>0)&(b<order['C7-RESERVED'])).sum()),c7_reserved_cells=int(polar.sum()),c7_mainland_reserved_cells=int(polar_main.sum()),polar_islands_reference_reserved_cells=int((polar&~polar_main).sum()),unresolved_microisland_cells=int((a==-2).sum()),reference_coverage=Z,changes=change,territories=rows,land_adjacencies=sorted(pairs),id_grid_index=ids,grid_hash=hsh(b),land_hash=hsh(L),source_core_hash=hsh(core),source_filled_hash=hsh(raw),natural_height_hash=hsh(h),outlet_hash=hsh(outlet),minashiro_major_land_components_cells=minashiro['major_land_components_cells'],minashiro_island_target_3_to_4_confirmed=False,earlier_exchange_sample_groups=gg,calendar_global_ratification_verified=False,political_layer_does_not_determine_language=True)
(P/'atlas-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
np.savez_compressed(P/'atlas-candidate.npz',territorial_index=b)
print('areas',len(active), 'named',30,'anonymous',len(active)-30,'reserved',int(polar.sum()),'unresolved micro',int((a==-2).sum()),'changes',change)
print('Minashiro',minashiro,'land adjacency',len(pairs),'history groups',[len(x) for x in gg])
