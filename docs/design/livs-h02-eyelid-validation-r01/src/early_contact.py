import sys,os
sys.path.insert(0,os.path.abspath("src"))
from eye import *
from mathutils.bvhtree import BVHTree
# Development diagnostic. Later audit also checks which rim segments meet.
if '--early' in sys.argv:
    import eye
    fixed=eye.loop
    def old_curve(e,n,blink,pitch):
        values=list(fixed(e,n,blink,pitch))
        a,_,_,_,_,_,_,zopen,zu,zl=values
        seam=.22*zu+.78*zl-1.06*np.maximum(0,1-a*a)
        values[3]=np.where(blink==1,seam,lerp(zopen,seam,blink))
        return tuple(values)
    eye.loop=old_curve
def selftest(p,rec,b):
 v,ix,e=pair(p,rec,blink=b)
 fx=chart_faces(ix)
 tree=BVHTree.FromPolygons(v.tolist(),fx.tolist())
 overlaps=tree.overlap(tree)
 bad=[]
 for i,j in overlaps:
  if i<j and not set(fx[i]).intersection(fx[j]):
   if b==1 and (i//256)%(ix.shape[1]-1)==0 and (j//256)%(ix.shape[1]-1)==0:continue
   bad.append((i,j))
 gap=[tree.find_nearest(eye['center'])[-1]-eye['radius'] for eye in e.values()]
 print(p,rec,b,'overlap',len(overlaps),'bad',len(bad),'first',[(divmod(i,256),divmod(j,256)) for i,j in bad[:4]],'gap',min(gap),flush=True)
for p in SUBJECTS:
 for rec in ['base','mono','partial','narrow','mix','wide']:
  for b in ([0,0.5,1] if rec in ('base','mono') else [0]):
   selftest(p,rec,b)
