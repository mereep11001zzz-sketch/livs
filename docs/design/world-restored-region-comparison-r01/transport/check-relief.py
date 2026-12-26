"""Evaluate already-generated W107 topology paths against two provisional terrain candidates."""
import pathlib,sys,json,numpy as np,hashlib
routes=pathlib.Path(sys.argv[1]);src=pathlib.Path(sys.argv[2]);terr=pathlib.Path(sys.argv[3]);out=pathlib.Path(sys.argv[4])
j=json.load(open(routes));w=np.load(src/'elevation-candidate.npz');z=w['height_m'].copy();p=np.load(src/'island-patch.npz');r0,r1,c0,c1=p['crop'];z[r0:r1,c0:c1]=p['height_m']
def edge_km(c):
 r,col=np.divmod(np.array(c),3000);la=np.arcsin(1-2*(r+.5)/1500);lo=np.deg2rad((col+.5)*.12-180)
 return 2500*np.arcsin(np.sqrt(np.sin(np.diff(la)/2)**2+np.cos(la[:-1])*np.cos(la[1:])*np.sin(np.diff(lo)/2)**2))
result={}
for typ in 'ABC':
 p=np.load(terr/f'terrain-{typ}-patch.npz');a=z.copy();a[p['rows'],p['cols']]=p['height_m']
 def land(path):
    v=a.ravel()[path['cells']].astype(float);assert (v>0).all()
    grad=np.abs(np.diff(v))/(10*edge_km(path['cells']))
    return {'height_range_m':[int(v.min()),int(v.max())],'max_cell_edge_grade_pct':round(float(grad.max()),3) if len(grad) else None,'edges_gt6pct':int((grad>6).sum())}
 result[typ]={}
 for r in j['candidate_routes']:
    rec={k:land(v) if v else None for k,v in r['land_candidates'].items()}
    s=r['sea_feeder']
    if s:
       depth=-a.ravel()[s['sea']['cells']].astype(float);assert (depth>0).all()
       rec['sea_feeder']={'depth_candidate_minmax_m':[int(depth.min()),int(depth.max())],'source_land':land(s['source_land']),'target_land':land(s['target_land'])}
    result[typ][r['hub_id']]=rec
json.dump({'terrain_A_B_C':result,'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [src/'elevation-candidate.npz',src/'island-patch.npz',terr/'terrain-A-patch.npz',terr/'terrain-B-patch.npz',terr/'terrain-C-patch.npz']},'scope':'Cell-center grade and candidate depth only; no real road grade, shoreline dock or navigation proof; 6% reference threshold only.'},open(out,'w'),indent=2)
