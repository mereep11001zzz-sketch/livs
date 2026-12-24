"""Inspect a restrained medial contour. Hold all 50,111 pre-existing vertices and their colors."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from corner import *
from groom import assert_same

def reshape(sc,p):
    ob=sc.objects['H02.Surface']
    v=extract(ob)
    colors=rgb(ob)
    a,_,eyes=pair(p)
    n=len(a)
    h=np.linspace(0,1,VERTICAL+1)[None,1:-1]
    t=np.arange(1,STATIONS+1)[:,None]/STATIONS
    count=STATIONS*(VERTICAL-1)
    for j,(side,e) in enumerate(eyes.items()):
        region=slice(n+j*count,n+(j+1)*count)
        xyz=v[region].reshape(len(t),-1,3)
        # Keep front support measured radially. The distal edge bends out, and runs out at both roots.
        center=e['center']
        radius=norm(xyz.astype(float)-center)
        x=xyz[...,0].astype(float)
        z=xyz[...,2].astype(float)
        x+=e['s']*.52*np.sin(np.pi*h)**1.32*smooth(.44,1,t)*(.86+.42*h)
        y=center[1]-np.sqrt(radius**2-(x-center[0])**2-(z-center[2])**2)
        mask=t[:,0]>.44
        xyz[mask,:,0]=x[mask]
        xyz[mask,:,1]=y[mask]
        col=colors[region].reshape(len(t),-1,3)
        pink=smooth(.46,.95,abs(x-center[0])/e['radius'])
        white=np.array([.36,.265,.211])*(.77 if p=='M01' else 1.)*(1-pink[...,None]*np.array([.18,.36,.36]))
        # The neutral gaze is the only state represented here.
        col[:]=lerp(col,white,smooth(.56,.98,t+.05*h)[...,None])
    ob.data.vertices.foreach_set('co',v.ravel())
    ob.data.color_attributes['H02.Color'].data.foreach_set('color',np.ascontiguousarray(np.c_[colors,np.ones(len(v))],'f').ravel())
    ob.data.update()
    sc['rest_digest']=digest(v)
    sc['distal']='Rounded, neutral pose only'
    bpy.context.view_layer.update()

def open_static(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert not sc['motion'] and sc['chart']=='H02.medial.v1'
    bpy.context.view_layer.update()
    return sc

def run(root,out,render,src=None):
    out.mkdir(exist_ok=True,parents=True)
    sections={}
    rows=[]
    registered=[]
    limits=[]
    for p in SUBJECTS:
        prior=load_source((root/'focus'/(p+'-base.blend')).resolve())
        orig=manifest(prior)
        initial=triangulated(prior.objects['H02.Surface'])
        sc=open_static(root/'corner'/(p+'-corner.blend'))
        hold=manifest(sc)
        ob=sc.objects['H02.Surface']
        v=extract(ob)
        colors=rgb(ob)
        ids=triangulated(ob)
        dest=(src or out)/(p+'-edge.blend')
        if not dest.exists():
            assert src is None
            reshape(sc,p)
            bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)
        sc=open_static(dest)
        ob=sc.objects['H02.Surface']
        assert sc.get('distal') and np.array_equal(ids,triangulated(ob))
        vals=extract(ob)
        paint=rgb(ob)
        n=len(pair(p)[0])
        assert np.array_equal(v[:n],vals[:n]) and np.array_equal(colors[:n],paint[:n])
        m=read(sc,orig,initial,rows,sections)
        limits.append(dict(subject=p,unchanged=assert_same(hold,m,{'H02.Surface'}),vertices=n,
                           max_old=dec(norm(v[:n]-vals[:n]).max()),rgb_old=dec(abs(colors[:n]-paint[:n]).max()),
                           distal_moved=int(np.count_nonzero(norm(v[n:]-vals[n:]))),
                           max_new=dec(norm(v[n:]-vals[n:]).max())))
        print('EDGE',limits[-1],flush=True)
        assert all(row['geometry_ok'] for row in rows)
        registered.extend(landmarks(sc))
        writejson(out/(p+'-edge-manifest.json'),m)
        writejson(out/'sections.json',sections)
        writecsv(out/'edges.csv',rows)
        writecsv(out/'held.csv',limits)
        writecsv(out/'registration.csv',registered)
        if render:
            for k in ('detail','front','oblique'):
                capture(sc,out/(p+'-edge-'+k+'.png'),k,(840,400),16)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(Path(args[0]),Path(args[1]),'render' in args,Path(args[3]) if len(args)>3 else None)
