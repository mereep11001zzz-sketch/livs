"""P2.55d -> paired anterior humeral origins. Bind coordinates in mm."""
import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import contraction as c
from heads import patch
import numpy as np
def reform(z,hum,deep,sex):
    j,low,high=SITE[deep]
    w,t=patch(j,low,high)
    cap=w[(-np.arange(16))%16]@hum
    x=z.copy()
    x[...,0,:,:]=cap
    # Sections follow the existing anterior compartment. Preserve the
    # last four sections, including the weighted elbow and ulnar footprint.
    fixed=z.shape[-3]-4
    begin=3.35 if deep else 5.10
    for i in range(1,fixed):
        a=begin+(11-(3 if deep else 0)-begin)*i/fixed
        k=int(a)
        row=z[...,k,:,:]*(1-a+k)+z[...,k+1,:,:]*(a-k)
        center=row.mean(-2,keepdims=True)
        if i<=3:row=center+[0.,.55,.78,.91][i]*(row-center)
        depth=(row-row[...,(-np.arange(16))%16,:])*.5
        row-=depth*(.15 if deep else (.35 if sex=='F' else .13))*min(1.,(fixed-i)/3.)
        x[...,i,:,:]=row
    p=w[(-np.arange(16))%16]@(hum-hum.reshape(*hum.shape[:-2],2,16,3).mean(-2).repeat(16,axis=-2))
    x[...,1,:,:]=cap+.15*p
    x[...,2,:,:]=.27*x[...,1,:,:]+.73*x[...,2,:,:]
    return x,(-t)%16

SITE=[(2,.015,.235),(3,.34,.55)]
def balance(rest,bent,t,sex):
    # Spare the origin collar, insertion and weighted elbow. Let axial
    # travel accumulate gradually, then solve for transverse expansion.
    ref=rest.reshape(-1,16,3)
    x=bent.reshape(-1,16,3)
    n=len(x)-4
    z=np.arange(len(x))
    x[:n]=ref[:n]+(x[:n]-ref[:n])*np.clip((z[:n]-1)/(n-2),0,1)[:,None,None]**(.8 if sex=="M" else .74)
    w=c.ramp(z,1,4)*c.ramp(z,n,n-2)
    spread=.5*(x-x[:,(-np.arange(16))%16])
    if sex=='F' and n==11:
        spread[:,9:]*=1.95
    f=w[:,None,None]*spread
    target=c.volume(ref,t)
    lo,hi=-.55,.55
    assert c.volume(x+lo*f,t)<target<c.volume(x+hi*f,t)
    for _ in range(30):
        g=(lo+hi)/2
        if c.volume(x+g*f,t)<target:lo=g
        else:hi=g
    x+=g*f
    print('gain',g,'rest ml',target*.001)

def compensate(x,t,deep,amount,mode):
    n=len(x)-4
    z=np.arange(len(x))
    gain=c.ramp(z,1,3)*c.ramp(z,n,n-3)
    # Maintain space by limiting the offset of the opposing fascia.
    spread=.5*(x-x[:,(-np.arange(16))%16])
    spread[:,(np.arange(16)<=8) if deep else (np.arange(16)>8)]*=mode
    field=spread*gain[:,None,None]
    vol=c.volume(x,t)
    lo,hi=-.35,.35
    for _ in range(28):
        a=(lo+hi)*.5
        if c.volume(x+a*field,t)<vol*(1.+amount):lo=a
        else:hi=a
    return field*a

def author(sex):
    arm=bpy.data.objects['Drive.'+sex]
    obj=bpy.data.objects['Muscle'+sex]
    bone=bpy.data.objects['Structure'+sex]
    paths=json.loads(arm['arm_paths'])
    assert 'ulnar_patches' in obj and 'humeral_patches' not in obj
    sub=[p[-2:] for p in [paths['Muscle'][3],paths['Muscle'][-1]]]
    u=paths['Structure'][0][3]+96
    old=obj.data
    total=len(old.vertices)
    old_keys=old.shape_keys.key_blocks
    bkeys=bone.data.shape_keys.key_blocks
    def convert(block):
        x=c.points(block.data)
        hum=c.points(bkeys.get(block.name,bkeys[0]).data[u:u+32])
        for deep,(lo,hi) in enumerate(sub):
            y,_=reform(x[lo:hi].reshape(-1,16,3),hum,deep,sex)
            x[lo:hi]=y.reshape(-1,3)
        return x
    points=convert(old_keys[0])
    faces=[p.vertices[:] for p in old.polygons if not any(min(p.vertices)>=lo and max(p.vertices)<lo+16 for lo,_ in sub)]
    records=[]
    for deep,(lo,hi) in enumerate(sub):
        w,t=patch(*SITE[deep])
        faces.extend((lo+((-t)%16)[:,::-1]).tolist())
        records.append(dict(name=['superficial','deep'][deep],begin=lo,source=u,anchors=w[(-np.arange(16))%16].tolist()))
    obj['humeral_patches']=json.dumps(records)
    mesh=bpy.data.meshes.new('Humeral.'+sex)
    mesh.from_pydata((points*.001).tolist(),[],faces)
    mesh.update()
    assert not mesh.validate()
    mesh.calc_loop_triangles()
    tri=np.array([p.vertices[:] for p in mesh.loop_triangles])
    for m in old.materials:mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
    # Retain every other path, weight, key and anatomical label.
    groups=[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
    labels=[d.value for d in old.attributes['Compartment'].data]
    indices=list(range(total))
    old_names=[g.name for g in obj.vertex_groups]
    obj.data=mesh
    if not obj.vertex_groups:
        for name in old_names:obj.vertex_groups.new(name=name)
    assert [g.name for g in obj.vertex_groups]==old_names
    layer=mesh.attributes.new('Compartment','INT','POINT')
    layer.data.foreach_set('value',np.array(labels,dtype='i')[indices])
    for i,j in enumerate(indices):
        for key,w in groups[j]:obj.vertex_groups[key].add([i],w,'REPLACE')
    for block in old_keys:
        assert not block.value and not block.vertex_group and not block.mute
        k=obj.shape_key_add(name=block.name,from_mix=False)
        k.slider_min=block.slider_min
        k.slider_max=block.slider_max
        k.interpolation=block.interpolation
        coords=convert(block)
        if block.name==c.KEY:
            for lo,hi in sub:
                t=tri[(tri.min(1)>=lo)&(tri.max(1)<hi)]-lo
                balance(points[lo:hi],coords[lo:hi],t,sex)
        if block.name in ('SlideReach','SlideCarry'):
            # Account for the difference between bind and flexed volumes.
            carry=block.name=='SlideCarry'
            rates=([.004,.013] if carry else [.006,.011]) if sex=='M' else ([.023,.031] if carry else [.016,.020])
            for deep,(lo,hi) in enumerate(sub):
                t=tri[(tri.min(1)>=lo)&(tri.max(1)<hi)]-lo
                x=points[lo:hi].reshape(-1,16,3)
                mode=.35 if sex=='M' else (.12 if deep else 3.6)
                coords[lo:hi]+=compensate(x,t,deep,rates[deep],mode).reshape(-1,3)
        k.data.foreach_set('co',(coords*.001).astype('f').ravel())
    assert not old.users
    bpy.data.meshes.remove(old)
    mesh.update()
    for layer in ('Skin','Support'):
        outer=bpy.data.objects[layer+sex]
        base=c.points(outer.data.vertices)
        weight=np.array([sum(g.weight for g in v.groups if outer.vertex_groups[g.group].name=='ArmL') for v in outer.data.vertices])
        shape=base+c.transfer(sex,layer,base,weight)
        outer.data.shape_keys.key_blocks[c.KEY].data.foreach_set('co',(shape*.001).astype('f').ravel())
    print(sex,'heads',sub,total,len(points),'keys',len(mesh.shape_keys.key_blocks))

if __name__=='__main__':
    dest=Path(sys.argv[-1]).resolve()
    assert dest.stem=='Adults' and not dest.exists()
    for sex in 'MF':author(sex)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
