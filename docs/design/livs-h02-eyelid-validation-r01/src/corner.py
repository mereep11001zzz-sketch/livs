"""An open-eye-only local medial surface and nasal cheek test, rebuilt from the paired neutral study."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from examine import manifest,extract
from sections import cut,mesh_data
from targets import rgb
from registration import landmarks
from edit import token
from mathutils.bvhtree import BVHTree

STATIONS=25
VERTICAL=12

def fair(grid):
    # A local quadratic fit in projected coordinates. Move depth only at the nasal cheek.
    old=grid.astype(float)
    x,y,z=np.moveaxis(old,-1,0)
    x=abs(x)
    r=np.arange(len(x))[:,None]
    mask=(smooth(7,14,x)*smooth(36,26,x)*smooth(-8,-14,z)*smooth(-31,-25,z)
          *smooth(31,37,r)*smooth(77,69,r))
    k,l=np.nonzero(mask>0)
    values=y.copy()
    for _ in range(2):
        gram=np.zeros((len(k),6,6))
        rhs=np.zeros((len(k),6))
        for a in range(-6,7):
            for b in range(-8,9):
                idx=(k+a,(l+b)%x.shape[1])
                u=(x[idx]-x[k,l])/2.15
                w=(z[idx]-z[k,l])/2.15
                features=np.stack((np.ones_like(u),u,w,u*u,u*w,w*w),axis=1)
                weights=np.exp(-.56*(u*u+w*w))
                q=features*weights[:,None]
                gram+=q[:,:,None]*features[:,None,:]
                rhs+=q*values[idx][:,None]
        fit=np.linalg.solve(gram,rhs[...,None])[:,0,0]
        values[k,l]=lerp(values[k,l],fit,.90*mask[k,l])
    new=old.copy()
    new[:,:,1]=values
    assert abs(values-y).max()<=.50
    return new.astype('f'),mask

def turns(v,q):
    a=v[:-1].astype(float)
    b=np.roll(a,-1,1)
    d=v[1:].astype(float)
    c=np.roll(d,-1,1)
    n=np.cross(b-a,d-a)+np.cross(c-b,d-b)
    n/=norm(n)[...,None]
    def ang(a,b):
        return np.rad2deg(np.arccos(np.clip(np.sum(a*b,axis=-1),-1,1)))
    x=ang(n[:-1],n[1:])
    y=ang(n,np.roll(n,-1,1))
    zone=q>.10
    m=np.r_[x[zone[1:-1]],y[zone[:-1]]]
    return [len(m),*map(dec,np.percentile(m,[50,95,99,100]))]

def insert(v,idx,e,count):
    # Existing posterior margin vertices are shared. The very first station is a fan, not collapsed quads.
    top=idx[0,:STATIONS+1]
    low=idx[0,(-np.arange(STATIONS+1))%FINE]
    h=np.linspace(0,1,VERTICAL+1)[None,1:-1]
    upper,lower=v[top[1:]],v[low[1:]]
    t=np.arange(1,STATIONS+1)[:,None]/STATIONS
    centre=e['center']
    u=lerp(lower[:,None,:].astype(float),upper[:,None,:],h[...,None])
    bulb=.51*smooth(.04,.55,t)*smooth(1.01,.58,t)*np.sin(np.pi*h)**1.4
    bulb*=1+.14*np.cos(10*t)
    x=u[...,0]-centre[0]
    z=u[...,2]-centre[2]
    u[...,1]=centre[1]-np.sqrt((e['radius']+.092+bulb)**2-x*x-z*z)
    pigment=lerp(np.array([.81,.18,.115]),np.array([.55,.20,.12]),smooth(.72,1,t)[...,None])
    pigment=(.76+.26*np.sin(np.pi*h))[...,None]*pigment
    middle=np.arange(count,count+u.shape[0]*u.shape[1]).reshape(u.shape[:2])
    ids=np.column_stack((low[1:],middle,top[1:]))
    f=[[int(top[0]),int(a),int(b)] for a,b in zip(ids[0,:-1],ids[0,1:])]
    f.extend([list(map(int,[a,b,c,d])) for i,j in zip(ids[:-1],ids[1:]) for a,b,c,d in
              zip(i[:-1],j[:-1],j[1:],i[1:])])
    if e['side']=='R':
        f=[vs[::-1] for vs in f]
    return u.reshape(-1,3).astype('f'),pigment.reshape(-1,3),f

def edit(sc):
    p=sc['subject']
    sc.frame_set(1)
    for ob in sc.objects:
        if ob.type=='MESH':
            if ob.data.shape_keys:
                ob.shape_key_clear()
            ob.animation_data_clear()
    sc['motion']=False
    sc.frame_end=1
    sc.timeline_markers.clear()
    old=sc.objects['H02.Surface']
    v=extract(old)
    src,ix,eyes=pair(p)
    assert np.array_equal(v,src)
    colors=rgb(old)
    polys=chart_faces(ix).tolist()
    orig=len(polys)
    masks=[(g.name,[a.index for a in old.data.vertices if any(gg.group==g.index for gg in a.groups)]) for g in old.vertex_groups]
    for ring,(s,e) in zip(ix,eyes.items()):
        v[ring]=fair(v[ring])[0]
        a,c,ff=insert(v,ring,e,len(v))
        masks.append((s+' | Medial surface',list(range(len(v),len(v)+len(a)))))
        v=np.vstack((v,a))
        polys.extend(ff)
        colors=np.vstack((colors,c))
    data=bpy.data.meshes.new('H02.neutral.medial')
    data.from_pydata(v.tolist(),[],polys)
    data.polygons.foreach_set('use_smooth',np.ones(len(polys),dtype=bool))
    data.materials.append(old.data.materials[0])
    wet=material('Medial tint',(.65,.14,.093),.25,.42)
    bsdf=wet.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Coat Weight'].default_value=.27
    bsdf.inputs['Coat Roughness'].default_value=.12
    attr=wet.node_tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name='H02.Color'
    attr.location=(-320,180)
    wet.node_tree.links.new(attr.outputs['Color'],bsdf.inputs['Base Color'])
    data.materials.append(wet)
    index=np.r_[np.zeros(orig),np.ones(len(polys)-orig)]
    data.polygons.foreach_set('material_index',np.array(index,dtype=np.int32))
    color=data.color_attributes.new(name='H02.Color',type='FLOAT_COLOR',domain='POINT')
    color.data.foreach_set('color',np.ascontiguousarray(np.c_[colors,np.ones(len(colors))],dtype='f').ravel())
    old.vertex_groups.clear()
    old.data=data
    for label,group in masks:
        old.vertex_groups.new(name=label).add(group,1.,'REPLACE')
    data.update()
    sc['rest_digest']=digest(v)
    sc['chart']='H02.medial.v1'
    sc['motion_note']='Neutral only. Additional medial surface attached to existing margins.'
    info=bpy.data.texts['H02.study.json']
    desc=json.loads(info.as_string())
    info.clear()
    info.write(json.dumps({**desc,'chart':sc['chart'],'timeline':None,'medial_columns':STATIONS,
                            'medial_rows':VERTICAL},indent=2))
    bpy.context.view_layer.update()

def triangulated(ob):
    m=ob.data
    m.calc_loop_triangles()
    ids=np.empty(3*len(m.loop_triangles),dtype='i')
    m.loop_triangles.foreach_get('vertices',ids)
    return ids.reshape(-1,3)

def tree(v,tri):
    return BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)

def read(sc,before,baseline_tris,rows,sections):
    person=sc['subject']
    orig,ix,eyes=pair(person)
    obj=sc.objects['H02.Surface']
    points=extract(obj)
    tris=triangulated(obj)
    out=manifest(sc)
    assert out['graphs'].keys()-before['graphs'].keys()=={'Medial tint'}
    assert token({k:v for k,v in out['graphs'].items() if k!='Medial tint'})==token(before['graphs'])
    assert all(not ob.data.shape_keys for ob in sc.objects if ob.type=='MESH')
    assert not sc['motion'] and sc.frame_end==1
    held={k:{x:y for x,y in record.items() if x!='keys'} for k,record in before['objects'].items() if k!='H02.Surface'}
    now={k:{x:y for x,y in record.items() if x!='keys'} for k,record in out['objects'].items() if k!='H02.Surface'}
    assert token(held)==token(now)
    original_color=digest(np.c_[rgb(obj)[:len(orig)],np.ones(len(orig))])
    assert original_color==before['objects']['H02.Surface']['H02.Color']
    former=points[:len(orig)]
    section_count=STATIONS*(VERTICAL-1)
    assert len(points)==len(orig)+2*section_count
    fresh=np.max(tris,axis=1)>=len(orig)
    n_early=np.sum(~fresh)
    assert np.all(fresh[n_early:])
    union=tree(points,tris)
    check=surface(former,ix)
    assert check['outer_angle_deg']<=20 and check['outer_backfaces']==check['zero_tri']==0
    common=contact(former,ix,eyes,False)
    assert common['valid_contact']
    # Each shared seam edge has one incident face in each direction. Verify on persisted triangles.
    edges=np.vstack([tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]])
    small=edges[(edges[:,0]<len(orig)) & (edges[:,1]<len(orig))]
    unique,direction=np.unique(small,axis=0,return_counts=True)
    lookup={tuple(k):d for k,d in zip(unique,direction)}
    xsec={}
    fresh_tri=tris[fresh]
    old_tri=tris[~fresh]
    skin=tree(points,old_tri)
    # The production contact routine uses the authored quads. This also tests Blender's own triangulation.
    for j,(ring,(s,e)) in enumerate(zip(ix,eyes.items())):
        expect,weights=fair(orig[ring])
        assert np.array_equal(former[ring],expect)
        assert np.array_equal(former[ring[weights==0]],orig[ring[weights==0]])
        assert np.array_equal(former[ring,:][:,:,[0,2]],orig[ring,:][:,:,[0,2]])
        was=turns(orig[ring],weights)
        current=turns(former[ring],weights)
        delta=norm(former[ring]-orig[ring])
        first=len(orig)+j*section_count
        ids=np.max(fresh_tri,axis=1)
        patch=fresh_tri[np.logical_and(ids>=first,ids<first+section_count)]
        assert len(patch)==(2*STATIONS-1)*VERTICAL
        for a,b in zip(np.arange(-STATIONS,STATIONS),np.arange(1-STATIONS,STATIONS+1)):
            left,right=ring[0,a],ring[0,b]
            assert lookup[left,right]==lookup[right,left]==1
        # Incident triangles at a sewn border are not penetration candidates.
        proxy=tree(points,patch)
        overlap=sum(1 for a,b in proxy.overlap(skin) if set(patch[a]).isdisjoint(old_tri[b]))
        self_pairs=sum(1 for a,b in proxy.overlap(proxy) if a<b and set(patch[a]).isdisjoint(patch[b]))
        a,b,c=points[patch].astype(float).transpose(1,0,2)
        n=np.cross(b-a,c-a)
        min_area=norm(n).min()/2
        flips=int((n[:,1]>=0).sum())
        targets={}
        for key in list(SWATCH)+['Globe','Lashes']:
            ob=sc.objects[key+'.'+s]
            v,f=mesh_data(ob)
            gt=BVHTree.FromPolygons(v.tolist(),f.tolist())
            targets[key]=len(proxy.overlap(gt))
        reserve=proxy.find_nearest(e['center'])[-1]-e['radius']
        skin_gap=union.find_nearest(e['center'])[-1]-e['radius']
        changes=norm(former[ring].astype(float)-orig[ring])
        old=orig[ring[0]]
        plane=old[19,0]+e['s']*.002
        sphere=mesh_data(sc.objects['Globe.'+s])
        xsec[s]=dict(plane=float(plane),apex=[float(-old[19,1]),float(old[19,2])],
                     original=cut(orig,baseline_tris,0,plane),current=cut(points,old_tri,0,plane),
                     added=cut(points,patch,0,plane),globe=cut(*sphere,0,plane))
        forehead=20.21*e['s']
        xsec[s]['cheek_plane']=forehead
        xsec[s]['cheek_before']=cut(orig,baseline_tris,0,forehead)
        xsec[s]['cheek_after']=cut(points,old_tri,0,forehead)
        row=dict(person=person,side=s,skin=digest(points),triangles=token(tris.tolist()),fixed=token(now),
                 held_colors=original_color,joined_edges=STATIONS*2,patch_faces=len(patch),new_vertices=section_count,
                 area_min=round(float(min_area),10),flipped=flips,self_pairs=self_pairs,other_skin=overlap,
                 globe_gap=dec(reserve),whole_gap=dec(skin_gap),cheek_vertices=int((delta>0).sum()),max_shift=dec(changes.max()),
                 outer_max=check['outer_angle_deg'],normal_pairs=was[0],**targets)
        for k,u,v in zip(['p50','p95','p99','max'],was[1:],current[1:]):
            row['before_'+k]=u
            row['after_'+k]=v
        ok=not (overlap or flips or self_pairs or sum(targets.values())) and min_area>=1e-10 and min(reserve,skin_gap)>=-.005
        assert len(xsec[s]['added'])>0
        row['geometry_ok']=int(ok)
        rows.append(row)
        print('CORNER',person,s,ok,'angles',was,current,'delta',row['max_shift'],'gap',row['globe_gap'],
              'negative',overlap,self_pairs,flips,targets,flush=True)
    sections[person]=xsec
    return out

def main(src,out,render=False,check=None):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    sections={}
    registration=[]
    for p in SUBJECTS:
        source=src/(p+'-base.blend')
        sc=load_source(source.resolve())
        before=manifest(sc)
        baseline_tris=triangulated(sc.objects['H02.Surface'])
        dest=(check or out)/(p+'-corner.blend')
        if not dest.exists():
            assert not check
            edit(sc)
            bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(dest.resolve()),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        bpy.context.view_layer.update()
        assert sc['chart']=='H02.medial.v1'
        m=read(sc,before,baseline_tris,rows,sections)
        registration.extend(landmarks(sc))
        writecsv(out/'registration.csv',registration)
        writejson(out/(p+'-corner-manifest.json'),m)
        writejson(out/'sections.json',sections)
        writecsv(out/'corners.csv',rows)
        if render:
            for k in ('front','detail','oblique','slope'):
                capture(sc,out/(p+'-corner-'+k+'.png'),k,(840,400),16)
            capture(sc,out/(p+'-base-front-001.png'),'front',(1280,608),56)
    if not all(r['geometry_ok'] for r in rows):
        raise ValueError('Unresolved attachment or contact issue')

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    main(Path(args[0]),Path(args[1]),'render' in args,Path(args[3]) if len(args)>3 else None)
