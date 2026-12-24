"""Two successive isolated changes. Six hair objects, then four carriers. Save into a separate path."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from look import colorize
from examine import manifest,extract
from edit import token
from finish import brow,lashes
from mathutils.bvhtree import BVHTree
from registration import landmarks

SPEC=json.loads((ROOT/'inputs/groom.json').read_text())
HAIR={prefix+'.'+s for s in SIDES for prefix in SPEC['scope']}

CARRIERS={prefix+'.'+s for prefix in ('Lift','Pad') for s in SIDES}

def assert_same(before,after,allowed=HAIR):
    def core(m):
        return token({**m,'objects':{k:v for k,v in m['objects'].items() if k not in allowed},
                      'graphs':{k:v for k,v in m['graphs'].items() if k not in allowed}})
    assert core(before)==core(after)
    changed={k for k,v in before['objects'].items() if token(v)!=token(after['objects'][k])}
    assert changed==allowed,changed
    return core(after)

def pigment(actors,p):
    model=STUDY[p]
    style=SPEC[p]
    h,t=np.meshgrid(np.linspace(-1,1,13),np.linspace(0,1,91))
    fade=np.maximum(smooth(.62,1,abs(h)),smooth(style['root_fade'],0,t))
    shade=.045+.21*fade+.052*smooth(.1,.87,h)
    col=lerp(np.array(model['hair'])*.70,np.array(model['skin'])*.64,shade[...,None])
    for s in SIDES:
        colorize(actors['Brow.'+s],col.reshape(-1,3),'brow')
        rng=np.random.default_rng(model['seed']+17*SIDES[s])
        brow_count=len(actors['Locks.'+s].data.vertices)//24
        tint=rng.uniform(.64,2.10,(brow_count,1))*np.array(model['hair'])
        colorize(actors['Locks.'+s],np.repeat(tint,24,0),'brow')
        count=model['lash'][-1]
        bands=np.vstack([np.tile([.014,.006,.004],(count,1)),np.tile([.105,.043,.025],(int(.55*count),1))])
        colorize(actors['Lashes.'+s],np.repeat(bands,40,0),'lash')

def finish(sc,carriers=False):
    p=sc['subject']
    rec=json.loads(sc['input'])
    sc.frame_set(1)
    before=manifest(sc)
    allowed=CARRIERS if carriers else HAIR
    actors={tag:sc.objects[tag] for tag in allowed}
    for key in sc.objects['H02.Surface'].data.shape_keys.key_blocks:
        b=int(key.name.split('.')[1])/TIME['lid_steps'] if key.name.startswith('Blink.') else 0.
        pitch=int(key.name.split('.')[1]) if key.name.startswith('Track.') else 0.
        pts,ids,eyes=pair(p,rec,blink=b,pitch=pitch)
        target=np.empty(pts.size,dtype='f')
        key.data.foreach_get('co',target)
        assert digest(pts)==digest(target)
        if not carriers:
            tree=BVHTree.FromPolygons(pts.tolist(),chart_faces(ids).tolist())
        for ix,(side,e) in zip(ids,eyes.items()):
            if carriers:
                proxies=layers(e,pts[ix],anterior=True)
                objects=[(tag,proxies[tag]) for tag in ('Lift','Pad')]
            else:
                a,c=brow(e,tree,SPEC[p])
                f=lashes(e,pts[ix],SPEC[p])
                objects=zip(SPEC['scope'],(a,c,f))
            for tag,(coords,faces) in objects:
                obj=actors[tag+'.'+side]
                assert len(coords)==len(obj.data.vertices) and len(faces)==len(obj.data.polygons)
                v=np.ascontiguousarray(coords,dtype='f').ravel()
                if key.name=='Basis':
                    obj.data.vertices.foreach_set('co',v)
                obj.data.shape_keys.key_blocks[key.name].data.foreach_set('co',v)
                obj.data.update()
    if not carriers:
        pigment(actors,p)
        sc['groom']=SPEC['name']
        bpy.data.texts.new('H02.groom.json').write(json.dumps(SPEC,indent=2))
    else:
        sc['bearing']='anterior to orbital edge, attached to plate mid-surface'
    bpy.context.view_layer.update()
    return assert_same(before,manifest(sc),allowed)

def produce(src,out,preview=False):
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for p in SUBJECTS:
        for tag in (['base'] if preview else ['base','mono']):
            name=p+'-'+tag
            sc=load_source(src/(name+'.blend'))
            t=time.perf_counter()
            key=finish(sc)
            print('GROOM',name,key,dec(time.perf_counter()-t),flush=True)
            if preview:
                for camera in ('front','detail'):
                    capture(sc,out/(name+'-'+camera+'.png'),camera,(720,342),10)
                continue
            intermediate=manifest(sc)
            writejson(out/(name+'-groom-only.json'),intermediate)
            key2=finish(sc,carriers=True)
            print('CARRIER',name,key2,dec(time.perf_counter()-t),flush=True)
            save=out/(name+'.blend')
            if save.exists():
                raise FileExistsError(save)
            bpy.ops.wm.save_as_mainfile(filepath=str(save),compress=True)
            sc=load_source(save)
            actual=manifest(sc)
            baseline=json.loads((ROOT/'data/scene'/(name+'-manifest.json')).read_text())
            assert assert_same(baseline,intermediate)==key
            assert assert_same(intermediate,actual,CARRIERS)==key2
            print('CHECK',name,assert_same(baseline,actual,CARRIERS|HAIR),flush=True)
            writejson(out/(name+'-manifest.json'),actual)
            if tag=='base':
                rows.extend(landmarks(sc))
                writecsv(out/'registration.csv',rows)
    if rows:
        for p in SUBJECTS:
            part=[r for r in rows if r['subject']==p and r['kind']=='compare']
            print('REGISTER',p,sum(r['inside'] for r in part),len(part),[(r['side'],r['delta_px']) for r in part if r['landmark']=='browPeak'])

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    produce(Path(args[0]).resolve(),Path(args[1]).resolve(),'preview' in args)
