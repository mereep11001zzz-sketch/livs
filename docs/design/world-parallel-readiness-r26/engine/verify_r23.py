import math,json,csv,hashlib,subprocess
from fractions import Fraction
from pathlib import Path
E=Path('evidence');checks=[]
def ck(n,v):checks.append({'name':n,'pass_':bool(v)})
def rows(n):return [json.loads(x) for x in (E/n/'trace.jsonl').read_text().splitlines()]
def st(n):return json.loads((E/n/'task-stats.json').read_text())
def ts(r):return [x for x in r if x['advanced']]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def plan(n,id=23001):return json.loads((E/n/f'plan-{id}.json').read_text())
def sess(x,i=-1):return x['sessions'][i]
def group(x,i=-1):return sess(x,i)['group']
def prog(x,i=-1):return sess(x,i)['progress']
def member(x,i=-1):return sess(x,i)['members']
def fixture(n):
 lines=(E/n/'fixture.txt').read_text().splitlines();f=[int(x) for x in lines[0].split()[1:]];pts=[int(x.split()[1]) for x in lines if x.startswith('P ')];rect=[[int(a)/1000 for a in x.split()[1:]] for x in lines if x.startswith('R ')];return f,pts,rect
def ray(a,b,r,pad=0):
 l,u=0.,1.
 for k in range(2):
  lo,hi=r[k]-pad,r[k+2]+pad;x,y=a[k],b[k];d=y-x
  if abs(d)<1e-15:
   if not lo<=x<=hi:return False
  else:
   aa,bb=sorted(((lo-x)/d,(hi-x)/d));l=max(l,aa);u=min(u,bb)
   if l>u:return False
 return True
def exact(v):
 # independent rational clipping with Python Fraction, inclusive closed endpoints
 a,b=v[:2],v[2:4];lo,hi=v[4:6],v[6:];t0,t1=Fraction(0),Fraction(1)
 for k in range(2):
  d=b[k]-a[k]
  if d==0:
   if not lo[k]<=a[k]<=hi[k]:return False
  else:
   x,y=sorted((Fraction(lo[k]-a[k],d),Fraction(hi[k]-a[k],d)));t0=max(t0,x);t1=min(t1,y)
   if t0>t1:return False
 return True
los=[json.loads(x) for x in (E/'closed-los.jsonl').read_text().splitlines()]
inp=[list(map(int,x.split())) for x in Path('input/closed-los-r23.txt').read_text().splitlines()]
ck('exact LOS all176 input rows',len(los)==len(inp)==176 and all(a['input']==v for a,v in zip(los,inp)))
ck('exact LOS all176 independent Fraction oracle',all(x['hit']==exact(x['input']) for x in los))
lookup={tuple(x['input']):x['hit'] for x in los}
ck('grazing closed corner and ±1mm correct',[lookup[(-500,-800,550,z,-300,-650,-50,-550)] for z in (-451,-450,-449)]==[False,True,True])
# all old literal grazing/axis/mirror controls must match independent exact result; old R22 source unchanged
names=['calibration23','general-open23','general-blocked23','grazing-hidden23','weak-body23','wide-reach23','insufficient-cap23','no-consent23','withdraw23','new-session23','wrong-authority23']
for n in names:
 p=E/n;r=rows(n);t=ts(r);f,pts,rect=fixture(n)
 ck(n+' contiguous actual tick',[x['tick'] for x in t]==list(range(1,len(t)+1)))
 ck(n+' shared physical authority clock',all(x['clock'][1]==x['tick'] and x['clock'][2]==5832819600+24*x['tick'] and x['actual_state'][0]==x['tick'] for x in r))
 ck(n+' finite physical state64',all(len(x['actual_state'])==64 and all(math.isfinite(v) for v in x['actual_state']) for x in r))
 ck(n+' same object geometry/load constant',all(x['actual_state'][34]==f[2]/1000 and x['actual_state'][40]==f[0]/1000 and x['actual_state'][41]==f[1]/1000 and x['actual_state'][42]==f[3]/1000 for x in r))
 ck(n+' fresh actual contact and own authority before support',all((not x['cmd'][5] or x['pre_contact'][0] and x['grasp_rc'][0]==0 and x['sync_rc'][0]==0 and x['contact_receipt'][0]) and (not x['cmd'][11] or x['pre_contact'][1] and x['grasp_rc'][1]==0 and x['sync_rc'][1]==0 and x['contact_receipt'][1]) for x in t))
 ck(n+' force-cap physical bound',all(0<=x['actual_state'][5]<=x['cmd'][5]+1e-8 and 0<=x['actual_state'][6]<=x['cmd'][11]+1e-8 for x in t))
 ck(n+' ledger length',len(list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t')))==len(t)+1)
 ck(n+' state digest',digest(p/'state.txt')==(p/'state.txt.sha256').read_text().strip())
 z=json.loads((p/'render-stats.json').read_text());ck(n+' exact diagnostic',z['comparisons']>0 and z['rgb_id_graphic_depth_mismatch']==0)
 prev=r[0]['actual_state'];feet_ok=hand_ok=geom_ok=stable_ok=receipt_ok=rect_ok=ready_ok=trans_ok=cfg_ok=True;seen=set();maxbody=maxpitch=maxbeam=0.
 for x in t:
  a=x['actual_state'];c=x['cmd'];tick=x['tick'];ready=True;expected_ground=[];expected_transfer=[]
  W=f[3]/1000
  for i,(j,k) in enumerate([(16,43),(25,53)]):
   fd=[a[j]-prev[j],a[j+1]-prev[j+1]];feet_ok &= math.hypot(*fd)<=1/60+1e-8
   # Hand relative to continuously moving shoulder: actual vertical body offset and pitch shift accounted.
   if prev[0]>0:
    hd=[a[j+2]-prev[j+2]-fd[0],a[j+3]-prev[j+3]-(a[k]-prev[k]),a[j+4]-prev[j+4]-(a[k+9]-prev[k+9])]
    hand_ok &= math.sqrt(sum(v*v for v in hd))<=.45/60+1e-8
   rect_ok &= all(not ray([prev[j],prev[j+1]],[a[j],a[j+1]],rr,.15) for rr in rect)
   if c[5+6*i]:
    m=c[2+6*i];bx=prev[34]+(m-prev[34])*math.cos(prev[2]);by=prev[1]+(m-prev[34])*math.sin(prev[2]);valid=prev[38+i]==1 and abs(prev[36+i]-m)<1e-12 and math.hypot(prev[j+2]-bx,prev[j+4])<=.0200000001 and by-.015<=prev[j+3]<=by+.025 and prev[j+8]<=.600000001
    geom_ok &= valid
   rid=x['contact_receipt'][i]
   if rid:
    expected=100000000+sess(x)['session']*100000+(tick-1)*2+i+1;receipt_ok &= rid==expected and rid not in seen;seen.add(rid)
   M=f[4+i]/1000;mg=M*9.81
   maxbody=max(maxbody,abs(M*(a[k+1]-prev[k+1])*60-(a[k+2]+a[k+3]-mg-a[k+4])))
   maxpitch=max(maxpitch,abs(M*.2*(a[k+6]-prev[k+6])*60-(a[k+7]+a[k+8])))
   ready &= a[k]>-.06 and abs(a[k+1])<.001 and a[k+2]>0 and a[k+3]<.01 and abs(a[k+2]-mg-a[k+4])<.1 and abs(a[k+5])<.12 and abs(a[k+6])<.005 and abs(a[k+7]+a[k+8])<.1
   expected_ground.append(int(a[63]==1 and a[k+2]>0 and a[k+3]==0 and abs(a[k+2]-mg-a[k+4])<.1));expected_transfer.append(int(a[5+i]>0 and abs(a[k+4]-a[5+i])<1e-8))
   trans_ok &= abs(a[k+4]-a[5+i])<1e-8
  maxbeam=max(maxbeam,abs(W/9.81*(a[3]-prev[3])*60-(sum(a[5:9])-W)))
  ready_ok &= ready==bool(a[63])
  g=a[38]==a[39]==a[13]==a[14]==1 and a[5]>0 and a[6]>0 and a[7]==a[8]==a[11]==a[12]==0 and abs(a[5]+a[6]-W)<.1 and abs(math.cos(a[2])*((a[36]-a[34])*a[5]+(a[37]-a[34])*a[6]))<.1
  stable=(.90<a[1]<1.05 and abs(a[2])<.02 and abs(a[3])<.001 and abs(a[4])<.005 and abs(a[44])<.001 and abs(a[54])<.001 and abs(a[49])<.005 and abs(a[59])<.005)
  stable_ok &= g==x['geometry_ok'] and stable==x['stable']
  if x['action']=='F' and sess(x)['plan_rc']==0:stable_ok &= x['grounded']==expected_ground and x['transfer']==expected_transfer
  if sess(x)['planned']:cfg_ok &= sess(x)['config']==[1,f[3],100,30]
  prev=a
 ck(n+' feet bounded actual swept motion no teleport',feet_ok)
 ck(n+' hand relative actual shoulder speed no teleport',hand_ok)
 ck(n+' feet swept rectangle clearance',rect_ok)
 ck(n+' actual precontact point/reach oracle',geom_ok)
 ck(n+' per tick receipt uniqueness',receipt_ok)
 ck(n+' independent force moment body ready and qualification',stable_ok and ready_ok)
 ck(n+' exact downforce equal-opposite transfer',trans_ok)
 ck(n+' actual body vertical momentum residual below 1e-7N',maxbody<1e-7)
 ck(n+' actual body pitch momentum residual below 1e-7Nm',maxpitch<1e-7)
 ck(n+' actual beam vertical momentum residual below 1e-7N',maxbeam<1e-7)
 ck(n+' immutable actual load/tolerance/required config',cfg_ok)
 if (p/'plan-23001.json').exists():
  d=plan(n);ck(n+' exact observed grid dimensions',all(len(g)==91*37 for g in d['observed']))
  ok=True
  for i,path in enumerate(d['paths']):
   prevxy=f[10+2*i:12+2*i]
   for v in path:
    k=(v[1]+2000)//50*91+(v[0]+1500)//50
    ok &= d['observed'][i][k]==0 and abs(v[0]-prevxy[0])+abs(v[1]-prevxy[1])==50;prevxy=v
  ck(n+' known adjacent actual route',ok)
for n,F in [('calibration23',(45,75)),('general-open23',(49,91)),('general-blocked23',(49,91))]:
 s=st(n);p=s['actual_state'];r=rows(n);fx,pts,rect=fixture(n)
 ck(n+' real feet route and hand phase complete',sess(s)['path_cursor']==sess(s)['path_length'] and sess(s)['hand_phase']==[2,2])
 ck(n+' actual geometry at contact',p[38:40]==[1,1] and abs(p[16]-p[36])<1e-8 and abs(p[25]-p[37])<1e-8)
 ck(n+' actual support forces and ready body',abs(p[5]-F[0])<.1 and abs(p[6]-F[1])<.1 and p[63]==1 and p[1]>.90 and p[7]==p[8]==p[46]==p[56]==0)
 ck(n+' actual grounded load sum body weights',abs(p[45]-(fx[4]/1000*9.81+F[0]))<.1 and abs(p[55]-(fx[5]/1000*9.81+F[1]))<.1)
 ck(n+' finite body shoulder compression actual',p[43]<0 and p[53]<0 and abs(p[43]+F[0]/fx[8])<1e-5 and abs(p[53]+F[1]/fx[9])<1e-5)
 ck(n+' actual shared grounded outcome',group(s)[7]==230050 and prog(s)[1]>=30 and member(s)[0][10]==230041 and member(s)[1][10]==230042)
 ck(n+' duplicate outcome idempotent',sum(x['action']=='C' and x['rc']==0 for x in r)==2)
o=plan('general-open23');b=plan('general-blocked23');h=plan('grazing-hidden23')
fx,pts,rect=fixture('general-blocked23');a=[fx[10]/1000,fx[11]/1000];end=[pts[b['choice'][0]]/1000,-.45]
ck('blocked direct sweep despite clear endpoint',any(ray(a,end,rr,.15) for rr in rect) and all(not ray(end,end,rr,.15) for rr in rect))
ck('same feasible points altered actual observed route',o['choice']==b['choice']==[0,1] and o['paths'][0]!=b['paths'][0])
ck('actual alternate no body blocks',all(x['actual_state'][21]==x['actual_state'][30]==0 for x in ts(rows('general-blocked23'))))
cell=((-450+2000)//50)*91+((550+1500)//50)
ck('old grazing cell now closed unknown',h['observed'][0][cell]==2 and exact([-500,-800,550,-450,-300,-650,-50,-550]))
r=rows('grazing-hidden23');ck('actual hidden route defer/no feet movement',h['rc']==1 and all(x['actual_state'][16:18]==[-.5,-.8] and x['actual_state'][25:27]==[1.5,-.8] and x['cmd'][5]==x['cmd'][11]==0 for x in ts(r)))
w=st('weak-body23');p=w['actual_state']
ck('weak body same supported beam but actual bumper/sag',abs(p[5]-49)<.1 and abs(p[6]-91)<.1 and p[1]>.90 and p[63]==0 and p[43]<-.10 and abs(p[45]-559.55)<.1 and abs(p[46]-29)<.1)
ck('weak physical object support insufficient human proxy ground no outcome',prog(w)[2]==0 and group(w)[7]==0)
ck('weak actual body transfer present but grounded missing',any(x['transfer']==[1,1] and x['grounded']!=[1,1] for x in ts(rows('weak-body23'))))
w=st('wide-reach23');p=w['actual_state']
ck('wide geometry actual reach fails safe',sess(w)['path_cursor']==sess(w)['path_length'] and p[38:40]==[0,0] and p[5]==p[6]==0 and abs(p[7]+p[8]-140)<.1 and p[63]==1 and group(w)[7]==0)
s=st('insufficient-cap23')
ck('insufficient load cap honest defer',sess(s)['plan_rc']==1 and group(s)[7]==0 and all(not x['cmd'][5] and not x['cmd'][11] for x in ts(rows('insufficient-cap23'))))
s=st('no-consent23')
ck('actual contact is not consent',s['actual_state'][38:40]==[1,1] and group(s)[7]==0 and all(not x['cmd'][5] and not x['cmd'][11] for x in ts(rows('no-consent23'))))
s=st('withdraw23')
ck('actual withdrawal loses contact bench and result',s['actual_state'][38:40]==[0,1] and s['actual_state'][5]==0 and s['actual_state'][7]>1 and prog(s)[0]==0 and prog(s)[2]>0 and group(s)[7]==0)
ck('withdraw prior receipt historical only',member(s)[0][10]==230041 and member(s)[1][10]==0)
s=st('new-session23');r=rows('new-session23');old=ts(rows('general-open23'))
ck('new session actual prefix exact',ts(r)[:1020]==old)
ck('same live object new baseline',sess(s,1)['baseline_y']==old[-1]['actual_state'][1] and sess(s,1)['baseline_theta']==old[-1]['actual_state'][2])
ck('new session independent actual 240 grounded samples',group(s,0)[7]==230050 and group(s,1)[7]==230060 and prog(s,1)[2]==240 and member(s,1)[0][10]==230051 and member(s,1)[1][10]==230052)
ck('stale old contact receipt and premature contribution denied',any(x['action']=='X' and x['rc']<0 and len(x['sessions'])==2 for x in r) and any(x['action']=='D' and x['rc']<0 and len(x['sessions'])==2 and x['tick']==1020 for x in r))
r=rows('wrong-authority23');ck('wrong authority no feet move/support',any(x['result']=='denied_authority' for x in r) and all(x['actual_state'][16:18]==[-.5,-.8] and x['actual_state'][25:27]==[1.9,-.8] and x['cmd'][5]==x['cmd'][11]==0 for x in ts(r)))
for p in sorted(E.glob('r23-*')):
 if not p.is_dir() or p.name.startswith(('r23-split-','r23-join-')):continue
 for f in ['state.txt','physical.bin','sync.bin','grasp.bin','trace.jsonl','render-ledger.tsv','plan-23001.json']:ck(p.name+' same '+f,digest(p/f)==digest(E/'general-open23'/f))
 if p.name in ['r23-live','r23-double']:ck(p.name+' same final image',digest(p/'render-last.ppm')==digest(E/'general-open23'/'render-last.ppm'))
def lines(n):return (Path('input')/(n+'-r23.txt')).read_text().splitlines()
def split(name,fixture,input_lines,cut,label):
 p=E/('r23-split-'+label);q=E/('r23-join-'+label);a=Path('input')/('r23-prefix-'+label+'.txt');b=Path('input')/('r23-suffix-'+label+'.txt')
 a.write_text('\n'.join(input_lines[:cut])+'\n');b.write_text('\n'.join(input_lines[cut:])+'\n')
 args=['build/livs_w142_r23','--r23','input/'+fixture+'-r23-fixture.txt'];tail=['0','0','1']
 subprocess.run(args+[str(a),'-',str(p)]+tail,check=True);subprocess.run(args+[str(b),str(p/'state.txt'),str(q)]+tail,check=True)
 target=E/name
 for f in ['state.txt','physical.bin','sync.bin','grasp.bin','render-last.ppm','plan-23001.json']:ck(label+' restored '+f,digest(q/f)==digest(target/f))
 ck(label+' joined trace',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(target/'trace.jsonl').read_bytes())
a=lines('main');split('general-open23','general-open',a,6,'initial-plan')
a=lines('main');j=a.index('approach 360');a[j:j+1]=['approach 180','approach 180'];split('general-blocked23','general-blocked',a,j+1,'alternate')
a=lines('main');j=a.index('support 3 660');split('general-open23','general-open',a,j,'pre-force')
a=lines('main');j=a.index('support 3 660');a[j:j+1]=['support 3 330','support 3 330'];split('general-open23','general-open',a,j+1,'loaded-grounded')
a=lines('main');j=a.index('support 3 660');a[j:j+1]=['support 3 330','support 3 330'];split('weak-body23','weak-body',a,j+1,'weak-loaded')
a=lines('new-session');j=a.index('S 23002 23012 60000 100000 4000');split('new-session23','general-open',a,j,'new-session')
a=lines('withdraw');j=a.index('support 2 180');a[j:j+1]=['support 2 90','support 2 90'];split('withdraw23','general-open',a,j+1,'withdraw')
checks.sort(key=lambda x:x['name']);passed=sum(x['pass_'] for x in checks)
(E/'r23-results.json').write_text(json.dumps({'passed':passed,'total':len(checks),'checks':checks},indent=2)+'\n')
print(passed,len(checks),[x['name'] for x in checks if not x['pass_']])
if passed!=len(checks):raise SystemExit(1)
