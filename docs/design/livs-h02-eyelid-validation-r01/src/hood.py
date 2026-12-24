"""Corroborate fold-anchor occlusion with actual outer-surface relief in the visible profile."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from examine import manifest,extract
from audit import crease,far_fields
from attachments import inside
from sections import mesh_data
from edit import token
from targets import rgb

TRANSITION=(.12,.50)

def dip(rows,tree):
    for r in rows:
        x=r['x']
        zs=np.arange(r['z_margin']+.30,r['z_fold']+2.0001,.05)
        depth=np.array([-tree.ray_cast((x,-100.,z),(0.,1.,0.))[0][1] for z in zs])
        valleys=(depth[:-20]+depth[20:])*.5-depth[10:-10]
        n=int(np.argmax(valleys))
        yield {**r,'outer_dip_mm':dec(valleys[n]),'at_z':dec(zs[10+n])}

def records(sc,cfg):
    v=extract(sc.objects['H02.Surface'])
    _,ids,eyes=pair(sc['subject'],cfg,hood=json.loads(sc.get('hood_profile','null')))
    t,faces=build_tree(v,ids)
    contact0=contact(v,ids,eyes,False,t,faces)
    q=surface(v,ids)
    m=manifest(sc)
    attrs=rgb(sc.objects['H02.Surface'])
    locked=token([m['graphs'],{k:v for k,v in m['objects'].items()
              if v['type']!='MESH' or k.startswith(('Brow.','Locks.','Globe.','Orbit.','Lateral.','Medial.'))},
              digest(far_fields(v,ids)),digest(far_fields(attrs,ids)),digest(v[ids[:,:6]])])
    return v,ids,t,{**contact0,**q,'scope':locked,'geometry':digest(v)}

def run(sources,out,render=False):
    out.mkdir(exist_ok=True,parents=True)
    scans=[]
    scores=[]
    for p in SUBJECTS:
        controls={}
        for rec in ('base','mono','partial','taper'):
            cfg='partial' if rec=='taper' else rec
            if rec=='taper':
                fname=out/(p+'-partial.blend')
                if not fname.is_file():
                    rig(p,'partial',hood=TRANSITION)
                    v,ix,e=pair(p,cfg,hood=TRANSITION)
                    status=contact(v,ix,e,False)
                    print('HOOD',p,TRANSITION,status,flush=True)
                    assert status['valid_contact']
                    bpy.ops.wm.save_as_mainfile(filepath=str(fname),compress=True)
                sc=load_source(fname)
                assert tuple(json.loads(sc['hood_profile']))==TRANSITION
                writejson(out/(p+'-manifest.json'),manifest(sc))
            else:
                sc=load_source(sources/(p+'-'+rec+'.blend'))
            v,ix,tree,res=records(sc,cfg)
            assert res['valid_contact'] and not res['zero_tri']
            if rec=='partial':
                controls['scope']=res['scope']
            if rec=='taper':
                assert res['scope']==controls['scope']
            for ring,s in zip(ix,SIDES):
                curve=list(dip(crease(v[ring],tree),tree))
                count=sum(k['visible'] for k in curve)
                transitions=sum(a['visible']!=b['visible'] for a,b in zip(curve,curve[1:]))
                low=np.array([a['outer_dip_mm'] for a in curve[:31]])
                triple=''.join(str(curve[j]['visible']) for j in (0,30,60))
                scores.append(dict(person=p,case=rec,side=s,visible=count,pattern=triple,transitions=transitions,
                    median_dip=dec(np.median(low)),max_dip=dec(np.max(low)),**res))
                if rec=='taper':
                    assert triple=='001' and transitions==1
                scans.extend([dict(person=p,case=rec,side=s,**a) for a in curve])
                print('RELIEF',p,rec,s,count,transitions,triple,dec(np.median(low)),dec(np.max(low)),flush=True)
            writecsv(out/'relief.csv',scores)
            writecsv(out/'scan.csv',scans)
            if rec=='taper' and render:
                for camera in ('front','detail','slope','oblique'):
                    capture(sc,out/(p+'-taper-'+camera+'.png'),camera,(840,400),16)
    print('PEAK_RSS_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(Path(args[0]).resolve(),Path(args[1]).resolve(),'render' in args)
