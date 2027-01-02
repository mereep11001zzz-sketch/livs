import csv,json,math,struct,os
from explore import *
from pathlib import Path
out=Path(os.environ.get('R26_RECONTACT_OUTPUT',p/'recontact-results'));out.mkdir(exist_ok=True,parents=True)
N=2400
def command(t,a,variant):
 if t<1120:return cmd(t,a)
 if t<1250:return protective(t,a,mode=2)
 if t<1600:return protective(t,a,mode=3)
 c=protective(t,a,mode=0)
 if t<1680:
  for i in range(2):
   c[3+6*i]=.67;c[4+6*i]=-.08;c[5+6*i]=0
 elif t<1760:
  for i in range(2):
   c[3+6*i]=.707;c[4+6*i]=a[65];c[5+6*i]=0
 elif t<1820:
  for i in range(2):
   c[3+6*i]=.80 if variant=='rapid' else .729
   c[4+6*i]=a[65];c[5+6*i]=0 if variant=='no-cap' else ((60,100)[i] if variant!='one-hand' or i==1 else 0)
 elif t<1940:
  for i in range(2):
   c[3+6*i]=.95;c[4+6*i]=a[65];c[5+6*i]=0 if variant=='no-cap' else ((60,100)[i] if variant!='one-hand' or i==1 else 0)
 else:
  c=cmd(t,a)
  if variant=='no-cap': c[5]=c[11]=0
  if variant=='one-hand':c[5]=0
 return c
checks=[];results={}
def ck(name,ok,detail=None):checks.append({'name':name,'pass':bool(ok),'detail':detail})
def run(name,n,cmds):
 h=create();assert h;rows=[st(h)];cuts={}
 for t,c in enumerate(cmds):
  a=adv(h,c,n);rows.append(a)
  if n==32 and t+1 in (1600,1680,1760,1820,1940,2300):cuts[t+1]=save(h)
 for k,b in cuts.items():
  q=ld(b);assert q;ck(f'{name}/restore/{k}',save(q)==b and all(struct.pack('136d',*adv(q,c,n))==struct.pack('136d',*a) for c,a in zip(cmds[k:],rows[k+1:])),k);l.livs_r26_destroy(q);(out/f'{name}-cut{k}.bin').write_bytes(b)
 l.livs_r26_destroy(h)
 if n==32:
  with (out/f'{name}.csv').open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow([f'cmd{i}' for i in range(17)]+[f'a{i}' for i in range(136)]);w.writerow([*cmds[0],*rows[0]]);w.writerows([*c,*a]for c,a in zip(cmds,rows[1:]))
 maxerr=0;bad=0;mass=140/9.81
 for c,prev,a in zip(cmds,rows,rows[1:]):
  e=max(abs(a[112]-a[5]/60),abs(a[113]-a[6]/60),abs(a[122]-a[7]/60),abs(a[123]-a[8]/60),abs(mass*(a[3]-prev[3])-sum(a[j]for j in (112,113,122,123))+140/60))
  maxerr=max(e,maxerr)
  for i in range(2):
   bad+=not (0<=a[108+i]<=2.5 and a[110+i]>=0 and a[110+i]==int(a[110+i]) and (a[110+i]>0 or a[108+i]==0) and 0<=a[112+i]<=c[5+6*i]/60+1e-9 and a[116+i]>=0 and a[118+i]>=0 and a[120+i]>=a[5+i]-1e-9 and a[120+i]<=c[5+6*i]+1e-9 and a[124+i]in (0,1) and (a[124+i]<=prev[124+i]or a[110+i]>=1))
   bad+=not(a[129+i]>=0 and a[131+i]==int(a[131+i]) and (a[131+i]>0 or a[129+i]==0) and a[133+i]in (0,1) and (a[133+i]<=prev[133+i]or a[131+i]>=1))
  bad+=a[128]+1e-9<a[7]+a[8] or a[135]!=a[11]+a[12]
 ck(f'{name}/{n}/impulse independent momentum',maxerr<1e-8,maxerr)
 ck(f'{name}/{n}/onset and bounds',bad==0,bad)
 a=rows[1680:1761];release=all(x[112]==0 and x[113]==0 for x in a);settled=all(x[101] for x in a[10:])
 a=rows[1761:1941];onset=[sum(x[110+i]for x in a)for i in range(2)];closure=[max(x[108+i]for x in a) for i in range(2)];peak=[max(x[120+i]for x in a) for i in range(2)]
 r=dict(release=release,released_settled=settled,onsets=onset,max_onset_closure_m_s=closure,peak_hand_N=peak,peak_bench_N=max(x[128]for x in rows[1121:1601]),work_J=[sum(x[114+i]for x in a)for i in range(2)],dissipation_J=[sum(x[116+i]for x in a)for i in range(2)],end_load_N=rows[1940][5:9],final=rows[-1][64:68],max_momentum_err=maxerr,load_transfer_ticks=[next((k for k,x in enumerate(rows[1761:1941],1761)if x[112+i]>0),None) for i in range(2)])
 ck(f'{name}/{n}/release',release and settled,[release,settled])
 if name in ('slow','rapid'):
  ck(f'{name}/{n}/new physical support',min(onset)>0 and min(peak)>0 and sum(r['end_load_N'][2:])<.1 and math.hypot(rows[-1][64]-.4,rows[-1][65])<.005,r)
 elif name=='no-cap': ck(f'{name}/{n}/deny absent capability',onset==[0,0] and peak==[0,0] and sum(x[93]for x in rows[1601:])==0,r)
 else:ck(f'{name}/{n}/deny one-hand transport',onset[0]==0 and onset[1]>0 and sum(x[93]for x in rows[1601:])==0,r)
 return r
for name in ('slow','rapid','no-cap','one-hand'):
 h=create();cmds=[]
 for t in range(N):
  c=command(t,st(h),name);cmds.append(c);adv(h,c)
 l.livs_r26_destroy(h)
 results[name]={str(n):run(name,n,cmds) for n in (16,32,64,128)}
 print(name,results[name]['32'],flush=True)
for name in results:
 a,b=results[name]['32'],results[name]['128']
 # explicit numerical comparison; onset speed tolerances derive from 0.1m/s command bound, 5% of bound
 ck(f'{name}/32vs128 onset',max(abs(x-y)for x,y in zip(a['max_onset_closure_m_s'],b['max_onset_closure_m_s']))<=.005,[a['max_onset_closure_m_s'],b['max_onset_closure_m_s']])
 ck(f'{name}/32vs128 peak',max(abs(x-y)for x,y in zip(a['peak_hand_N'],b['peak_hand_N']))<=5,[a['peak_hand_N'],b['peak_hand_N']])
r=dict(scope='reduced beam, kinematic hands: finite actual release, new compliant contact and load transfer; no rigid impact or human safety certification',results=results,checks=checks,passed=sum(c['pass']for c in checks),failed=sum(not c['pass']for c in checks),ticks=4*4*N)
(out/'RECONTACT-RESULT.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');print(r['passed'],r['failed']);print([x for x in checks if not x['pass']])
