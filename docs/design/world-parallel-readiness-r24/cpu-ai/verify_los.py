"""Exact closed corner/tangent and perturbation tests with independent Fraction oracle."""
import pathlib,argparse,random
from plan_oracle import ray_mm,fraction_slab,ray_float
from verify_frontier_r24 import jwrite
H=pathlib.Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,default=H);a=p.parse_args();tests=[];examples=[]
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 r=[0,0,100,100]
 # Segment touches lower-left corner along a diagonal with outside endpoints.
 for d in [-1,0,1]:
  start=(-100,100+d);target=(100,-100+d);exact=ray_mm(start,target,r);ck('corner perturbation '+str(d),exact==(d>=0) and exact==fraction_slab(start,target,r));examples.append({'kind':'corner','perturbation_mm':d,'hit':exact,'ray':[start,target],'rect':r})
 # Horizontal line along lower edge and adjacent lines.
 for d in [-1,0,1]:
  start=(-100,d);target=(200,d);exact=ray_mm(start,target,r);ck('tangent perturbation '+str(d),exact==(d>=0) and exact==fraction_slab(start,target,r));examples.append({'kind':'tangent','perturbation_mm':d,'hit':exact,'ray':[start,target],'rect':r})
 # Stationary endpoints on boundary/inside/outside.
 for p0,expect in [((0,0),True),((100,100),True),((50,0),True),((101,0),False),((-1,-1),False)]:
  ck('stationary point '+str(p0),ray_mm(p0,p0,r)==expect and fraction_slab(p0,p0,r)==expect)
 # Pad for rounded observer pose intentionally converts near-miss into conservative unknown.
 ck('1mm rounded-observer padding denies 1mm miss',not ray_mm((-100,-1),(200,-1),r) and ray_mm((-100,-1),(200,-1),r,1))
 rng=random.Random(2301)
 for k in range(1024):
  x,z=rng.randrange(-2000,2001),rng.randrange(-2000,2001);rr=(x,z,x+rng.randrange(0,1000),z+rng.randrange(0,1000));aa,b=[(rng.randrange(-3000,3001),rng.randrange(-3000,3001)) for _ in range(2)];pad=k%2
  e=ray_mm(aa,b,rr,pad);ck('random rational orientation '+str(k),e==fraction_slab(aa,b,rr,pad)==ray_mm(b,aa,rr,pad))
 # Find exact corner that old decimal float slab misses, without choosing a favorable after-the-fact epsilon.
 misses=[]
 for k in range(10000):
  corner=(rng.randrange(-1000,1001),rng.randrange(-1000,1001));u,v=rng.randrange(1,100),rng.randrange(1,100);l,h=rng.randrange(1,10),rng.randrange(1,10)
  aa=(corner[0]-l*u,corner[1]+l*v);bb=(corner[0]+h*u,corner[1]-h*v);rr=(corner[0],corner[1],corner[0]+100,corner[1]+100)
  old=ray_float((aa[0]/1000,aa[1]/1000),(bb[0]/1000,bb[1]/1000),[x/1000 for x in rr])
  if not old and ray_mm(aa,bb,rr):
   misses.append({'a_mm':aa,'b_mm':bb,'rect_mm':rr,'old_float':False,'exact_closed':True})
   if len(misses)>=5:break
 ck('old float false-negative preserved, exact closed hits',len(misses)==5 and all(fraction_slab(x['a_mm'],x['b_mm'],x['rect_mm']) for x in misses))
 jwrite(a.out/'LOS-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'examples':examples,'old_float_false_negative':misses,'seed':2301})
 print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
