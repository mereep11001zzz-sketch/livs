import json,numpy as np
from moving_column import cleanup_zero
rows=[]
for m in (1e-100,1e-20):
 X=np.zeros((2,1,1,4));ov=np.zeros((2,1,8));L=np.zeros(17);X[0,0,0,1]=m
 ok=cleanup_zero(X,ov,L);rows.append(dict(input_mass=m,valid=bool(ok),live=float(X[...,1].sum()),trace=float(ov[:,:,5].sum())))
json.dump(rows,open('invalid-state-results.json','w'),indent=2);print(rows)
