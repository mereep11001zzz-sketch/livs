"""Compare the unsplit and split authoring files in memory; exclude only the new heads and the derived outer-layer driver."""
import bpy,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from contraction import points
if not __debug__:raise RuntimeError
allocation='--allocation' in sys.argv
def read(sex,old):
    rig=bpy.data.objects['Drive.'+sex]
    parts=json.loads(rig['arm_paths'])
    if not allocation and parts['Muscle'][-1][0]=='BrachialisDeep':
        x=parts['Muscle'].pop()
        assert x[:3]==['BrachialisDeep','L',0]
    data=[parts]
    data.append([(b.name,b.head_local[:],b.tail_local[:],b.parent.name if b.parent else None) for b in rig.data.bones])
    for name in ('Structure','Muscle','Support','Skin'):
        obj=bpy.data.objects[name+sex]
        mesh=obj.data
        keep=np.ones(len(mesh.vertices),bool)
        if name=='Muscle':
            if allocation:
                for lo,hi in [(3320,3560),(3560,3800),(3800,4040),(13028,13220)]:
                    keep[lo+32:hi-48]=False
            else:
                keep[3800:4040]=False
                keep[13028:]=False
        flags=[(v.index,sorted((obj.vertex_groups[g.group].name,g.weight) for g in v.groups)) for v in mesh.vertices if allocation or keep[v.index]]
        faces=[p.vertices[:] for p in mesh.polygons if allocation or keep[p.vertices[0]]]
        assert allocation or all(all(keep[j] for j in face) for face in faces)
        key=hashlib.sha256()
        key.update(repr(flags).encode())
        key.update(repr(faces).encode())
        for k in mesh.shape_keys.key_blocks:
            if allocation and k.name=='FlexorBed':
                assert not old and name in ('Support','Skin') and k.value==1.
                step=points(k.data)-points(mesh.vertices)
                where=np.flatnonzero(np.linalg.norm(step,axis=1))
                if name=='Support':
                    lo,hi=parts['Support'][0][-2:]
                    assert min(where)>=lo and max(where)<hi
                else:
                    assert all(any(obj.vertex_groups[g.group].name=='ArmL' and g.weight>.45 for g in mesh.vertices[int(j)].groups) for j in where)
                print('PASS',sex,name,'localized bed',len(where))
                continue
            if k.name=='BellyGrip' and name in ['Support','Skin']:continue
            key.update(k.name.encode())
            buf=np.empty(len(k.data)*3,'f')
            k.data.foreach_get('co',buf)
            key.update(buf.reshape(-1,3)[keep].tobytes())
        data.append(key.hexdigest())
    return data
before={s:read(s,True) for s in 'MF'}
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),load_ui=False,use_scripts=False)
for s in 'MF':
    after=read(s,False)
    for label,a,b in zip(['paths','bones','Structure','Muscle','Support','Skin'],before[s],after):
        assert a==b,(s,label)
        print('PASS',s,label,'retained',b if type(b)==str else len(b))
