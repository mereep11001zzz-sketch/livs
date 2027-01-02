from topology import *
# Known synthetic observation bound only (not a real DEM accuracy estimate).
# Classify each edge as definitely lower, definitely higher, or unresolved. Do not fabricate a plateau.
rows=[]
for e in (0.,1e-7,1e-4):
 z=fixtures()['single_outlet'];z[0,0]-=e;n=z.size
 for tol in (0.,5e-8,1e-6,1e-3):
  lo=z.ravel()-tol;hi=z.ravel()+tol;counts={'definite_down':0,'definite_up':0,'unresolved':0}
  for i in range(n):
   for j in neighbors(i,z.shape,4):
    if i>=j:continue
    kind='definite_down' if hi[j]<lo[i] else ('definite_up' if hi[i]<lo[j] else 'unresolved');counts[kind]+=1
  # hidden local low point is definite only if its entire uncertainty interval is below neighbors' intervals.
  corner_definite=all(hi[0]<lo[j] for j in neighbors(0,z.shape,4));known_exit_definite=all(hi[14]<lo[j] for j in neighbors(14,z.shape,4))
  rows.append(dict(corner_perturbation_m=e,synthetic_bound_m=tol,corner_definite_minimum=corner_definite,known_exit_definite_minimum=known_exit_definite,**counts,actual_bound_known=False,actual_qualified=False))
write('SYNTHETIC-ELEVATION-INTERVALS.tsv',rows)
