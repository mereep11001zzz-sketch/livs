"""Check rendered globe triangles, support-to-support pairs, and the disjoint eyelash/brow layers."""
import itertools,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sections import *
from edit import token

def bv(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist())

def eye(geo,skin,side,ix):
    def obj(tag):
        return geo[tag+'.'+side]
    sphere=bv(*obj('Globe'))
    seam=geo['H02.Surface'][0][ix[0]]
    gaps=np.array([sphere.find_nearest(pt)[-1] for pt in seam])
    # Actual triangle tessellation of the rotated optical object, separate from the analytic sphere.
    d=dict(rim_surface_min_mm=dec(gaps.min()),rim_surface_max_mm=dec(gaps.max()),
           actual_globe_skin_pairs=len(sphere.overlap(skin)))
    support={k:bv(*obj(k)) for k in SWATCH}
    d['support_globe_pairs']=sum(len(v.overlap(sphere)) for v in support.values())
    for a,b in itertools.combinations(support,2):
        d[a+'_'+b]=len(support[a].overlap(support[b]))
    return d

def strands(objects,tree,e):
    points,tri=objects['Lashes']
    upper=e['p']['lash'][-1]
    nt=8
    nsides=5
    centers=points.reshape(-1,nt,nsides,3).mean(2)
    at_root=np.array([tree.find_nearest(pt)[-1] for pt in centers[:,0]])
    clearance=norm(centers-e['center'])-e['radius']
    solid=norm(points.reshape(-1,nt,nsides,3)-e['center'])-e['radius']
    hits=tree.overlap(bv(points,tri))
    layers=np.array([index//nsides%(nt-1) for _,index in hits])
    ids=np.array([index//nsides//(nt-1) for _,index in hits])
    brow=bv(*objects['Brow'])
    return dict(lashes=len(centers),root_max_mm=dec(at_root.max()),tip_center_min_globe_mm=dec(clearance[:,4:].min()),
                shaft_min_vertex_mm=dec(solid.min()),brow_pad_crossings=len(tree.overlap(brow)),
                root_pairs=int(np.sum(layers==0)),body_pairs=int(np.sum(layers>=1)),tip_pairs=int(np.sum(layers>=4)),
                upper_reenter=len(set(ids[(ids<upper)&(layers>0)])),lower_reenter=len(set(ids[(ids>=upper)&(layers>0)])),
                upper_total=upper,lower_total=len(centers)-upper)

def main(src,out,groom=False,spot=False):
    out.mkdir(exist_ok=True,parents=True)
    records=[]
    details=[]
    for filename in sorted(src.glob('*.blend')):
        sc=load_source(filename)
        p=sc['subject']
        rec=json.loads(sc['input'])
        animated=sc['motion']
        _,ids,eyes=pair(p,rec)
        if filename.stem==p+'-taper':
            assert rec=='partial' and 'hood_profile' in sc
            rec='taper'
        coll=bpy.data.collections['H02.L2 | reveal for dissection']
        coll.hide_viewport=False
        times=sorted(set([f for f,*_ in path(p)] + [i/2 for i in range(2,193)])) if animated else [1]
        real=[1,12,14,37,63] if animated else [1]
        if not groom or spot:
            times=real
        memo={}
        for t in times:
            sc.frame_set(int(t),subframe=t-int(t))
            dg=bpy.context.evaluated_depsgraph_get()
            surface=mesh_data(sc.objects['H02.Surface'].evaluated_get(dg))
            sha=digest(surface[0])
            sg=None
            if not groom:
                g={o.name:mesh_data(o.evaluated_get(dg)) for o in sc.objects if o.type=='MESH'}
                sg=bv(*surface)
                for ix,side in zip(ids,SIDES):
                    details.append(dict(subject=p,case=rec,frame=t,side=side,**eye(g,sg,side,ix)))
            for side,e in eyes.items():
                hair={tag:mesh_data(sc.objects[tag+'.'+side].evaluated_get(dg)) for tag in ('Brow','Lashes')}
                key=(sha,side,*[digest(x[0]) for x in hair.values()])
                if key not in memo:
                    sg=sg or bv(*surface)
                    memo[key]=strands(hair,sg,e)
                row=dict(subject=p,case=rec,frame=dec(t),side=side,skin=sha,**memo[key])
                records.append(row)
        print('INTERSECT',filename.stem,len(times),len(memo),flush=True)
        if details:
            writecsv(out/'pairs.csv',details)
        writecsv(out/'hairs.csv',records)
    print('SUMMARY',len(records),max(r['root_max_mm'] for r in records),min(r['tip_center_min_globe_mm'] for r in records),
          max(r['brow_pad_crossings'] for r in records),max(r['body_pairs'] for r in records),flush=True)
    if details:
        print('GLOBE',len(details),min(r['rim_surface_min_mm'] for r in details),max(r['rim_surface_max_mm'] for r in details),
              sum(r['actual_globe_skin_pairs'] for r in details),sum(r['support_globe_pairs'] for r in details))

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    main(Path(args[0]),Path(args[1]),'groom' in args,'spot' in args)
