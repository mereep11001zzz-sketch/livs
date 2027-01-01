from pathlib import Path
import csv,sys,hashlib,json,math
P=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent/'results')
f=P/'native-pose.csv'
rows={};rest=0;checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d});assert x,n
for r in csv.DictReader(f.open()):
 key=tuple(int(r[i]) for i in ('duration','tick','body'));val={k:v for k,v in r.items() if k!='phase'}
 if r['phase']=='continuous':
  assert key not in rows;rows[key]=val
 else:assert rows[key]==val;rest+=1
ck('all 4808 continuous rows',len(rows)==4*601*2)
ck('24 restored trajectories exact',rest==4*2*sum(600-c for c in (10,120,260,270,360,514)),rest)
p={};strict_rest=[]
for dur in (0,120,260,270):
 q=rows[dur,600,0];b=rows[dur,600,1]
 p[dur]={'proxy_z':float(q['z_mm']),'box_z':float(b['z_mm']),'center_proxy_clearance':abs(float(q['z_mm'])-1400.),'center_box_clearance':abs(float(b['z_mm'])-1400.)}
 residual=max(abs(float(r[k])) for r in (q,b) for k in ('vx_mm_s','vz_mm_s'))
 strict_rest.append({'duration':dur,'criterion_mm_s':1e-6,'maximum_mm_s':residual,'pass':residual<1e-6})
 ck('settled positional identity and submicrometre/s residual '+str(dur),residual<.001 and all(rows[dur,514,bb][k]==rows[dur,600,bb][k] for bb in (0,1) for k in ('x_mm','y_mm','z_mm')),residual)
ck('no input position unchanged',abs(p[0]['proxy_z']-450)<.02 and abs(p[0]['box_z']-900)<.02)
ck('stationary blocked',p[120]['center_box_clearance']<400)
ck('260 physical passable but conservative blocked',300<p[260]['center_proxy_clearance']<325.1)
ck('270 conservative clear',p[270]['center_proxy_clearance']>325.1 and p[270]['center_box_clearance']>425.1)
ck('all three match before different input',all(all(rows[120,t,b][k]==rows[d,t,b][k] for k in rows[120,t,b] if k!='duration') for d in (260,270) for t in range(121) for b in (0,1)))
out=dict(pass_count=len(checks),checks=checks,strict_rest_negative=strict_rest,final=p,rows=len(rows),restored_rows=rest,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),scope='diagnostic proxy physics only',production_authorization=False)
(P/'NATIVE-POSE-RESULT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(out['pass_count'],p)
