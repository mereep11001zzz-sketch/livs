"""Independent invariants + full sample/replay comparisons; finite-force benign obstacle proxy."""
import csv, json, math, pathlib, hashlib, sys
from collections import defaultdict
root=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(__file__).parent/'results'
rows={}
replay=0;rest=0;fail=[];checks=[]
def check(name,b,detail=None):
 checks.append({'test':name,'pass':bool(b),'detail':detail})
f=root/'pose.csv'
with f.open() as z:
 for r in csv.DictReader(z):
  m,c=int(r['mode']),int(r['case']);t=int(r['tick']);b=int(r['body']);key=(m,c,t,b)
  d=tuple(r[k] for k in r if k!='phase')
  if r['phase']=='continuous':
   if key in rows:fail.append(('duplicate',key))
   rows[key]=d
  else:
   if rows.get(key)!=d:fail.append(('mismatch',key,r['phase']))
   if r['phase']=='replay':replay+=1
   else:rest+=1
fields=list(next(iter(csv.DictReader(f.open()))).keys())
fields.remove('phase');ix={k:i for i,k in enumerate(fields)}
def val(m,c,t,b,k):return float(rows[m,c,t,b][ix[k]])
def pos(m,c,t,b):return tuple(val(m,c,t,b,k) for k in ['x_mm','y_mm','z_mm'])
def dist(a,b):return math.dist(a,b)
check('全連続サンプル数',len(rows)==21*361*2,len(rows))
check('再実行全値一致',replay==len(rows) and not fail,replay)
cuts=[1,10,60,119,120,151,210,260]
check('168復元区間の全値一致',rest==21*2*sum(360-c for c in cuts) and not fail,rest)
check('入力/状態の有限性',all(math.isfinite(float(x)) for d in rows.values() for x in d))
check('姿勢四元数ノルム',max(abs(sum(val(m,c,t,b,k)**2 for k in ['qx','qy','qz','qw'])-1) for m,c,t,b in rows)<2e-5)
check('床高さ保持',max(abs(val(m,c,t,b,'y_mm')-(700 if b==0 else 400)) for m,c,t,b in rows)<0.1)
metrics=[]
for m in range(3):
 for c in range(7):
  first=next((t for t in range(361) if val(m,c,t,0,'added')+val(m,c,t,0,'persisted')>0),None)
  bdist=dist(pos(m,c,360,1),pos(m,c,0,1));pdist=dist(pos(m,c,360,0),pos(m,c,0,0))
  mf={'mode':m,'case':c,'first_contact':first,'box_final_displacement_mm':bdist,'proxy_final_displacement_mm':pdist,
      'box_z_120':val(m,c,120,1,'z_mm'),'box_z_260':val(m,c,260,1,'z_mm'),'box_z_360':val(m,c,360,1,'z_mm'),
      'proxy_z_360':val(m,c,360,0,'z_mm')}
  metrics.append(mf)
  check(f'静的箱位置保持 {m}/{c}',m!=1 or bdist<1e-6,bdist)
  if c in (0,1,5,6):check(f'接触発生 {m}/{c}',first is not None,first)
  if c in (2,3,4):check(f'非接触対照 {m}/{c}',first is None,first);check(f'非接触箱不移動 {m}/{c}',bdist<.02,bdist)
  if c==3:check(f'無入力拘束 {m}/{c}',pdist<.02,pdist)
  if c in (0,1,5,6) and m!=1:
   check(f'家具を有限力で変位 {m}/{c}',bdist>100,bdist)
  # Proxy force cap and friction create a bounded velocity, not a direct pose set.
  check(f'全速度上限 {m}/{c}',max(math.hypot(val(m,c,t,0,'vx_mm_s'),val(m,c,t,0,'vz_mm_s')) for t in range(361))<=1200)
# In native-compatible case goal center clearance: radius sum and conservative box occupancy.
goalz=1400.
for c in (5,6):
 z=val(0,c,360,1,'z_mm');p=val(0,c,360,0,'z_mm')
 check(f'目標点の移動家具対照 {c}',(abs(z-goalz)>400 and abs(p-goalz)>300) if c==5 else abs(z-goalz)<=400,{'box_z':z,'proxy_z':p,'goal_z':goalz})
# Before divergence, both identical trajectories. After stop, physical state differs; never direct pose injection.
check('同じ入力の最初120tickは完全一致',all(all(val(0,5,t,b,k)==val(0,6,t,b,k) for k in fields[5:]) for t in range(121) for b in (0,1)))
check('再観測時の箱移動量に差',val(0,5,360,1,'z_mm')-val(0,6,360,1,'z_mm')>600)
# Strict no claim: event authority, actual route and human dynamics outside E3.
out={'scope':'CONTROLLED_BENIGN_PROXY_ONLY','pass':sum(c['pass'] for c in checks),'fail':sum(not c['pass'] for c in checks),'continuous_rows':len(rows),'replay_rows':replay,'restore_rows':rest,'checks':checks,'metrics':metrics,'formal_authority':False,'body_qualification':False,'row_mismatch':fail[:10],'pose_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
(root/'RESULT.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(out['pass'],out['fail'],'continuous',len(rows),'replay',replay,'restore',rest)
for q in checks:
 if not q['pass']:print('FAIL',q)
assert not out['fail']
