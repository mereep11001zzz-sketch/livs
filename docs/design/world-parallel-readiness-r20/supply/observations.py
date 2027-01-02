from r20_model import *
rows=[]
for name,z in fixtures().items():
 for f in old.physical_faces(name,z):
  for n in (2,4,8):
   t,v=old.samples(f,n);spread=float(np.ptp(v));known=f['amplitude_m']>0
   rows.append(dict(case=name,face_id=f['face_id'],synthetic_segments=n,observed_variation_m=spread,observed_variation_detects_lip=spread>1e-12,known_synthetic_lip=known,synthetic_gradient_bound_m=2*np.pi*f['amplitude_m'],bound_based_protect=known,actual_measurement_bound_known=False,actual_qualification=False))
write('OBSERVATION-DETECTION.tsv',rows)
