"""P2.53h -> P2.54. Redistribute brachialis motion without moving the ulnar end."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
import contraction as c

# Individually fitted centre travel for sections 11..13. Bind frame,
# game XYZ mm. The original weight gradients blend these over the elbow.
PATH={
 'M':[(-1.407,6.970,-.036),(-4.864,12.759,.145),(-7.660,4.734,4.332)],
 'F':[(-2.335,4.178,-1.385),(.712,10.162,1.712),(-8.645,2.806,.718)]}
def update(s):
    obj=bpy.data.objects['Muscle'+s]
    assert obj['distal_fit']=='P2.53h' and 'deep_slide' not in obj
    _,_,u,front,paths=c.frame(s)
    start,end=paths['Brachialis']
    obj.data.calc_loop_triangles()
    t=np.array([p.vertices[:] for p in obj.data.loop_triangles])
    t=t[(t.min(1)>=start)&(t.max(1)<end)]-start
    assert len(t)==476
    key=obj.data.shape_keys.key_blocks[c.KEY]
    base=c.points(obj.data.vertices)[start:end].reshape(15,16,3)
    out=c.points(key.data)
    x=out[start:end].reshape(15,16,3)
    delta=(x-base).mean(1)
    # Carry axial travel through section 10, retaining the anterior lift.
    x[9:11]+=((delta[8]-delta[9:11])@u)[:,None,None]*u
    x[11:14]+=(np.array(PATH[s])[:,[0,2,1]]*[1,-1,1]-delta[11:14])[:,None,:]
    # Recover closed volume in the belly with no extra collar displacement.
    ring=np.arange(15)
    # Preserve clearance at the anterior septum of F. Expand across
    # its proximal belly, not against the short head at section 8.
    if s=='F':
        front=np.cross(front,u)
    radial=(x-x.mean(1,keepdims=True))@front
    field=(c.ramp(ring,2,5)*c.ramp(ring,8,5) if s=='F' else c.ramp(ring,2,5)*c.ramp(ring,11,8))[:,None,None]*radial[:,:,None]*front
    target=c.volume(base,t)
    lo,hi=-.3,.3
    assert c.volume(x+lo*field,t)<target<c.volume(x+hi*field,t)
    for _ in range(32):
        mid=(lo+hi)*.5
        if c.volume(x+mid*field,t)<target:lo=mid
        else:hi=mid
    x+=mid*field
    assert np.array_equal(x[[0,1,14]],base[[0,1,14]])
    print(s,'depth gain',mid,'volume ml',target/1000,c.volume(x,t)/1000)
    key.data.foreach_set('co',(out*.001).astype('f').ravel())
    obj['deep_slide']='P2.54'
    for name in ('Support','Skin'):
        layer=bpy.data.objects[name+s]
        v=c.points(layer.data.vertices)
        owners=np.array([sum(g.weight for g in p.groups if layer.vertex_groups[g.group].name=='ArmL') for p in layer.data.vertices])
        shape=v+c.transfer(s,name,v,owners)
        layer.data.shape_keys.key_blocks[c.KEY].data.foreach_set('co',(shape*.001).astype('f').ravel())
if __name__=='__main__':
    dst=Path(sys.argv[-1]).resolve()
    assert not dst.exists() and dst.stem=='Adults'
    for sex in 'MF':update(sex)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
