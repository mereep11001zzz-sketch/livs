import ctypes as C,math,pathlib as P,sys
p=P.Path(__file__).resolve().parent
l=C.CDLL(str(p/'build/liblivs_carry.so'))
l.livs_r24_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r24_create.restype=C.c_void_p
l.livs_r24_step_n.argtypes=[C.c_void_p,C.POINTER(C.c_double),C.c_int];l.livs_r24_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r24_destroy.argtypes=[C.c_void_p]
l.livs_r24_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r24_save.restype=C.c_size_t;l.livs_r24_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r24_load.restype=C.c_void_p
def st(h):
 a=(C.c_double*92)();assert l.livs_r24_state(h,a);return tuple(a)
def adv(h,c,n=32):assert l.livs_r24_step_n(h,(C.c_double*16)(*c),n);return st(h)
def save(h):
 n=l.livs_r24_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r24_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r24_load(C.create_string_buffer(b),len(b))
normal=(1.4,.10,.85,140,55,70,80,120,12000,18000)
def create(cfg=normal,rects=()):
 r=(C.c_double*(4*len(rects)))(*(v for rr in rects for v in rr));return l.livs_r24_create((C.c_double*10)(*cfg),(C.c_double*4)(-.5,-.8,cfg[0]+.5,-.8),r if rects else None,len(rects))
def cmd(t,a,goal=(.4,0.),xs=(.2,1.2),caps=(60,100),stance=-.45,move=True,width=.1,stop=1020,hold=True):
 c=[];lead=[0,0];hc=[0,0]
 for i,j in enumerate((16,25)):
  x=xs[i]
  if t<240:v=(5*(x-a[j]),5*(stance-a[j+1]));ty=.67;tz=-.08;cap=0
  elif t<300:v=(0,0);ty=.67;tz=-.08;cap=0
  elif t<360:v=(0,0);ty=.715;tz=0;cap=0
  else:
   ty=.95;tz=a[65];cap=caps[i];v=(0,0)
   if t>=stop and move:
    # proportional target velocity with explicit slip damper acting on actual beam velocity
    ex=goal[0]-a[64];ez=goal[1]-a[65]
    vx=max(-.15,min(.15,1.8*ex));vz=max(-.15,min(.15,1.8*ez))
    lead[i]=max(-.015,min(.015,.04*(vx-a[66])));tz=a[65]+max(-.015,min(.015,.04*(vz-a[67])))
    v=(max(-.30,min(.30,vx+5*(x+a[64]-a[j]))),max(-.30,min(.30,vz+5*(stance+a[65]-a[j+1]))))
    hc[i]=20 if i==0 else 40
  c.extend([*v,x,ty,tz,cap])
 return [*c,*lead,*hc]
if __name__=='__main__':
 for goal in ((.4,0),(0,.25),(.3,.15)):
  h=create();assert h
  for t in range(1800):
   a=st(h);c=cmd(t,a,goal);a=adv(h,c)
   if t in (359,479,599,959,1019,1059,1119,1199,1299,1399,1599,1799):
    print(goal,t+1,'beam',[round(a[k],6) for k in (1,5,6,63,64,65,66,67,68,69,70,71,86,91)],'feet', [round(a[k],5)for k in (16,17,25,26)],'slip',[round(x,5)for x in a[82:86]],'cap',a[88:90])
  b=save(h);q=ld(b);assert st(q)==a and save(q)==b
  l.livs_r24_destroy(q);l.livs_r24_destroy(h)
