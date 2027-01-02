from model import *
q=np.r_[R17END[120]['endpoint'],np.zeros(4)]
print('q',q,'mass',M_RES,RES_COM,'geometry',geometry(q))
hand=arm_kin(q,0)[3];print('initial hand',hand)
for x in [.76,.80,.84]:
 target=np.array([x,.72,hand[2]]);ab=arm_ik(q,0,target);print('target',target,'angles',ab)
 if ab is not None:
  z=q.copy();z[9:11]=ab;print('target geo',geometry(z),arm_kin(z,0)[:4])
  for way in [[0,-1.5],[.7,-1.5],[1.57,0],[1.57,-1.2],[1.8,-1.8]]:
   pts=[q.copy(),q.copy(),z.copy()];pts[1][9:11]=way;minimum=1e9;hits=0
   for a,b in zip(pts,pts[1:]):
    for t in np.linspace(0,1,21):
     res=geometry(a+(b-a)*t);hits+=sum(not g['ok'] for g in res);minimum=min(minimum,*[g['clearance_m'] for g in res])
   print('way',way,'hits',hits,'clearance',minimum)
