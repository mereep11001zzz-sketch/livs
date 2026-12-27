from common import *
import numpy as np,math,subprocess,shutil
r=[];d=ROOT/'w142-engine';q=P/'engine-sweep-runs';q.mkdir(exist_ok=True)
# Independent high-resolution trajectory oracle. Only include wide-margin samples; no claim of interval proof.
def dist(angles,n,xyz):
 t=np.radians(angles);x,y,z=xyz;x-=3000*n;u=np.cos(t)*x-np.sin(t)*z;v=np.sin(t)*x+np.cos(t)*z
 return np.sqrt(np.maximum.reduce([np.zeros_like(u),-u,u-950])**2+max(0,-y,y-2050)**2+np.maximum(0,abs(v)-20)**2)
def world(angle,x,y,z):
 t=math.radians(angle);return [round(x*math.cos(t)+z*math.sin(t)),y,round(-x*math.sin(t)+z*math.cos(t))]
lines=['door A 37 sweep-init aya 0'];expect=[];rng=np.random.default_rng(142)
cases=[(90,world(63,475,1000,0),7),(90,world(10,475,1000,0),7),(0,world(20,475,1000,0),7),(90,world(61,475,2060,0),5)]
for _ in range(36):
 target=int(rng.integers(0,91));p=world(int(rng.integers(-20,111)),int(rng.integers(100,1200)),int(rng.integers(500,2300)),int(rng.integers(-80,81)));rr=int(rng.integers(1,31));cases.append((target,p,rr))
for a,p,rr in cases:
 angles=np.linspace(min(37,a),max(37,a),18001);v=dist(angles,0,p);mins=float(v.min())
 if abs(mins-rr)<.5:continue
 line=f'sweep A {a} {p[0]} {p[1]} {p[2]} {rr}';lines.append(line);expect.append({'line':line,'want':'contact' if mins<rr else 'clear','min_mm':mins,'radius_mm':rr,'both_endpoints_clear':float(v[0])>rr and float(v[-1])>rr})
f=q/'commands.txt';f.write_text('\n'.join(lines)+'\n');o=q/'actual';shutil.rmtree(o,ignore_errors=True)
cp=subprocess.run([str(d/'build/livs_block'),str(d/'FX01-original.glb'),'--run',str(f),'-',str(o),'0','0'],capture_output=True,text=True,timeout=90);(q/'run.log').write_text(cp.stdout+'\n'+cp.stderr)
ck(r,'independent 3D swept sphere actual CLI',cp.returncode==0,cp.stderr)
if cp.returncode==0:
 rows=[json.loads(x) for x in (o/'trace.jsonl').read_text().splitlines() if 'sweep_A' in x]
 for row,x in zip(rows,expect):ck(r,x['line'],row['result']==x['want'],dict(x,actual=row['result']))
 ck(r,'sweep challenge genuinely both clear endpoints + middle hit',any(x['want']=='contact' and x['both_endpoints_clear'] for x in expect))
 (q/'oracle.json').write_text(json.dumps(expect,indent=2)+'\n')
write('engine-sweep',r)
