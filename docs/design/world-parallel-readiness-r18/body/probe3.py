from model import *
q=np.r_[R17END[120]['endpoint'],np.zeros(4)]
for rise in [.03,.04,.05,.06]:
 r=q.copy();r[1]+=rise;hand=arm_kin(r,0)[3];targ=np.array([.80,.72,hand[2]]);ab=arm_ik(r,0,targ);pre=arm_ik(r,0,targ+[0,.025,0]);print('rise',rise,'ab',ab,'body',geometry(r),flush=True)
 for way in [[[0,-2.4],[1.7,-2.4]],[[0,-2.4],[1.9,-2.4]],[[-.7,-2.4],[1.7,-2.4]]]:
  p0=r.copy();hits=0;minimum=1e9
  for z in way+[pre.tolist(),ab.tolist()]:
   p1=r.copy();p1[9:11]=z
   for t in np.linspace(0,1,21):
    g0=geometry(p0+(p1-p0)*t);hits+=sum(not w['ok'] for w in g0);minimum=min(minimum,*[w['clearance_m'] for w in g0])
   p0=p1
  print(way,hits,minimum,flush=True)
