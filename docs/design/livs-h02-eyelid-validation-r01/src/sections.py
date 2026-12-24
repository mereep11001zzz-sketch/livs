"""Signed planes and L2 attachment audit on actual evaluated .blend meshes."""
from pathlib import Path
import sys,gzip,json,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import load_source
from support import SWATCH,signed_volume
from examine import *
from mathutils.bvhtree import BVHTree

def faces(ob):
    mesh=ob.data
    n=len(mesh.polygons)
    ar=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',ar)
    if len(ar)==4*n:
        return ar.reshape(-1,4)
    assert ob.name.startswith('Globe.')
    mesh.calc_loop_triangles()
    tris=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',tris)
    return tris.reshape(-1,3)

def mesh_data(ob):
    pts=extract(ob).astype(float)
    p=np.array(ob.matrix_world)
    return (pts@p[:3,:3].T+p[:3,3]),faces(ob)

def triangles(f):
    return f if f.shape[-1]==3 else np.vstack((f[:,[0,1,2]],f[:,[0,2,3]]))

def cut(pts,fs,axis,plane):
    # Fixed quad diagonal for diagnostic lines. The saved face loops are read, not regenerated.
    f=triangles(fs)
    side=pts[:,axis]>=plane
    s=side[f]
    on=f[np.logical_and(s.any(1),~s.all(1))]
    if not len(on):
        return []
    adj=np.roll(on,-1,1)
    mask=side[on]!=side[adj]
    a,b=pts[on[mask]],pts[adj[mask]]
    t=((plane-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None]
    q=(a+(b-a)*t).reshape(-1,2,3)
    if axis==0:
        uv=q[:,:,[1,2]]*[-1,1]
    else:
        uv=q[:,:,[0,1]]*[1,-1]
    return uv.round(6).tolist()

def read(sc,folder,rows,report):
    person=sc['subject']
    recipe=json.loads(sc['input'])
    tag_case='taper' if Path(bpy.data.filepath).stem==person+'-taper' else recipe
    bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
    _,ids,eyes=pair(person,recipe)
    times=[1,12,14,37,63] if sc['motion'] else [1]
    records={}
    for frame in times:
        sc.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        skin,sfaces=mesh_data(sc.objects['H02.Surface'].evaluated_get(dg))
        assert np.array_equal(sfaces,chart_faces(ids))
        tree=BVHTree.FromPolygons(skin.tolist(),sfaces.tolist())
        geo={'Skin':(skin,sfaces)}
        for side,ix in zip(SIDES,ids):
            eye=eyes[side]
            g=skin[ix]
            sphere=sc.objects['Globe.'+side].evaluated_get(dg)
            ctr=np.array(sphere.matrix_world.translation)
            V,K=mesh_data(sphere)
            globe_error=float(np.max(abs(norm(V-ctr)-eye['radius'])))
            assert globe_error<.001
            geo['Globe.'+side]=(V,K)
            components={tag:mesh_data(sc.objects[tag+'.'+side].evaluated_get(dg)) for tag in SWATCH}
            for tag,(v,f) in components.items():
                geo[tag+'.'+side]=(v,f)
                proxy=BVHTree.FromPolygons(v.tolist(),f.tolist())
                gap=proxy.find_nearest(ctr)[-1]-eye['radius']
                overlap=len(tree.overlap(proxy))
                js=proxy.overlap(proxy)
                pairs=sum(1 for i,j in js if i<j and set(f[i]).isdisjoint(f[j]))
                volume=None
                tmin=tmax=None
                base_dist=tip_dist=None
                if tag in ('UpperPlate','LowerPlate','Pad'):
                    volume=dec(signed_volume(v,f))
                    h=len(v)//2
                    delta=norm(v[:h]-v[h:])
                    tmin,tmax=dec(delta.min()),dec(delta.max())
                if tag in ('Medial','Lateral'):
                    dock=0 if tag=='Medial' else FINE//2
                    origin=0 if tag=='Lateral' else 56
                    base_dist=dec(norm(v[:8].mean(0)-g[2,dock]))
                    tip_dist=dec(norm(v[-8:].mean(0)-components['Orbit'][0][origin]))
                rows.append(dict(subject=person,case=tag_case,frame=frame,side=side,proxy=tag,
                                 min_gap_mm=dec(gap),globe_radial_error_mm=dec(globe_error),
                                 skin_pairs=overlap,self_pairs=pairs,volume_mm3=volume,
                                 depth_min_mm=tmin,depth_max_mm=tmax,rim_anchor_err_mm=base_dist,
                                 orbit_dock_err_mm=tip_dist))
            n=len(ix[0])
            for sector,indices in [('upper',np.arange(n//12,n//2-n//12+1)),('lower',np.arange(n//12,n//2-n//12+1)*-1)]:
                thickness=norm(g[LIP,indices]-g[0,indices])
                report.append(dict(subject=person,case=tag_case,frame=frame,side=side,lid=sector,stations=len(indices),
                                   lip_min=dec(thickness.min()),lip_max=dec(thickness.max()),lip_median=dec(np.median(thickness)),
                                   posterior_globe_gap=dec((norm(g[0,indices]-ctr)-eye['radius']).max())))
        planes={'horizontal':(2,0.001)}
        for s,j in [('R',0),('L',1)]:
            a,b=skin[ids[j,0,[0,FINE//2]],0]
            for pc in (20,50,80):
                planes[s+str(pc)]=(0,lerp(a,b,pc/100))
        for label,(ax,value) in planes.items():
            subset={k:cut(V,K,ax,value) for k,(V,K) in geo.items() if ax==2 or k=='Skin' or k[-1]==label[0]}
            records[f'{frame}/{label}']=dict(axis=ax,plane_mm=dec(value),segments=subset)
        print('SECTIONS',person,recipe,frame,len(planes),flush=True)
    raw=json.dumps(records,separators=(',',':'),allow_nan=False).encode()
    (folder/(person+'-'+tag_case+'.json.gz')).write_bytes(gzip.compress(raw,compresslevel=6,mtime=0))

if __name__=='__main__':
    src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    report=[]
    for path0 in sorted(src.glob('*.blend')):
        read(load_source(path0),out,rows,report)
        writecsv(out/'support.csv',rows)
        writecsv(out/'rim-thickness.csv',report)
    print('SLICES',len(report)//4*7,'SUPPORT',len(rows),'LIPS',len(report),flush=True)
