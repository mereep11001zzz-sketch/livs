"""Independent integer/mm closed rectangle LOS oracle using segment orientation,
not the native rational Liang-Barsky implementation. Fraction slab cross-check.
Truth rectangles are audit-only; route uses observed cells 0/1/2.
"""
from collections import deque
from fractions import Fraction
from verify_grasp import oracle
import math
OX,OZ,RES,W,D=-1500,-2000,50,91,37
def rnd(x):return math.floor(x+.5) if x>=0 else math.ceil(x-.5)
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def on(a,b,c):return orient(a,b,c)==0 and all(min(a[i],b[i])<=c[i]<=max(a[i],b[i]) for i in (0,1))
def cross(a,b,c,d):
 o1,o2,o3,o4=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
 return (o1*o2<0 and o3*o4<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
def ray_mm(a,b,r,pad=0):
 l,z,h,t=r[0]-pad,r[1]-pad,r[2]+pad,r[3]+pad
 inside=lambda p:l<=p[0]<=h and z<=p[1]<=t
 if inside(a) or inside(b):return True
 v=[(l,z),(h,z),(h,t),(l,t)]
 return any(cross(a,b,v[i],v[(i+1)%4]) for i in range(4))
def fraction_slab(a,b,r,pad=0):
 lo,hi=Fraction(0),Fraction(1)
 for i in (0,1):
  d=b[i]-a[i];l=r[i]-pad;h=r[i+2]+pad
  if d==0:
   if not l<=a[i]<=h:return False
  else:
   x,y=sorted([Fraction(l-a[i],d),Fraction(h-a[i],d)]);lo=max(lo,x);hi=min(hi,y)
   if lo>hi:return False
 return True
def ray_float(a,b,r,pad=0):
 lo,hi=0.,1.
 for i in (0,1):
  d=b[i]-a[i];l=r[i]-pad;h=r[i+2]+pad
  if abs(d)<1e-15:
   if not l<=a[i]<=h:return False
  else:
   x,y=sorted([(l-a[i])/d,(h-a[i])/d]);lo=max(lo,x);hi=min(hi,y)
   if lo>hi:return False
 return True
def cell(x,z):
 if not(OX<=x<=OX+(W-1)*RES and OZ<=z<=OZ+(D-1)*RES) or (x-OX)%RES or (z-OZ)%RES:return -1
 return (z-OZ)//RES*W+(x-OX)//RES
def coord(i):return [OX+i%W*RES,OZ+i//W*RES]
def independently_choose(com,weight,length,halfwidth,points,caps,rects,p):
 status=[];cost=[];grids=[];parents=[];goalz=-((halfwidth+310+49)//50)*50
 for a,j in [(0,16),(1,25)]:
  ax,az=p[j:j+2];mx,mz=rnd(ax*1000),rnd(az*1000);pad=int(abs(ax*1000-mx)>1e-6 or abs(az*1000-mz)>1e-6);radius=1200-pad;g=[]
  for i in range(W*D):
   x,z=coord(i)
   known=(x-mx)**2+(z-mz)**2<=radius**2 and not any(ray_mm((mx,mz),(x,z),r,pad) for r in rects)
   blocked=any(r[0]-186<=x<=r[2]+186 and r[1]-186<=z<=r[3]+186 for r in rects+[[0,-halfwidth,length,halfwidth]])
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
   i=cell(rnd(point/50)*50,goalz)
   if i<0:status.append(2);cost.append(0)
   elif i in ds:status.append(0);cost.append(ds[i])
   else:status.append(1 if g[i]==1 else 2);cost.append(0)
 rc,choice,react=oracle(com,weight,points,caps,status,cost)
 if rc==0 and points[choice[0]]>=points[choice[1]]:rc=1;choice=[-1,-1];react=[0,0]
 paths=[[],[]]
 if rc==0:
  for a in (0,1):
   x=cell(rnd(points[choice[a]]/50)*50,goalz);parent=parents[a]
   while parent[x]!=x:paths[a].append(coord(x));x=parent[x]
   paths[a].reverse()
 return {'grid':{'origin_mm':[OX,OZ],'res_mm':RES,'width':W,'depth':D},'observed':grids,'status':status,'cost_mm':cost,'choice':choice,'reaction_mN':react,'rc':rc,'paths':paths}
