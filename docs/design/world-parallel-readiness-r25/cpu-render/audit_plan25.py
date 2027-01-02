#!/usr/bin/env python3
import json,sys,pathlib,math
from audit_los import hit
def round_away(y):return math.floor(y+.5) if y>=0 else math.ceil(y-.5)
def inflate(rect,p):return (rect[0]-p,rect[1]-p,rect[2]+p,rect[3]+p)
def inside(p,r):return r[0]<=p[0]<=r[2] and r[1]<=p[1]<=r[3]
def route_status(a,target,length,halfwidth,rects):
 bx,bz=round_away(a[64]*1000),round_away(a[65]*1000);tx,tz=target
 loX,hiX=min(bx,tx)-35,max(bx,tx)+length+35
 loZ,hiZ=min(bz,tz)-halfwidth-35,max(bz,tz)+halfwidth+35
 eyes=[(a[k]*1000,a[k+1]*1000)for k in (16,25)];at=[tuple(map(round_away,e))for e in eyes]
 uncertain=False
 for j,r in enumerate(rects):
  if loX>r[2] or hiX<r[0] or loZ>r[3] or hiZ<r[1]:continue
  for ex,ez in at:
   q=(max(r[0],min(ex,r[2])),max(r[1],min(ez,r[3])))
   if (ex-q[0])**2+(ez-q[1])**2<=1199**2 and not any(hit((ex,ez),q,inflate(s,1))for k,s in enumerate(rects)if k!=j):return 1
  uncertain=True
 for z in range(loZ,hiZ+50,50):
  for x in range(loX,hiX+50,50):
   q=(min(x,hiX),min(z,hiZ))
   seen=False
   for eye,origin in zip(eyes,at):
    pad=int(any(abs(v-u)>1e-6 for v,u in zip(eye,origin)))
    if (q[0]-origin[0])**2+(q[1]-origin[1])**2<=(1200-pad)**2 and not any(hit(origin,q,inflate(r,pad))for r in rects):seen=True;break
   uncertain|=not seen
 return 2 if uncertain else 0
def signed(v):return v-(1<<64) if v>=1<<63 else v
def audit(C):
 report=[];errors=[];route_results=[];motion_checks=0
 for d in sorted(C.iterdir()):
  if not(d/'fixture.txt').exists() or d.name.startswith(('initial','r25-split','r25-join')):continue
  r=[];length=halfwidth=None
  for l in (d/'fixture.txt').read_text().splitlines():
   x=l.split()
   if not x:continue
   if x[0]=='F':length,halfwidth=map(int,x[1:3])
   elif x[0]=='R':r.append(tuple(map(int,x[1:])))
  trace=[json.loads(l)for l in (d/'trace.jsonl').read_text().splitlines()]
  prev=None
  for t in trace:
   a=t['actual_state'];session=t['sessions'][-1] if t['sessions'] else None
   if session:
    route=session.get('route',[]);action=t['action']
    if t.get('requested_revision',0)>0:
     target=t['requested_target'];query=prev['actual_state']if t['advanced']and prev else a;expected=route_status(query,target,length,halfwidth,r)
     route_results.append({'profile':d.name,'tick':t['tick'],'target':target,'expected':expected,'observed':t['observed_route'],'rc':t['rc']})
     if expected!=t['observed_route']:errors.append([d.name,t['tick'],'route',expected,t['observed_route']])
    if len(route)==5 and route[0]>0:
     target=[signed(route[2]),signed(route[3])]
     if t['advanced'] and prev and len(t['cmd'])>=17 and t['cmd'][16]==1 and (t['cmd'][14]>0 or t['cmd'][15]>0):
      expected=route_status(prev['actual_state'],target,length,halfwidth,r);motion_checks+=1
      if expected!=0:errors.append([d.name,t['tick'],'positive_horizontal_on_unknown',expected])
   prev=t
  for p in sorted(d.glob('plan-*.json')):
   z=json.loads(p.read_text());sid=int(p.stem.split('-')[1])
   t=next(x for x in trace if x['action']=='G' and x['sessions'] and x['sessions'][-1]['session']==sid)
   a=t['actual_state'];g=z['grid'];ox,oz=g['origin_mm'];res=g['res_mm'];w=g['width'];h=g['depth'];count=paths=0;start_err=len(errors)
   for i,j in enumerate((16,25)):
    f=(a[j]*1000,a[j+1]*1000);at=tuple(map(round_away,f));pad=int(any(abs(v-u)>1e-6 for v,u in zip(f,at)));obs=z['observed'][i]
    for k in range(w*h):
     q=(ox+(k%w)*res,oz+(k//w)*res)
     visible=(q[0]-at[0])**2+(q[1]-at[1])**2<=(1200-pad)**2 and not any(hit(at,q,inflate(v,pad))for v in r)
     exp=int(any(inside(q,inflate(v,186))for v in r+[(round_away(a[64]*1000/50)*50,round_away(a[65]*1000/50)*50-halfwidth,round_away(a[64]*1000/50)*50+length,round_away(a[65]*1000/50)*50+halfwidth)])) if visible else 2
     if exp!=obs[k]:errors.append([d.name,sid,i,k,exp,obs[k]])
     count+=1
    prev=tuple(round_away(v/res)*res for v in f)
    for q in z['paths'][i]:
     k=(q[1]-oz)//res*w+(q[0]-ox)//res
     if not 0<=k<len(obs) or obs[k]!=0 or abs(q[0]-prev[0])+abs(q[1]-prev[1])!=res:errors.append([d.name,sid,i,'path',q])
     prev=q;paths+=1
   report.append({'profile':d.name,'session':sid,'tick':t['tick'],'observed_cells':count,'path_cells':paths,'errors':len(errors)-start_err,'rc':z['rc'],'choice':z['choice']})
 return {'reports':report,'route_records':route_results,'route_checks':len(route_results),'positive_motion_authority_geometry_checks':motion_checks,'observed_cells':sum(x['observed_cells']for x in report),'path_cells':sum(x['path_cells']for x in report),'errors':errors}
if __name__=='__main__':
 a=audit(pathlib.Path(sys.argv[1]));pathlib.Path(sys.argv[2]).write_text(json.dumps(a,indent=2)+'\n');print(len(a['reports']),a['observed_cells'],a['path_cells'],len(a['errors']));assert not a['errors']
