#!/usr/bin/env python3
"""Independent integer edge intersection oracle. Native uses closed slab rational clipping."""
import sys,random,json,pathlib,csv,subprocess
from fractions import Fraction
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def within(a,b,p):return min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1])
def meet(a,b,c,d):
 w,x,y,z=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
 return (w*x<0 and y*z<0) or (w==0 and within(a,b,c)) or (x==0 and within(a,b,d)) or (y==0 and within(c,d,a)) or (z==0 and within(c,d,b))
def hit(a,b,r):
 x,z,u,v=r; c=[(x,z),(u,z),(u,v),(x,v)]
 inside=lambda p:x<=p[0]<=u and z<=p[1]<=v
 return inside(a) or inside(b) or any(meet(a,b,c[i],c[(i+1)%4]) for i in range(4))
def cases():
 # Exact R22 failure query plus +-1mm shifts, segment reversals and mirrors.
 a=(-500,-800);b=(550,-450);r=(-300,-650,-50,-550)
 rows=[]
 def add(name,a,b,r):rows.append((name,*a,*b,*r,int(hit(a,b,r))))
 for axis in (0,1):
  for da in (-1,0,1):
   for db in (-1,0,1):
    q=list(a);p=list(b);q[axis]+=da;p[axis]+=db
    for swap in range(2):
     for mx,mz in ((1,1),(-1,1),(1,-1),(-1,-1)):
      s,t=(q,p) if not swap else (p,q);c,d=(r[0]*mx,r[1]*mz),(r[2]*mx,r[3]*mz)
      add(f'corner{axis}:{da}:{db}:{swap}:{mx}:{mz}',(s[0]*mx,s[1]*mz),(t[0]*mx,t[1]*mz),(min(c[0],d[0]),min(c[1],d[1]),max(c[0],d[0]),max(c[1],d[1])))
 # Horizontal, vertical, point-segment and edge tangencies.
 for dx in (-1,0,1):
  for dy in (-1,0,1):
   add(f'edge-h:{dx}:{dy}',(-10,dy),(10,dy),(0,0,5,5))
   add(f'edge-v:{dx}:{dy}',(dx,-10),(dx,10),(0,0,5,5))
   add(f'point:{dx}:{dy}',(dx,dy),(dx,dy),(0,0,5,5))
 rand=random.Random(23022)
 for i in range(1024):
  a,b=[tuple(rand.randrange(-1500,3001) for _ in range(2)) for j in range(2)]
  x,y=rand.randrange(-1200,1200),rand.randrange(-1200,1200);r=(x,y,x+rand.randrange(0,1000),y+rand.randrange(0,1000))
  add('random'+str(i),a,b,r)
 return rows
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
 rows=cases()
 with (out/'los-cases.tsv').open('w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['name','ax','az','bx','bz','xmin','zmin','xmax','zmax','expected_hit']);w.writerows(rows)
 print('cases',len(rows),'hit',sum(r[-1] for r in rows))
