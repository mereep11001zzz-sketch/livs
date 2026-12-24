"""Time and evaluated points for the self-contained keyable edit originals."""
from support import *
from finish import lashes,brow
from mathutils.bvhtree import BVHTree

TIME=json.loads((ROOT/'inputs/timeline.json').read_text())

def path(person):
    keys=[(float(t),0.,float(y)*TIME[person]['gain'],float(p)) for t,y,p in TIME['track']]
    k=TIME['lid_steps']
    for ev in ('blink1','blink2'):
        a,b,c,d=TIME[person][ev]
        for j in range(k+1):
            s=j/k
            clock=s*.66+.34*np.arccos(1-2*s)/np.pi
            keys.append((lerp(a,b,clock),s,0.,0.))
            keys.append((lerp(d,c,clock),s,0.,0.))
    return sorted(keys)

def state(person,t):
    a=np.array(path(person))
    return tuple(np.interp(t,a[:,0],col) for col in a.T[1:])

def morphname(blink,pitch):
    if blink:
        return 'Blink.%02d'%round(blink*TIME['lid_steps'])
    if pitch:
        return 'Track.%+03d'%pitch
    return 'Basis'

def changes(person,recipe,blink,pitch,n=FINE):
    v,ix,eyes=pair(person,recipe,n,blink,pitch)
    values={'H02.Surface':v}
    tree=BVHTree.FromPolygons(v.tolist(),chart_faces(ix).tolist())
    for index,(side,e) in zip(ix,eyes.items()):
        G=v[index]
        pad,locks=brow(e,tree)
        values['Brow.'+side]=pad[0]
        values['Locks.'+side]=locks[0]
        values['Lashes.'+side]=lashes(e,G)[0]
        for name,(pts,fs) in layers(e,G).items():
            if name!='Orbit':
                values[name+'.'+side]=pts
    return values

def set_linear(data):
    for c in data.animation_data.action.fcurves:
        for pt in c.keyframe_points:
            pt.interpolation='LINEAR'

def bind(sc,person,recipe,actors,n=FINE):
    sc.frame_start=1
    sc.frame_end=TIME['frames']
    sc.render.fps=TIME['fps']
    route=path(person)
    keys=dict((morphname(b,p),(b,p)) for t,b,y,p in route if b or p)
    for name,actor in actors.items():
        if not name.startswith(('Orbit.','Globe.')):
            actor.shape_key_add(name='Basis')
    for key,(b,p) in keys.items():
        for name,v in changes(person,recipe,b,p,n).items():
            actor=actors[name]
            if len(v)!=len(actor.data.vertices):
                raise ValueError('unstable point count '+name)
            block=actor.shape_key_add(name=key,from_mix=False)
            block.data.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
    for name,actor in actors.items():
        if name.startswith('Globe.'):
            for frame,_,y,p in route:
                actor.rotation_euler=np.deg2rad([-p,0.,y])
                actor.keyframe_insert('rotation_euler',frame=frame)
            set_linear(actor)
        elif actor.data.shape_keys is not None:
            keyset=actor.data.shape_keys
            for k in list(keyset.key_blocks)[1:]:
                for frame,b,_,p in route:
                    k.value=float(k.name==morphname(b,p))
                    k.keyframe_insert('value',frame=frame)
            set_linear(keyset)
    for f,s in [(1,'Neutral'),(14,'Blink closed'),(25,'Released'),(37,'Up & right'),(52,'Front'),(63,'Down & left'),(82,'Blink II'),(96,'Restored')]:
        sc.timeline_markers.new(s,frame=f)
    sc.frame_set(1)
