"""BF1 and BF2. Validate the active key, attachments and independence, then null the driver in memory."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import contraction as c
if not __debug__:raise RuntimeError('assertions required')

def inspect(sex):
    arm=bpy.data.objects['Drive.'+sex]
    obj=bpy.data.objects['Muscle'+sex]
    obj.data.calc_loop_triangles()
    tri=np.array([f.vertices[:] for f in obj.data.loop_triangles])
    rest=c.points(obj.data.vertices)
    key=obj.data.shape_keys.key_blocks[c.KEY]
    assert not key.value
    driven=c.points(key.data)
    other=np.ones(len(rest),bool)
    paths=c.frame(sex)[-1]
    if 'ulnar_patches' in obj:
        paths['BrachialisDeep']=json.loads(arm['arm_paths'])['Muscle'][-1][-2:]
        bone=bpy.data.objects['Structure'+sex]
        for record in json.loads(obj['ulnar_patches'])+json.loads(obj.get('humeral_patches','[]')):
            i,j=record['source'],record['begin']
            w=np.array(record['anchors'])
            assert w.min()>=0 and np.allclose(w.sum(1),1.)
            errors=[]
            for k in obj.data.shape_keys.key_blocks:
                b=bone.data.shape_keys.key_blocks.get(k.name,bone.data.shape_keys.key_blocks[0])
                errors.append(np.linalg.norm(c.points(k.data[j:j+16])-w@c.points(b.data[i:i+32]),axis=1).max())
            assert max(errors)<.0002
            print(sex,record['name'],'ulna' if j in (4040-16,13220-16) else 'humerus',len(errors),'keys, peak mm',max(errors))
    for name,(lo,hi) in paths.items():
        other[lo:hi]=False
        t=tri[(tri.min(1)>=lo)&(tri.max(1)<hi)]-lo
        assert len(t)==(380 if name=="BrachialisDeep" else 476)
        x,y=[v[lo:hi].reshape(-1,16,3) for v in (rest,driven)]
        fixed=[0,1,14] if name=='Brachialis' and 'deep_slide' in obj else [0,1,12,13,14]
        if name=="BrachialisDeep":fixed=[0,11]
        assert np.array_equal(x[fixed],y[fixed])
        def length(a,i,j):return np.linalg.norm(a[i].mean(0)-a[j].mean(0))
        assert all(np.isfinite(y.ravel()))
        mid=length(y,4,8)/length(x,4,8)
        dist=length(y,9,11)/length(x,9,11)
        if name.startswith('Biceps'):assert mid<.98 and mid<dist
        volume=c.volume(y,t)/c.volume(x,t)
        assert abs(volume-1.)<1.e-5
        print(sex,name,'volume ratio %.8f, middle %.5f, distal %.5f'%(volume,mid,dist))
    assert np.array_equal(rest[other],driven[other])
    for layer in ('Support','Skin'):
        o=bpy.data.objects[layer+sex]
        v=c.points(o.data.vertices)
        target=c.points(o.data.shape_keys.key_blocks[c.KEY].data)
        act=np.array([sum(g.weight for g in p.groups if o.vertex_groups[g.group].name=='ArmL') for p in o.data.vertices])
        bed=o.data.shape_keys.key_blocks.get('FlexorBed')
        basis=c.points(bed.data) if bed else v
        delta=c.transfer(sex,layer,basis,act)
        assert np.linalg.norm(target-v-delta,axis=1).max()<.00025
        mask=np.linalg.norm(delta,axis=1)>.001
        if layer=='Skin':assert np.all(act[mask]>.52)
        assert (v[mask,0]>0).all()
        print(sex,layer,mask.sum(),'peak mm',np.linalg.norm(delta,axis=1).max())
        key.data.foreach_set('co',(rest*.001).astype('f').ravel())
        assert not c.transfer(sex,layer,basis,act).any()
        key.data.foreach_set('co',(driven*.001).astype('f').ravel())
        assert np.array_equal(c.points(key.data),driven)
    assert all(c.KEY not in bpy.data.objects[name+sex].data.shape_keys.key_blocks for name in ['Structure'])
    print(sex,'PASS driver off zero residual, arm ownership, endpoints, preview and volume')
for sex in 'MF':inspect(sex)
