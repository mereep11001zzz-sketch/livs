from pathlib import Path
import json,hashlib,numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent
r=np.load(D/'world-resources-r01/resources-candidate.npz');w=np.load(D/'world-water-terrain-r01/routed/watershed-candidate.npz')
a=json.load(open(P/'civilization-review.json'));L=r['landmask'];O=r['oceanmask'];H,W=L.shape;F=r['agricultural_settlement_context'].astype(bool);I=r['irrigation_context'].astype(bool);out=w['outlet_id'];A=4*np.pi*1250**2/L.size
for k,v in [('land',L),('outlet',out),('farm_context',F)]:assert hashlib.sha256(v.tobytes()).hexdigest()==a['source_hashes'][k]
nodes={n['id']:n for n in a['nodes']};assert len(nodes)==17 and len({n['basin_id'] for n in nodes.values()})==17
for n in nodes.values():
 y,x=divmod(n['cell_id'],W);assert L[y,x] and F[y,x] and out[y,x]==n['basin_id'] and not n['proven_water_supply'] and not n['settlement_established']
 mask=(out==n['basin_id'])&L
 if n['continent'].startswith('C'):mask&=r['mainland_reporting']==int(n['continent'][1:])
 assert abs(n['rainfed_water_context_km2']-(mask&F).sum()*A)<.0051
 assert abs(n['water_limited_near_water_km2']-(mask&I).sum()*A)<.0051
S=5;HH,WW=H//S,W//S;sy=np.arange(HH)*S+S//2;sx=np.arange(WW)*S+S//2;lc=L[np.ix_(sy,sx)];oc=O[np.ix_(sy,sx)];sea=oc&ndi.maximum_filter(lc.astype(np.uint8),17,mode=('nearest','wrap')).astype(bool)
passed=0
for q in a['routes']:
 if q['status']!='geometric candidate':continue
 p=np.asarray(q['points']);y=((1-np.sin(np.radians(p[:,1])))*HH/2).astype(int);x=((p[:,0]+180)*WW/360).astype(int)
 assert y[0]*WW+x[0]==nodes[q['a']]['coarse_cell'] and y[-1]*WW+x[-1]==nodes[q['b']]['coarse_cell']
 assert (lc[y,x]|(sea[y,x] if q['mode']=='coastal' else False)).all()
 assert q['sea_cells']==(~lc[y,x]).sum()
 assert ((abs(np.diff(y))+np.minimum(abs(np.diff(x)),WW-abs(np.diff(x))))==1).all()
 passed+=1
assert passed==14
result={'status':'design input geometry checks only','distinct_basin_sites':17,'routes_checked':passed,'land_only_routes':sum(q['sea_cells']==0 for q in a['routes']),'coastal_mixed_routes':sum(q['sea_cells']>0 for q in a['routes']),'source_hashes_match':True,'actual_historic_route_verified':False,'actual_water_supply_verified':False,'image_sha256':hashlib.sha256((P/'LIVS-WORLD-CIVILIZATION-01.png').read_bytes()).hexdigest()}
(P/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
