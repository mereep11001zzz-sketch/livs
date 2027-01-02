import ctypes as C,math
l=C.CDLL('./build/liblivs_bodyload.so');l.livs_r23_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r23_create.restype=C.c_void_p
l.livs_r23_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r23_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r23_destroy.argtypes=[C.c_void_p]
for name,cfg,points,caps,stance in [
 ('normal',[1.4,.10,.85,140,55,70,80,120,12000,18000],[.2,1.2],[60,100],-.45),
 ('weak',[1.4,.10,.85,140,55,70,20,120,12000,18000],[.2,1.2],[60,100],-.45),
 ('wide',[1.4,.16,.85,140,55,70,80,120,12000,18000],[.2,1.2],[60,100],-.50),
 ('known',[1,.04,.7,120,55,70,80,120,12000,18000],[0,1],[50,90],-.35)]:
 p=l.livs_r23_create((C.c_double*10)(*cfg),(C.c_double*4)(-.5,-.8,cfg[0]+.5,-.8),None,0);assert p;a=(C.c_double*64)()
 for t in range(960):
  l.livs_r23_state(p,a);c=[]
  for i,j in enumerate((16,25)):
   x=points[i]
   if t<180:d=(x-a[j],stance-a[j+1]);v=(5*d[0],5*d[1]);ty=.67;tz=-.08;cap=0
   elif t<300:v=(0,0);ty=.67;tz=-.08;cap=0
   elif t<360:v=(0,0);ty=.715;tz=0;cap=0
   else:v=(0,0);ty=.95;tz=0;cap=caps[i]
   c.extend([*v,x,ty,tz,cap])
  assert l.livs_r23_step(p,(C.c_double*12)(*c));l.livs_r23_state(p,a)
  if t in (359,419,479,599,839,959):print(name,t+1, [round(v,5) for v in a[1:9]],'body', [round(v,5) for v in a[43:63]],'geom',list(a[38:40]),'ready',a[63])
 l.livs_r23_destroy(p)
