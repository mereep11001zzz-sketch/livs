"""P2.57. Reallocate anterior arm volume on P2.56c without moving attachment collars."""
from pathlib import Path
import json,sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import contraction as c

def surfaces(sex):
    obj=bpy.data.objects['Muscle'+sex]
    arm=bpy.data.objects['Drive.'+sex]
    meta=json.loads(arm['arm_paths'])
    lo=meta['Structure'][0][3]
    hum=c.points(bpy.data.objects['Structure'+sex].data.vertices[lo:lo+208]).reshape(-1,16,3)
    shaft=hum.mean(1)
    u=shaft[8]-shaft[6]
    p=np.array([0.,-1.,0.])
    p-=u*(p@u)/(u@u)
    p/=np.linalg.norm(p)
    *_,paths=c.frame(sex)
    paths['BrachialisDeep']=meta['Muscle'][-1][-2:]
    return obj,paths,shaft[6],u,p

def layout(x,kind,pivot,u,normal,gain):
    cover=.45*gain
    z=np.arange(len(x))
    center=x.mean(1)
    f=(center-pivot)@u/(u@u)
    w=c.ramp(f,-.35,.17)*c.ramp(f,1.25,.74)
    s=np.sin(np.arange(16)*np.pi/8)
    if kind<2:
        w*=c.ramp(z,1,4)*c.ramp(z,12,10.55)
        depth=gain*(.77-.41*s)+cover*(.5+.5*s)
    else:
        w*=c.ramp(z,1,3)*c.ramp(z,len(x)-3,len(x)-5)
        # Ease the superficial belly into the distal tendon earlier.
        # At low activation its last free ring met the short head on F.
        if kind==2 and gain<9.:w[-4]*=.46
        depth=gain*(.503+.297*s if kind==2 else .047+.081*s)
    d=w[:,None,None]*depth[None,:,None]*normal
    assert not d[:2].any() and not d[-3:].any()
    return d

def balance(x,y,t):
    n=len(x)
    w=c.ramp(np.arange(n),1,4)*c.ramp(np.arange(n),n-3,n-5)
    target=c.volume(x,t)
    spread=.5*(y-y[:,(-np.arange(16))%16])
    field=w[:,None,None]*spread
    lo,hi=-.5,.5
    assert c.volume(y+lo*field,t)<target<c.volume(y+hi*field,t)
    for _ in range(28):
        gain=(lo+hi)/2
        if c.volume(y+gain*field,t)<target:lo=gain
        else:hi=gain
    return y+gain*field,gain

def write(data,coords):
    data.foreach_set('co',(coords*.001).astype('f').ravel())

def author(sex):
    obj,paths,pivot,u,normal=surfaces(sex)
    assert 'humeral_patches' in obj and 'allocation' not in obj
    mesh=obj.data
    mesh.calc_loop_triangles()
    faces=np.array([f.vertices[:] for f in mesh.loop_triangles])
    x=c.points(mesh.vertices)
    y=c.points(mesh.shape_keys.key_blocks[c.KEY].data)
    change=np.zeros_like(x)
    gain=10. if sex=='M' else 8.
    for i,(name,(l,h)) in enumerate(paths.items()):
        assert name==(*c.FLEXORS,'BrachialisDeep')[i]
        tri=faces[(faces.min(1)>=l)&(faces.max(1)<h)]-l
        rest=x[l:h].reshape(-1,16,3)
        shift=layout(rest,i,pivot,u,normal,gain)
        change[l:h]=shift.reshape(-1,3)
        bent,k=balance(rest+shift,y[l:h].reshape(-1,16,3)+shift,tri)
        y[l:h]=bent.reshape(-1,3)
        print(sex,name,'rest ml before/after',c.volume(rest,tri)/1000,c.volume(rest+shift,tri)/1000,'active correction',k)
    for key in mesh.shape_keys.key_blocks:
        coords=c.points(key.data)
        moving=change.any(axis=1)
        coords[moving]+=change[moving]
        write(key.data,y if key.name==c.KEY else coords)
    write(mesh.vertices,c.points(mesh.shape_keys.key_blocks[0].data))
    mesh.update()
    obj['allocation']=gain
    # Fit both envelopes to a common centreline through the support rings.
    a,d,axis,front,_=c.frame(sex)
    sup=bpy.data.objects['Support'+sex]
    l,h=json.loads(bpy.data.objects['Drive.'+sex]['arm_paths'])['Support'][0][-2:]
    rings=c.points(sup.data.vertices[l:h]).reshape(15,64,3)-a
    center=rings.mean(1)
    levels=center@d/(d@d)
    for layer in ('Support','Skin'):
        outer=bpy.data.objects[layer+sex]
        base=c.points(outer.data.vertices)
        weight=np.array([sum(g.weight for g in v.groups if outer.vertex_groups[g.group].name=='ArmL') for v in outer.data.vertices])
        t=(base-a)@d/(d@d)
        offset=base-a-np.column_stack([np.interp(t,levels,col) for col in center.T])
        offset-=(offset@axis)[:,None]*axis
        radius=np.linalg.norm(offset,axis=1)
        frontness=offset@front/np.maximum(1.,radius)
        profile=c.ramp(t,.36,.55)*c.ramp(t,.955,.756)*c.ramp(frontness,-.25,.49)
        if layer=='Support':
            profile[:l]=profile[h:]=0.
            profile[l:h]*=np.tile(np.repeat([1.02,.875],32),15)
        else:
            profile*=c.ramp(weight,.45,.94)*c.ramp(radius,94.,66.)*.93
        key=outer.shape_key_add(name='FlexorBed',from_mix=False)
        key.value=1.
        write(key.data,base+profile[:,None]*gain*normal)
        shape=base+c.transfer(sex,layer,c.points(key.data),weight)
        write(outer.data.shape_keys.key_blocks[c.KEY].data,shape)
        print(sex,layer,'moved',np.count_nonzero(profile),'peak mm',profile.max()*gain)

if __name__=='__main__':
    dest=Path(sys.argv[-1]).resolve()
    assert dest.stem=='Adults' and not dest.exists()
    for sex in 'MF':author(sex)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
