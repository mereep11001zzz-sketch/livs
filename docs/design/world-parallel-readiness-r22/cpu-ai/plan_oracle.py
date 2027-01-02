"""Independent bounded perception and route oracle from known test fixture.
The candidate uses only observed grid (0 clear, 1 blocked, 2 unknown), not rect list.
Here rect truth is auditor-only to reconstruct actual local rays.
"""
from collections import deque
from verify_grasp import oracle
import math
OX,OZ,RES,W,D,GOALZ=-1000,-1200,50,61,21,-350
def rnd(x):return math.floor(x+.5) if x>=0 else math.ceil(x-.5)
def ray(a,b,r,pad=0):
 lo,hi=0.,1.
 for i in (0,1):
  d=b[i]-a[i];x0=r[i]-pad;x1=r[i+2]+pad
  if abs(d)<1e-15:
   if not x0<=a[i]<=x1:return False
  else:
   x,y=sorted(((x0-a[i])/d,(x1-a[i])/d));lo=max(lo,x);hi=min(hi,y)
   if lo>hi:return False
 return True
def cell(x,z):
 if not(OX<=x<=OX+(W-1)*RES and OZ<=z<=OZ+(D-1)*RES) or (x-OX)%RES or (z-OZ)%RES:return -1
 return (z-OZ)//RES*W+(x-OX)//RES
def coord(i):return [OX+i%W*RES,OZ+i//W*RES]
def independently_choose(com,points,caps,rects,p):
 status=[];cost=[];grids=[];parents=[]
 for a,j in [(0,16),(1,25)]:
  ax,az=p[j:j+2];g=[]
  for i in range(W*D):
   x,z=(v/1000 for v in coord(i))
   known=math.hypot(x-ax,z-az)<=1.2 and not any(ray((ax,az),(x,z),r) for r in rects)
   blocked=any(r[0]-.186<=x<=r[2]+.186 and r[1]-.186<=z<=r[3]+.186 for r in rects+[[0.,-.04,1.,.04]])
   g.append(int(blocked) if known else 2)
  grids.append(g)
  sx=rnd(ax*1000/RES)*RES;sz=rnd(az*1000/RES)*RES;k=cell(sx,sz)
  parent={};ds={}
  if k>=0 and g[k]==0 and math.hypot(ax-sx/1000,az-sz/1000)<=.037:
   parent[k]=k;ds[k]=0;que=deque([k])
   while que:
    i=que.popleft();x,z=coord(i)
    for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
     n=cell(x+dx*RES,z+dz*RES)
     if n>=0 and g[n]==0 and n not in ds:ds[n]=ds[i]+RES;parent[n]=i;que.append(n)
  parents.append(parent)
  for point in points:
   i=cell(point,GOALZ)
   if i<0:status.append(2);cost.append(0)
   elif i in ds:status.append(0);cost.append(ds[i])
   else:status.append(1 if g[i]==1 else 2);cost.append(0)
 rc,choice,react=oracle(com,120000,points,caps,status,cost)
 if rc==0 and points[choice[0]]>=points[choice[1]]:rc=1;choice=[-1,-1];react=[0,0]
 paths=[[],[]]
 if rc==0:
  for a in (0,1):
   x=cell(points[choice[a]],GOALZ);parent=parents[a]
   while parent[x]!=x:paths[a].append(coord(x));x=parent[x]
   paths[a].reverse()
 return {'grid':{'origin_mm':[OX,OZ],'res_mm':RES,'width':W,'depth':D},'observed':grids,'status':status,'cost_mm':cost,'choice':choice,'reaction_mN':react,'rc':rc,'paths':paths}
