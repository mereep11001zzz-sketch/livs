#!/usr/bin/env python3
import json,sys,pathlib,math
from audit_los import hit
def round_away(y):return math.floor(y+.5) if y>=0 else math.ceil(y-.5)
def inflate(rect,p):return (rect[0]-p,rect[1]-p,rect[2]+p,rect[3]+p)
def inside(p,r):return r[0]<=p[0]<=r[2] and r[1]<=p[1]<=r[3]
def audit(C):
 report=[];errors=[]
 for d in sorted(C.iterdir()):
  if not(d/'fixture.txt').exists() or d.name.startswith(('initial','r23-split','r23-join')):continue
  r=[];length=halfwidth=None
  for l in (d/'fixture.txt').read_text().splitlines():
   x=l.split()
   if not x:continue
   if x[0]=='F':length,halfwidth=map(int,x[1:3])
   elif x[0]=='R':r.append(tuple(map(int,x[1:])))
  trace=[json.loads(l)for l in (d/'trace.jsonl').read_text().splitlines()]
  for p in sorted(d.glob('plan-*.json')):
   z=json.loads(p.read_text());sid=int(p.stem.split('-')[1])
   t=next(x for x in trace if x['action']=='G' and x['sessions'] and x['sessions'][-1]['session']==sid)
   a=t['actual_state'];g=z['grid'];ox,oz=g['origin_mm'];res=g['res_mm'];w=g['width'];h=g['depth'];count=paths=0;start_err=len(errors)
   for i,j in enumerate((16,25)):
    f=(a[j]*1000,a[j+1]*1000);at=tuple(map(round_away,f));pad=int(any(abs(v-u)>1e-6 for v,u in zip(f,at)));obs=z['observed'][i]
    for k in range(w*h):
     q=(ox+(k%w)*res,oz+(k//w)*res)
     visible=(q[0]-at[0])**2+(q[1]-at[1])**2<=(1200-pad)**2 and not any(hit(at,q,inflate(v,pad))for v in r)
     exp=int(any(inside(q,inflate(v,186))for v in r+[(0,-halfwidth,length,halfwidth)])) if visible else 2
     if exp!=obs[k]:errors.append([d.name,sid,i,k,exp,obs[k]])
     count+=1
    prev=tuple(round_away(v/res)*res for v in f)
    for q in z['paths'][i]:
     k=(q[1]-oz)//res*w+(q[0]-ox)//res
     if not 0<=k<len(obs) or obs[k]!=0 or abs(q[0]-prev[0])+abs(q[1]-prev[1])!=res:errors.append([d.name,sid,i,'path',q])
     prev=q;paths+=1
   report.append({'profile':d.name,'session':sid,'tick':t['tick'],'observed_cells':count,'path_cells':paths,'errors':len(errors)-start_err,'rc':z['rc'],'choice':z['choice']})
 return {'reports':report,'observed_cells':sum(x['observed_cells']for x in report),'path_cells':sum(x['path_cells']for x in report),'errors':errors}
if __name__=='__main__':
 a=audit(pathlib.Path(sys.argv[1]));pathlib.Path(sys.argv[2]).write_text(json.dumps(a,indent=2)+'\n');print(len(a['reports']),a['observed_cells'],a['path_cells'],len(a['errors']));assert not a['errors']
