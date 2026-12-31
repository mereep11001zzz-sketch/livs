import numpy as np, csv,json,struct,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent
z=np.load(b/'livs-history-society-r05/geo-source/territory.npz');a=z['territorial_index_candidate'];land=z['physical_land_candidate'];H,W=a.shape
# P011/P012 present pair occupies entire shared component; validate through physical flood-fill including longitude wrap.
from collections import deque,Counter
xy=np.flatnonzero((a.ravel()==41)|(a.ravel()==42));target=set(map(int,xy));assert len(target)==836
q=deque([int(xy[0])]);seen={q[0]}
while q:
 u=q.popleft();r,c=divmod(u,W)
 for v in [r*W+(c+1)%W,r*W+(c-1)%W]+([u+W] if r<H-1 else [])+([u-W] if r>0 else []):
  if v not in seen and land.ravel()[v]:seen.add(v);q.append(v)
assert seen==target
reach={}
with (p/'reachable.bin').open('rb') as f:
 while data:=f.read(8):
  k,n=struct.unpack('<II',data);rec=np.frombuffer(f.read(n*8),dtype=[('i','<u4'),('d','<f4')])
  if k in (41,42):reach[k]={int(x['i']):float(x['d']) for x in rec}
r1=np.array([reach[41].get(int(u),np.inf) for u in xy]);r2=np.array([reach[42].get(int(u),np.inf) for u in xy]);assert max(r1.max(),r2.max())<100
current=a.ravel()[xy]
cases=[];cells=[]
for margin in [0,5,15]:
 v=np.where(r1+margin<r2,41,np.where(r2+margin<r1,42,0)).astype(np.uint16)
 ct=Counter(zip(v.tolist(),current.tolist()))
 for (old,new),n in sorted(ct.items()):cells.append(dict(variant=f'M{margin}',old_candidate_label='unresolved' if old==0 else old,current_candidate_grid=new,cells=n,proposed_change_only=old!=new,actual_territorial_transfer=False))
 cases.append(dict(variant=f'M{margin}',margin_km=margin,old_A=int(np.sum(v==41)),old_B=int(np.sum(v==42)),old_unresolved=int(np.sum(v==0)),same=int(np.sum(v==current)),A_to_B=int(np.sum((v==41)&(current==42))),B_to_A=int(np.sum((v==42)&(current==41))),uncertain_to_A=int(np.sum((v==0)&(current==41))),uncertain_to_B=int(np.sum((v==0)&(current==42))),formal=False))
 assert sum(ct.values())==836
 if margin==5: main=v.copy()
# 1950: precursors only; 2200 illustrative older boundary scenario after both states are founded.
# Candidate 2290 joint boundary review proposed, separate from BIL-DRAFT-05 of 2289.
# No actual geometry is applied to the canonical grid.
np.savez_compressed(p/'P011-P012-geometry-variants.npz',cell_ids=xy,reach_a_km=r1,reach_b_km=r2,candidate_M5=main,current_W108=current)
def save(f,rs):
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  w=csv.DictWriter(z,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
save('island-alternative-geometry.tsv',cases);save('island-alternative-transition-cells.tsv',cells)
primary=next(x for x in cases if x['variant']=='M5')
# Actual boundary candidate transitions need independently ratified legal effect and precise effective time.
# Synthetic tick fixture uses unrelated T, does not supply a date for world year 2290.
def execute(agreed_a,agreed_b,effective,t):
 return current.copy() if agreed_a and agreed_b and effective<=t else main.copy()
tests=[]
for label,aa,bb,t,expect in [('no signatures',False,False,1000,main),('one country',True,False,1000,main),('both before effective',True,True,999,main),('both at T',True,True,1000,current),('both after T',True,True,1001,current)]:
 result=execute(aa,bb,1000,t);tests.append(dict(case=label,cells_total=len(result),exact_match=bool(np.array_equal(result,expect)),scope='synthetic geometry authorization; no actual treaty'))
assert all(x['exact_match'] for x in tests)
save('island-transition-matched-tests.tsv',tests)
candidate={'id':'BORDER-DRAFT-P011-P012-2290','parties':['P011','P012'],'year_candidate':2290,'month':None,'day':None,'effective_tick':None,'purpose':'共同境界照会・資料比較案。前身/現国家の実際の領域版と地権資料を個別照合する。2289交流会とは別。','source_map':'M5 geometric alternative only','target_map':'W108 current candidate, unchanged','candidate_delta':primary,'actual_ratification':False,'actual_transfer':False,'historical_geometry_verified':False}
(p/'island-boundary-review-candidate.json').write_text(json.dumps(candidate,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'variants':cases,'synthetic_checks':len(tests),'passed':sum(x['exact_match'] for x in tests)},ensure_ascii=False,indent=2))
