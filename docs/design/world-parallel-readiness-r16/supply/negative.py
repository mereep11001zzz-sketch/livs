from model import *
from scipy.ndimage import label
# Diagonal contact is not a positive-width physical face. Separate topological D8 from hydraulic D4.
z=np.full((3,3),2.);z[0,0]=z[1,1]=0.
wet=z<.5;_,c4=label(wet,np.array([[0,1,0],[1,1,1],[0,1,0]]));_,c8=label(wet,np.ones((3,3)))
assert c4==2 and c8==1
# A plateau with a lower edge outlet: steepest descent without flat-resolution may create an extra basin.
flat=np.ones((5,5));flat[2,4]=0.
l,r=watershed(flat,4);_,wet_components=label(flat<1.1,np.array([[0,1,0],[1,1,1],[0,1,0]]))
assert len(r)>1 and wet_components==1
dump('TOPOLOGY-NEGATIVE.json',dict(diagonal={'wet_D4_components':c4,'wet_D8_components':c8,'positive_width_face':False,'physical_direct_transfer_qualified':False},plateau={'z_m':flat.tolist(),'strict_descent_roots':r.tolist(),'watershed_basins':len(r),'wet_components_above_plateau':wet_components,'flat_resolution_unqualified':True,'observed_failure_preserved':True},actual_qualified=False))
