"""Read back the two stored poses. Check F01 design centres and central coverage.
Usage in Blender 4.3.2: -b source.blend -P verify.py -- landmarks.json result.json
All objects are generated at the world origin with identity transforms.
"""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector
import numpy as np

files = list(map(Path,sys.argv[sys.argv.index('--')+1:]))
lm = json.loads(files[0].read_text(encoding='utf-8'))
scene = bpy.context.scene
if scene.get('person')!=lm['id'] or scene.get('version')!=lm['version']:
    raise ValueError('Person or revision does not match landmarks')


def read_coords(me, attribute):
    values = np.empty(len(me.vertices)*3,np.float32)
    me.vertices.foreach_get(attribute,values)
    return values.reshape(-1,3)


def controls(frame):
    joints = dict(lm['joints'])
    if frame==2:
        joints.update(lm['joints_A'])
    for k,v in joints.items():
        yield k,v
    for group in ('fingers' if frame==1 else 'fingers_A','toes'):
        for k,v in lm['extra'][group].items():
            for j,pt in enumerate(v):
                yield group+'.'+k+'.'+str(j),pt


def local_profiles(body):
    # Orthogonal probes at 1 mm intervals isolate visible ridges which
    # a single frontal outline cannot describe. No pass threshold is implied.
    def scan(axis, start, stop, origin, direction, component):
        data = []
        vec = Vector(direction)
        for u in range(start,stop+1):
            start_point = Vector(origin(u))*.001
            hit,point,normal,_ = body.ray_cast(start_point,vec,distance=.35)
            if not hit:
                raise RuntimeError(('Missing profile sample',axis,u))
            data.append(round(1000.*point[component],5))
        delta = np.diff(data)
        return dict(axis=axis, range_mm=[start,stop], step_mm=1, values_mm=data,
                    first_min=round(float(delta.min()),5), first_max=round(float(delta.max()),5),
                    second_max_abs=round(float(np.abs(np.diff(delta)).max()),5))
    return {
        'lid_to_cheek_R':scan('Y at X=35.02, Z=1570-u',0,17,
                              lambda i:(35.02,220,1570-i),(0,-1,0),1),
        'mandibular_turn_R':scan('X at Y=46.82, Z=u',1481,1502,
                                 lambda i:(180,46.82,i),(-1,0,0),0),
        'below_chin':scan('Z at X=0, Y=u+16.82',70,114,
                          lambda i:(0,i+16.82,1420),(0,0,1),2),
        'crown_R':scan('Z at X=u, Y=25.89',0,35,
                       lambda i:(i,25.89,1800),(0,0,-1),2),
    }


def test_centres(body,frame):
    checks = {}
    for name,p in controls(frame):
        a = Vector(p)*.001
        votes = 0
        for d in ((.87,.34,.18),(-.72,.13,.3),(.16,-.82,-.21),(.09,.25,.98),(.18,.22,-.92)):
            v = Vector(d).normalized()
            hit,q,n,_ = body.ray_cast(a,v,distance=4.)
            votes += int(hit and v.dot(n)>0.)
        found,q,_,_ = body.closest_point_on_mesh(a)
        if not found:
            raise RuntimeError(name)
        checks[name] = {'exits':votes, 'surface_mm':round(1000*(q-a).length,5)}
    return checks


def test_cloth(ob,skin,normal,mask):
    # Every selected body vertex is tested along its outward surface normal.
    # This samples designated covered zones only, not all seams or dynamics.
    hits,missing = [],[]
    for i in np.flatnonzero(mask):
        origin = Vector(skin[i])*.001
        hit,p,n,_ = ob.ray_cast(origin,Vector(normal[i]),distance=.018)
        if hit:
            hits.append(1000*(p-origin).length)
        else:
            missing.append(int(i))
    return dict(vertices=int(mask.sum()),missed=missing,hit_mm=[round(min(hits),5),round(max(hits),5)])


result = {'version':lm['version'],'person':lm['id'],'poses':[]}
ok = True
for frame in (1,2):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    obs = {key:scene.objects[key].evaluated_get(graph) for key in ('Body','Bra','Briefs')}
    if any(not np.allclose(np.array(ob.matrix_world),np.eye(4)) for ob in obs.values()):
        raise RuntimeError('Expected identity transforms')
    body = obs['Body']
    if frame==1:
        result['local_profiles'] = local_profiles(body)
    centres = test_centres(body,frame)
    outside = [k for k,v in centres.items() if v['exits']<3]
    skin = read_coords(body.data,'co')*1000.
    normal = read_coords(body.data,'normal')
    x,y,z = skin.T
    cover = {
        'Bra': test_cloth(obs['Bra'],skin,normal,(abs(x)<=85.)&(y>=75.)&(z>=1174.)&(z<=1274.)),
        'Briefs': test_cloth(obs['Briefs'],skin,normal,(abs(x)<=26.)&(z>=832.)&(z<=978.)),
    }
    passed = not outside and all(c['vertices']>0 and not c['missed'] for c in cover.values())
    ok &= passed
    result['poses'].append(dict(frame=frame,centres=centres,outside=outside,coverage=cover,passed=passed))
    print('F01 pose',frame,'centres',len(centres),'outside',outside,'coverage',cover)
if len(files)>1:
    with files[1].open('x',encoding='utf-8') as f:
        f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
if not ok:
    raise RuntimeError('Inspect interior proposal or garment coverage')
