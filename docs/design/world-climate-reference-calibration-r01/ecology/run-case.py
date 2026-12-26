#!/usr/bin/env python3
"""Check matched atmospheric columns and corresponding L/D terrain/routing before 22-region comparison."""
import sys,argparse,json,hashlib,pathlib,subprocess,numpy as np
p=argparse.ArgumentParser();p.add_argument('case',choices=['U','X','C']);p.add_argument('climate');p.add_argument('source');p.add_argument('routing');p.add_argument('--review');a=p.parse_args()
D=pathlib.Path(__file__).parent;C=pathlib.Path(a.climate);R=pathlib.Path(a.review) if a.review else C.parent/'review.json';O=D/a.case;T=pathlib.Path(a.routing);v='D'
h=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
checks={}
def ck(n,b):checks[n]=bool(b);assert b,n
j=json.load(open(R));q=np.load(C);L=np.load(pathlib.Path(a.source)/'combined-land-topology.npz')['landmask'];lf=L.reshape(300,5,600,5).mean((1,3))
expected=json.load(open(D/'L-routing-hashes.json')) if v=='L' else json.load(open(D/'D-routing-review.json'))['routing_hashes']
ck('climate_hash',h(C)==j['output_sha256']);ck('climate_native_height_exact',j['native_height_sha256']==expected['z']);ck('land_fraction_exact',np.allclose(q['land_fraction'],lf,rtol=0,atol=1e-10))
for key in ['land_P','land_E','runoff','snowfall','melt']:
 x=q[key];ck(key+'_valid',x.shape==(4,300,600) and np.isfinite(x).all() and x.min()>=-1e-9);ck(key+'_zero_outside_land',np.max(np.abs(x[:,lf==0]),initial=0)<1e-8)
for k in ['maximum_atmosphere_residual_mm_cell','maximum_land_residual_mm_cell','maximum_precip_partition_residual_mm_cell']:ck(k,j[k]<1e-6)
ck('exactly_12_mass_checks',len(j['mass_checks'])==12)
for k in ['low_layer_residual_mm_cell','upper_layer_residual_mm_cell','rain_origin_residual_mm_cell']:
 ck('every_season_'+k,max(abs(q[k]) for q in j['mass_checks'])<1e-6)
for k in ['z','land','sea','acc','spill']:ck('routing_exact_'+k,h(T/f'{v}-{k}.bin')==expected[k])
subprocess.run([sys.executable,str(D/'build.py'),a.source,str(O),'--terrain',str(D/f'{v}-from-C-height-patch.npz'),'--accum',str(T/f'{v}-acc.bin'),'--spill',str(T/f'{v}-spill.bin'),'--climate',str(C),'--water',str(C),'--sample-only'],check=True,stdout=subprocess.DEVNULL)
j2=json.load(open(O/'review.json'))
for k,jk in [('z','height_SHA256'),('land','land_SHA256'),('acc','accum_sha256'),('spill','spill_sha256')]:ck('ecology_exact_'+k,j2[jk]==expected[k])
ck('root_bucket_conservation',j2['dynamic']['root_bucket_residual_mm']<.001)
j2.update(W113_case=a.case,W113_terrain=v,W113_matched_checks=checks,atmosphere_review_sha256=h(R))
(O/'review.json').write_text(json.dumps(j2,ensure_ascii=False,indent=2)+'\n');print(a.case,len(checks),'passed')
