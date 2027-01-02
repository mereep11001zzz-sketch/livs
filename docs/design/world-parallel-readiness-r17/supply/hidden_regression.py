from topology import *
# R16 same-anchor hidden depression remains unidentifiable. Re-run known shape/plane at 24,48,96.
r=[]
for n in (24,48,96):
 u=(np.arange(n)+.5)/n;x,y=np.meshgrid(u,u)
 for mode in ('hidden','plane'):
  z=10-.3*x-(3*np.sin(2*np.pi*x)**2*np.sin(2*np.pi*y)**2 if mode=='hidden' else 0.)
  for conn in (4,8):
   a,roots,amb,ev=plateau_route(z,conn);f=faces(z,a)
   st=np.ones((3,3),int) if conn==8 else np.array([[0,1,0],[1,1,1],[0,1,0]])
   assert len(roots)==(4 if mode=='hidden' else 1)
   for h in (7.5,8.5,9.5,9.75,10.1):
    wet=z<h;_,num=label(wet,st);ids=set(int(i) for i in np.unique(a[wet]));p={i:i for i in ids}
    def root(i):
     while p[i]!=i:i=p[i]
     return i
    for (i,j),faces_ in f.items():
     if i in ids and j in ids and min(x[0] for x in faces_)<h:
      a0,b0=root(i),root(j);p[max(a0,b0)]=min(a0,b0)
    graph=len(set(root(i) for i in ids))
    r.append(dict(mode=mode,n=n,connectivity=f'D{conn}',stage_m=h,basins=len(roots),independent_wet_components=num,physical_face_graph_components=graph,mismatch=abs(graph-num),known_actual_terrain=False))
write('HIDDEN-REGRESSION.tsv',r)
