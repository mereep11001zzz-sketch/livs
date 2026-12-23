"""Pure mathematical fixture for attachment/plane data contract, NOT a body, rig or physics test."""
import numpy as np, json
from pathlib import Path
P=Path(__file__).parent
def norm(v):
 n=np.linalg.norm(v)
 if n<1e-10: raise ValueError('degenerate landmarks')
 return v/n
def frame(o,axial,lateral):
 o,axial,lateral=map(lambda x:np.array(x,dtype=float),(o,axial,lateral))
 z=norm(axial-o)
 x=norm((lateral-o)-np.dot(lateral-o,z)*z)
 y=np.cross(z,x)
 R=np.column_stack([x,y,z])
 if np.linalg.det(R)<0.999999:raise ValueError('invalid orientation')
 return o,R
def bary(tri,w):
 tri,w=np.asarray(tri,dtype=float),np.asarray(w,dtype=float)
 if tri.shape!=(3,3) or w.shape!=(3,) or np.min(w)<0 or abs(sum(w)-1)>1e-9:raise ValueError('invalid barycentric')
 if np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))<1e-10:raise ValueError('degenerate triangle')
 return w@tri
def resolve(mesh,anchor):
 if mesh['rev']!=anchor['rev'] or mesh['side']!=anchor['side']:raise ValueError('revision or side mismatch')
 return bary(mesh['verts'],anchor['weights'])
def test_invalid(fn):
 try:fn()
 except ValueError:return True
 return False
def close(a,b):return bool(np.allclose(a,b,atol=1e-9))
def integrate(s,A):
 s,A=np.asarray(s),np.asarray(A)
 if len(s)!=len(A) or len(s)<2 or np.any(np.diff(s)<=0) or np.any(A<0):raise ValueError('invalid slices')
 return float(np.sum(np.diff(s)*(A[1:]+A[:-1])/2))
O,R=frame([10,20,30],[10,20,130],[40,20,30])
# Disjoint synthetic right/left bone examples, not inferred human measurements.
ol,rl=frame([-10,20,30],[-10,20,130],[-40,20,30])
mesh={'rev':'demo-r0','side':'R','verts':[[0,0,0],[4,0,0],[0,6,0]]}
att={'rev':'demo-r0','side':'R','weights':[.25,.25,.5]}
local=resolve(mesh,att)
p=O+R@local
# A rotation with 90 degrees about Z and translated bone.
rz=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
p2=np.array([25,30,35])+rz@R@local
plane_o=np.array([0.,0.,50.]);plane_n=norm(np.array([0.,1.,1.]))
tests={
 'FX01_axes_right_handed':close(R.T@R,np.eye(3)) and close(np.linalg.det(R),1),
 'FX02_left_independent_right_handed':close(rl.T@rl,np.eye(3)) and close(np.linalg.det(rl),1) and not close(R,rl),
 'FX03_roundtrip_local_world':close(R.T@(p-O),local),
 'FX04_barycentric_surface_anchor':close(local,[1,3,0]),
 'FX05_anchor_follows_rotation_translation':close(p2,[22,31,35]) and close((rz@R).T@(p2-[25,30,35]),local),
 'FX06_reject_wrong_revision':test_invalid(lambda:resolve(mesh,dict(att,rev='demo-r1'))),
 'FX07_reject_wrong_side':test_invalid(lambda:resolve(mesh,dict(att,side='L'))),
 'FX08_reject_collinear_bone_landmarks':test_invalid(lambda:frame([0,0,0],[0,0,1],[0,0,2])),
 'FX09_reject_bad_surface_weights':test_invalid(lambda:bary(mesh['verts'],[.9,.3,-.2])),
 'FX10_reject_zero_area_patch_triangle':test_invalid(lambda:bary([[0,0,0],[1,0,0],[2,0,0]],[.5,.25,.25])),
 'FX11_section_plane_distance':close(np.dot(np.array([1.,5.,45.])-plane_o,plane_n),0),
 'FX12_volume_slice_unit_mm3':close(integrate([0,10,20],[100,150,200]),3000),
 'FX13_volume_reject_invalid_order':test_invalid(lambda:integrate([0,10,5],[100,150,200])),
}
assert all(tests.values()),tests
(P/'fixture-result.json').write_text(json.dumps({'category':'SYNTHETIC_MATH_ONLY','not_verified':['human attachment coordinates','anatomical geometry','mesh contact','animation','game','performance'],'cases':tests,'example_attachment_local_mm':local.tolist(),'example_world_mm':p.tolist(),'example_moved_world_mm':p2.tolist(),'example_volume_mm3':3000},indent=2)+'\n')
print(f'{sum(tests.values())}/{len(tests)} synthetic math tests, no human model')
