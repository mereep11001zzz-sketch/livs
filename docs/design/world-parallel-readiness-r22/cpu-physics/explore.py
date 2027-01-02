import ctypes as C, math
l=C.CDLL('./build/liblivs_approach.so');l.livs_r22_create.argtypes=[C.c_double]*5+[C.POINTER(C.c_double),C.c_size_t];l.livs_r22_create.restype=C.c_void_p
l.livs_r22_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r22_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r22_destroy.argtypes=[C.c_void_p]
p=l.livs_r22_create(.65,-.5,-.8,1.5,-.8,None,0);a=(C.c_double*40)()
for t in range(840):
 l.livs_r22_state(p,a)
 c=[]
 for j,x in [(16,.15),(25,.95)]:
  if t<120:
   d=(x-a[j],-.35-a[j+1]);v=tuple(max(-1,min(1,5*k)) for k in d)
   ty=.67;tz=-.08;cap=0
  elif t<240:
   v=(0,0);ty=.67;tz=-.08;cap=0
  elif t<300:
   v=(0,0);ty=.715;tz=0;cap=0
  else:
   v=(0,0);ty=.95;tz=0;cap=50 if j==16 else 90
  c.extend([*v,x,ty,tz,cap])
 assert l.livs_r22_step(p,(C.c_double*12)(*c));l.livs_r22_state(p,a)
 if t in (59,119,179,239,299,359,419,479,599,839):print(t+1,[round(v,5) for v in a[:15]],'feet hand', [round(v,4) for v in a[16:34]], list(a[38:]))
l.livs_r22_destroy(p)
