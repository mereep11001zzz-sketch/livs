from pathlib import Path
import csv,json,math,subprocess,os
import numpy as np
D=Path(__file__).resolve().parent
if os.environ.get('R11_OUTPUT'):D=Path(os.environ['R11_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
edges=T(D/'wet-grid-edges.tsv');audit=json.loads((D/'NETWORK-AUDIT.json').read_text());rows=T(D/'route-monthly.tsv');record=[]
# Geometrical whole shared side as extreme sensitivity (not actual wetted channel width).
# Explicit same boundary width10m as primary to isolate interior transfer.
build=D/'wet-face-native';subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'wet_route.cpp'),'-o',str(build)],check=True)
def lat(y):return math.asin(1-2*y/1500)
for name in [x['group'] for x in audit]:
 e=[q for q in edges if q['group']==name and q['diagonal']=='0']
 raw=(D/f'{name}-D4-w10.tsv').read_text().splitlines();n,m,w=raw[0].split();n=int(n);assert len(e)==int(m)
 ip=D/f'{name}-D4-fullface.tsv'
 with ip.open('w') as f:
  f.write(f'{n} {m} 10\n')
  for line in raw[1:n+1]:f.write(line+'\n')
  for x in e:
   a,b=int(x['cell_a']),int(x['cell_b']);ra,ca=divmod(a,3000);rb,cb=divmod(b,3000)
   if ra==rb:width=1250000*abs(lat(ra)-lat(ra+1))
   else:width=1250000*math.cos(lat(max(ra,rb)))*2*math.pi/3000
   assert width>0 and math.isfinite(width)
   record.append(dict(group=name,cell_a=a,cell_b=b,full_shared_face_m=width,actual_hydraulic_width_qualified=False))
   f.write(' '.join(str(v) for v in [x['a'],x['b'],x['candidate_crest_m'],width,x['diagonal'],x['prior_block_direction']])+'\n')
 op=D/f'{name}-D4-fullface-monthly.tsv'
 subprocess.run([str(build),str(ip),str(op),'-','8','0','2'],check=True)
 for x in T(op):rows.append(dict(group=name,connectivity='D4',width_m='fullface',initial='empty',dt_h=3,**x,actual_eligible_m3=0))
 print(name,flush=True)
write('fullface-widths.tsv',record);write('route-monthly.tsv',rows)
build.unlink()
