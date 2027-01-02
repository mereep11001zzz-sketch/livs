from run import *
old=np.array(prior15[120]['endpoint'][6:]);new=np.array([.702,.04,-.0725]);feet=np.r_[new,old]
for y in [.50,.53,.56]:
 for a in [0,.25,.5,.75,1.]:
  dest=(1-a)*np.array([.55,.0725])+a*np.array([.665,-.0725])
  rr=centered(y,feet,dest,[.51+a*.14,.09-a*.18]);st=childstate(rr[:3],[rr[6:],rr[3:6]],p,pa)
  print(y,a,rr[:3],Q4.exact_space(st,obs[0])[:3])
