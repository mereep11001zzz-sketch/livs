from continuation import *
import importlib.util
def local(name,filename=None):
 spec=importlib.util.spec_from_file_location('replay_'+name,O26/(filename or name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
E=local('event_normal','event-normal.py');P15=local('physics15');A18=local('augmented18');out=[]
def match(name,obj,indent=None):
 exp=hashlib.sha256((O26/name).read_bytes()).hexdigest();data=json.dumps(obj,**({'indent':indent} if indent else {'separators':(',',':')}),default=lambda x:x.item())+'\n';act=hashlib.sha256(data.encode()).hexdigest();out.append(dict(file=name,expected=exp,actual=act,match=exp==act));print(out[-1],flush=True)
for n in (120,240,480):
 s=START26[n];e=E.event_split(n,s)
 if e['success']:
  q=np.array(e['q']);v=np.array(e['v_minus']);e['stick']=E.impact(s,q,v,'stick');e['frictionless']=E.impact(s,q,v,'normal')
 match(f'R26-EVENT-{n}.json',dict(n=n,source=s,event=e))
for case in ('recover','withdrawal','withdrawal-permanent'):match(f'R26-{case}-120.json',trial(120,case))
p=[];a=[]
for n in (120,240,480):
 r=json.load(open(O26/f'R26-EVENT-{n}.json'));s=r['source'];e=r['event'];q=np.array(e['q']);v=np.array(e['v_minus']);p.append(dict(n=n,rows=P15.solve_physical(s,q,v)));a.append(dict(n=n,result=A18.diagnostic(s,q,v)))
match('R26-PHYSICAL15.json',p,2);match('R26-AUGMENTED18.json',a)
(O26/'R26-REPLAY.json').write_text(json.dumps(out,indent=2)+'\n');assert all(x['match'] for x in out)
