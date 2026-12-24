"""One physically or visually readable observation per variant from its actual Blender rig."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from edit import token
from examine import manifest,extract
from audit import far_fields
from support import signed_volume
from sections import faces

def rgb(o):
    a=np.empty((len(o.data.vertices),4),dtype='f')
    o.data.color_attributes['H02.Color'].data.foreach_get('color',a.ravel())
    return a[:,:3]

def measure(actors,ring,s,e,tree,skin,color):
    g=skin[ring].astype(float)
    def item(k):
        return actors[k+'.'+s]
    def xyz(k):
        return extract(item(k)).astype(float)
    def volume(k):
        return signed_volume(xyz(k),faces(item(k)))
    o=xyz('Orbit')
    eye=item('Globe')
    head=np.array(eye.location)
    globe=xyz('Globe')
    vertices=globe[:-2].reshape(-1,192,3)[:68,0,0]
    red=rgb(eye)[:-2].reshape(-1,192,3)[:68,0,0]
    def diameter(value):
        i=np.flatnonzero(red>=value)[0]
        return 2*np.interp(value,red[i-1:i+1],vertices[i-1:i+1])
    _,cr=summarize(e,g,tree)
    eye0=g[0]
    mid=len(eye0)//2
    span=abs(eye0[0,0]-eye0[mid,0])
    edge=lambda j:eye0[j,2]-eye0[-j,2]
    t=(eye0[:mid+1,0]-eye0[0,0])/(eye0[mid,0]-eye0[0,0])
    def balance(side):
        base=lerp(eye0[0,2],eye0[mid,2],t)
        h=np.clip(side*(eye0[side*np.arange(mid+1),2]-base),0,None)
        return 100*np.trapezoid(h*t,t)/np.trapezoid(h,t)
    shader=eye.data.materials[0].node_tree.nodes['Principled BSDF']
    roots=xyz('Locks').reshape(-1,6,4,3)[:,0]
    lashes=xyz('Lashes').reshape(-1,8,5,3).mean(2)[:e['p']['lash'][-1]]
    observations=[
        abs(o[0,0]-o[56,0]),abs(head[0]),head[2],-head[1],norm(globe[-1]-globe[-2]),
        span,edge(64),np.rad2deg(np.arctan2(eye0[128,2]-eye0[0,2],span)),edge(18),edge(110),
        balance(1),balance(-1),sum(v['visible'] for v in cr),
        *(cr[i-20]['visible_mm'] for i in (20,50,80,65)),
        norm(g[LIP,64]-g[0,64]),norm(g[LIP,192]-g[0,192]),-g[LIP,0,1],-g[14,192,1],
        volume('UpperPlate'),volume('Pad'),-xyz('Lateral').reshape(19,8,3)[9,:,1].mean(),
        diameter(.18),diameter(.012),shader.inputs['Coat Weight'].default_value,
        xyz('Brow').reshape(-1,13,3)[:,6,2].max(),norm(roots[:,0]-roots[:,2]).mean(),
        norm(np.diff(lashes,axis=1)).sum(1).mean(),edge(64),color[ring[16,192],1]]
    assert len(observations)==32
    return {k:dec(v) if v is not None else None for k,v in zip(STUDY['controls'],observations)}

def run(out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for p in SUBJECTS:
        ref={}
        for label,cfg in variants():
            sc,actors=rig(p,cfg)
            key=token(manifest(sc))
            v=extract(actors['H02.Surface'])
            color=rgb(actors['H02.Surface'])
            _,ids,e=pair(p,cfg)
            assert np.array_equal(faces(actors['H02.Surface']),chart_faces(ids))
            tree,_=build_tree(v,ids)
            for i,(s,eye) in enumerate(e.items()):
                measures=measure(actors,ids[i],s,eye,tree,v,color)
                state=dict(fixed_area=digest(far_fields(v,ids)),fixed_rgb=digest(far_fields(color,ids)),
                           surface=digest(v[ids[i]]),skin_rgb=digest(color[ids[i]]),
                           side_objects=token({actor:digest(extract(o)) for actor,o in actors.items() if actor.endswith('.'+s)}))
                if label=='base':
                    ref[s]=state
                rows.append(dict(subject=p,case=label,side=s,rig=key,mesh=digest(v),
                                 **{x+'_same':int(state[x]==ref[s][x]) for x in state},**measures))
            if label in ('mix','one','E16-hi','E32-hi'):
                print('TARGETS',p,label,len(rows),flush=True)
                writecsv(out/'targets.csv',rows)
    summary=[]
    for p in SUBJECTS:
        for s in SIDES:
            selected={r['case']:r for r in rows if r['subject']==p and r['side']==s}
            for a in STUDY['controls']:
                lo,base,hi=(selected[k][a] for k in (a+'-lo','base',a+'-hi'))
                change=lo!=hi
                summary.append(dict(subject=p,side=s,axis=a,low=lo,neutral=base,high=hi,
                                    distinct_endpoints=int(change),fixed_outer_shape=int(all(x['fixed_area_same'] for x in selected.values()))))
    writecsv(out/'sensitivity.csv',summary)
    print('OBSERVATIONS',len(rows),'ENDPOINTS',len(summary),'distinct',sum(r['distinct_endpoints'] for r in summary))
    print('ATTRIBUTES',sum(1-r['fixed_rgb_same'] for r in rows),'changed at far samples')

if __name__=='__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]))
