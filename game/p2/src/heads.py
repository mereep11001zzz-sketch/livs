"""From P2.54b. Re-author both adult left brachialis heads, in situ.
Coordinates and morphs are evaluated independently on each adult.
"""
import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import contraction as c
import numpy as np
def patch(first,lo,hi):
    # Clip the six ulnar faces between two iso-longitudinal lines.
    eye=np.eye(32)
    points=[]; faces=[]
    def add(p):
        points.append(p)
    def end(j,t):return (1-t)*eye[j]+t*eye[16+j]
    def diag(j,t):return (1-t)*eye[j]+t*eye[17+j]
    add(end(first+3,(hi+lo)/2))
    for j in range(first+2,first-1,-1):
        add(end(j+1,hi));add(diag(j,hi))
    add(end(first,hi))
    add(end(first,(hi+lo)/2))
    for j in range(first,first+3):
        add(end(j,lo));add(diag(j,lo))
    add(end(first+3,lo))
    for i in range(1,7):
        a,b,c,d=i,i+1,16-(i+1),16-i
        if i==1:faces.extend([(0,a,b),(0,b,c),(0,c,d)])
        elif i==6:faces.extend([(a,b,8),(a,8,d),(8,c,d)])
        else:faces.extend([(a,b,c),(a,c,d)])
    return np.array(points),np.array(faces)

def section(deep):
    m=np.eye(16)
    ring=[]
    for i in range(16):
        j=min(i,16-i)
        t=(.434 if i<=8 else .012) if deep else (.992 if i<=8 else .481)
        if j in (0,8):
            k=abs(j-1)
            t=.23 if deep else .73
            p=.08*m[j]+.92*(t*m[k]+(1-t)*m[-k])
        else:
            p=t*m[j]+(1-t)*m[-j]
        ring.append(p)
    return np.array(ring)

def form(q,ul,deep,first=4):
    # q is the original longitudinal guide. Zero-based ring 3 starts the shorter head.
    start=3 if deep else 0
    p=section(deep)@q[...,start:14,:,:]
    if not deep:
        p[...,0:2,:,:]=q[...,0:2,:,:]
        p[...,2,:,:]=.36*p[...,2,:,:]+.64*q[...,2,:,:]
    taper=np.array([1.,.9,.75,.5])
    c=p[...,-4:,:,:].mean(-2,keepdims=True)
    p[...,-4:,:,:]=c+(p[...,-4:,:,:]-c)*taper[:,None,None]
    push=(q[...,11:14,4,:]-q[...,11:14,12,:])
    p[...,-3:,:,:]+=push[...,None,:]*np.array([.04,.09,.41])[:,None,None]*(-1. if deep else 1.)
    if deep:
        c=p[...,0:2,:,:].mean(axis=-2,keepdims=True)
        p[...,0:2,:,:]=c+(p[...,0:2,:,:]-c)*np.array([.23,.74])[:,None,None]
    mat,end=patch(first,*( (.08,.43) if deep else (.61,.94) ))
    return np.concatenate([p,(mat@ul)[...,None,:,:]],axis=-3),end

def surface(n,end):
    tris=[]
    for i in range(n-1):
        for k in range(16):
            j=i*16+k
            a=i*16+(k+1)%16
            tris.extend([(a+16,j+16,j),(a,a+16,j)])
    # Cap with a strip returning across the paired side.
    tris.append((0,1,15))
    for i in range(1,7):tris.extend([(i,i+1,15-i),(i,15-i,16-i)])
    tris.append((7,8,9))
    return np.vstack([np.array(tris[:32*(n-1)]),np.array(tris[32*(n-1):])[:,::-1],end+16*(n-1)])

def recover(points,active,lo,hi,deep,adjust=0.):
    # Maintain independent closed volumes. The proximal collar of the
    # deep head has its own fixed origin, three sections below the other.
    x=points[lo:hi].reshape(-1,16,3)*1000.
    y=active[lo:hi].reshape(-1,16,3)*1000.
    if deep and not adjust:
        y[0]=x[0]
        y[1]=.52*x[1]+.48*y[1]
        y[2]=.15*x[2]+.85*y[2]
    _,cap=patch(4,*( (.08,.43) if deep else (.61,.94) ))
    tri=surface(len(x),cap)[:,::-1]
    z=np.arange(len(x))
    mask=c.ramp(z,1 if deep else 2,3 if deep else 5)*c.ramp(z,len(x)-3,len(x)-5)
    # Scale the depth of opposing sheet pairs around their own midline.
    field=.5*(y-y[:,(-np.arange(16))%16])*mask[:,None,None]
    if adjust:
        # The opposing fasciae are very close near rings 9 and 10.
        # Bias growth toward the free side, keeping the interface separate.
        side=np.arange(16)<=8
        field[:,side if deep else ~side]*=.16
        adjust*=.90
    target=c.volume(x,tri)*(1.+adjust)
    a,b=-.35,.35
    assert c.volume(y+a*field,tri)<target<c.volume(y+b*field,tri)
    for i in range(32):
        g=(a+b)*.5
        if c.volume(y+g*field,tri)<target:a=g
        else:b=g
    y+=g*field
    print('balance',lo,g,c.volume(y,tri)/target)
    active[lo:hi]=y.reshape(-1,3)*.001

def author(sex):
    arm=bpy.data.objects['Drive.'+sex]
    obj=bpy.data.objects['Muscle'+sex]
    bone=bpy.data.objects['Structure'+sex]
    paths=json.loads(arm['arm_paths'])
    assert len(paths['Muscle'])==22 and obj['deep_slide']=='P2.54'
    start,end=paths['Muscle'][3][-2:]
    u=paths['Structure'][1][3]+32
    old=obj.data
    total=len(old.vertices)
    assert end-start==240 and not old.shape_keys.animation_data
    old_keys=old.shape_keys.key_blocks
    ulna_keys=bone.data.shape_keys.key_blocks
    def convert(block):
        original=c.points(block.data)
        ul=c.points(ulna_keys.get(block.name,ulna_keys[0]).data)[u:u+32]
        x=original[start:end].reshape(15,16,3)
        a,_=form(x,ul,False)
        d,_=form(x,ul,True)
        original[start:end]=a.reshape(-1,3)
        return np.vstack([original,d.reshape(-1,3)])*.001
    points=convert(old_keys[0])
    faces=[p.vertices[:] for p in old.polygons if not start<=p.vertices[0]<end]
    for deep,lo,n in [(False,start,15),(True,total,12)]:
        _,cap=patch(4,*( (.08,.43) if deep else (.61,.94) ))
        faces.extend((lo+surface(n,cap)[:,::-1]).tolist())
    mesh=bpy.data.meshes.new('Flexor.'+sex)
    mesh.from_pydata(points.tolist(),[],faces)
    mesh.update()
    assert not mesh.validate()
    for m in old.materials:mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
    # Retain every other path, weight, key and anatomical label.
    groups=[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
    labels=[d.value for d in old.attributes['Compartment'].data]
    indices=list(range(total))+list(range(start+48,end))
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
            recover(points,coords,start,end,False)
            recover(points,coords,total,len(points),True)
        elif sex=='F' and block.name in ('SlideReach','SlideCarry'):
            # The motion field loses volume as the elbow bends, even
            # with the isolated contraction key neutral in volume.
            carry=block.name=='SlideCarry'
            recover(points,coords,start,end,False,.023 if carry else .016)
            recover(points,coords,total,len(points),True,.039 if carry else .027)
        k.data.foreach_set('co',coords.astype('f').ravel())
    assert not old.users
    bpy.data.meshes.remove(old)
    paths['Muscle'].append(['BrachialisDeep','L',0,total,len(points)])
    arm['arm_paths']=json.dumps(paths)
    obj['SectionPaths']=json.dumps(paths['Muscle'])
    obj['brachialis_heads']='Brachialis L = superficial, BrachialisDeep L = deep'
    obj['ulnar_patches']=json.dumps([dict(name=name,begin=i,anchors=patch(4,l,h)[0].tolist(),source=u)
        for name,i,l,h in [('superficial',end-16,.61,.94),('deep',len(points)-16,.08,.43)]])
    mesh.update()
    for layer in ('Skin','Support'):
        outer=bpy.data.objects[layer+sex]
        base=c.points(outer.data.vertices)
        weight=np.array([sum(g.weight for g in v.groups if outer.vertex_groups[g.group].name=='ArmL') for v in outer.data.vertices])
        shape=base+c.transfer(sex,layer,base,weight)
        outer.data.shape_keys.key_blocks[c.KEY].data.foreach_set('co',(shape*.001).astype('f').ravel())
    print(sex,'heads',start,end,total,len(points),'keys',len(mesh.shape_keys.key_blocks))

if __name__=='__main__':
    dest=Path(sys.argv[-1]).resolve()
    assert dest.stem=='Adults' and not dest.exists()
    for sex in 'MF':author(sex)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
