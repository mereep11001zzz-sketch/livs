"""Blender 4.3 CLI. Derive a lighting/camera study from one blank-built source, then reopen it."""
from pathlib import Path
import argparse, hashlib, json, os, sys, time
import bpy
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from optic import cameras, guard_frame, vec, project, PUPILS, VIEWS
from lighting import setup

def objhash(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def writej(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def readj(p):return json.loads(p.read_text(encoding='utf8'))
def collection(name,s):
    co=bpy.data.collections.new(name)
    s.collection.children.link(co)
    return co
def switchview(s,o,k,spec,n=None):
    s.camera=o
    s.render.resolution_percentage=100
    s.render.resolution_x=s.render.resolution_y=n or spec['n']
def cam_object(k,s,co):
    name='DV.'+k
    c=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name,c)
    co.objects.link(cam)
    cam.rotation_mode='QUATERNION'
    basis=vec(s['uvw'])
    mat=Matrix(basis.T.tolist()).to_4x4()
    mat.translation=Vector((vec(s['center_mm'])+basis[2]*s['d_mm'])/1000)
    cam.matrix_world=mat
    c.type=s['projection']
    c.ortho_scale=s['width_mm']/1000
    c.sensor_fit='HORIZONTAL'
    c.sensor_width=36
    if c.type=='PERSP':c.lens=36*s['d_mm']/s['width_mm']
    c.clip_start=s['near_mm']/1000
    c.clip_end=s['far_mm']/1000
    c.shift_x,c.shift_y=s['shift']
    c.display_size=.06
    c.dof.use_dof=False
    c.passepartout_alpha=.88
    cam['dv_title']=s['title']
    cam['dv_pixels']=s['n']
    cam['dv_frame']=str(s['frames'])
    cam.hide_select=True
    return cam
def links(joints):
    edges=[('pelvis','lumbar'),('lumbar','thorax'),('thorax','neck'),('neck','skull')]
    for side in ['.R','.L']:
        for chain in [('thorax','shoulder'+side,'elbow'+side,'wrist'+side,'palm'+side),
                      ('pelvis','hip'+side,'knee'+side,'ankle'+side,'toe'+side)]:
            edges.extend(zip(chain,chain[1:]))
    assert all(a in joints and b in joints for a,b in edges)
    return edges
def wire(s,lm):
    """Editable GN guide, not an anatomical bone/rig. Kept off for every measurement and photo."""
    j=lm['joints']; boxes=collection('DV.Guides',s)
    keys=list(dict.fromkeys(p for edge in links(j) for p in edge))
    mesh=bpy.data.meshes.new('DV.Axes')
    mesh.from_pydata([vec(j[k])/1000 for k in keys],[(keys.index(a),keys.index(b)) for a,b in links(j)],[])
    mesh.update()
    o=bpy.data.objects.new('DV.Joints',mesh)
    boxes.objects.link(o)
    o['meaning']='関節中心を結ぶ提案線。解剖骨の形状・拘束・変形用リグは含まない。'
    o['vertex_order']=','.join(keys)
    o.shape_key_add(name='Rest')
    key=o.shape_key_add(name='A')
    for i,k in enumerate(keys):
        key.data[i].co=vec(lm.get('joints_A',{}).get(k,j[k]))/1000
    for frame in [1,2]:
        key.value=frame-1
        key.keyframe_insert('value',frame=frame)
    ng=bpy.data.node_groups.new('DV | Joint guide','GeometryNodeTree')
    ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    width=ng.interface.new_socket(name='Radius (mm)',in_out='INPUT',socket_type='NodeSocketFloat')
    width.default_value=2.4; width.min_value=.5; width.max_value=10.
    ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(type_,x,y):
        a=ng.nodes.new(type_);a.location=(x,y);return a
    def connect(a,n,b,m):ng.links.new(a.outputs[n],b.inputs[m])
    ip=node('NodeGroupInput',-820,80)
    op=node('NodeGroupOutput',600,80)
    path=node('GeometryNodeMeshToCurve',-500,260)
    dum=node('ShaderNodeMath',-550,-50);dum.operation='MULTIPLY';dum.inputs[1].default_value=.001
    profile=node('GeometryNodeCurvePrimitiveCircle',-300,0);profile.inputs['Resolution'].default_value=8
    tubes=node('GeometryNodeCurveToMesh',-30,220)
    tubes.inputs['Fill Caps'].default_value=True
    sphere=node('GeometryNodeMeshIcoSphere',-300,-260)
    sphere.inputs['Radius'].default_value=.007
    sphere.inputs['Subdivisions'].default_value=2
    marks=node('GeometryNodeInstanceOnPoints',-20,-160)
    join=node('GeometryNodeJoinGeometry',225,90)
    realize=node('GeometryNodeRealizeInstances',395,90)
    connect(ip,0,path,'Mesh');connect(path,'Curve',tubes,'Curve')
    connect(ip,1,dum,0);connect(dum,0,profile,'Radius');connect(profile,'Curve',tubes,'Profile Curve')
    connect(ip,0,marks,'Points');connect(sphere,'Mesh',marks,'Instance')
    connect(tubes,'Mesh',join,0);connect(marks,'Instances',join,0)
    connect(join,0,realize,0);connect(realize,0,op,0)
    mod=o.modifiers.new('DV.Joint display','NODES');mod.node_group=ng
    o.show_in_front=True;o.color=(0.15,0.77,0.62,1);o.hide_render=True
    o.hide_set(True)
    return o
def open_file(p):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.open_mainfile(filepath=str(p.resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    assert 'Body' in s.objects
    assert len(bpy.data.libraries)==0
    return s
def prepare(a):
    out=a.directory
    out.mkdir(parents=True,exist_ok=True)
    src=a.source/'source.blend'
    lm=readj(a.source/'landmarks.json')
    s=open_file(src)
    s.name=a.id+' · DV01 · '+a.rev
    s['dv_person']=a.id
    s['dv_revision']=a.rev
    s['dv_source_sha256']=objhash(src)
    s['dv_scope']='成人設計検証案・未採用 ｜ 1 立位  2 A ｜ m / +X 本人右 +Y 前 +Z 上'
    for o in list(s.objects):
        if o.type=='CAMERA':
            bpy.data.objects.remove(o,do_unlink=True)
    s.frame_start=1;s.frame_end=2;s.frame_set(1)
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=1.0
    s.unit_settings.length_unit='MILLIMETERS'
    l=collection('DV.Light',s)
    setup(s,l)
    co=collection('DV.Cameras',s)
    cs=guard_frame(readj(a.fixed) if a.fixed else cameras(a.id,lm),a.id)
    if a.rev!='r01':
        from optic import detail_clipping
        cs=detail_clipping(cs,a.id)
    for k,spec in cs.items():cam_object(k,spec,co)
    wire(s,lm)
    if a.rev!='r01':
        import support
        summary=support.build(s,lm,a.id,out/'internal')
        s['dv_internal_sha256']=objhash(out/'internal/paths.json')
        s['dv_routes']=summary['proposed_paths']
        s['dv_internal_note']='DV.Structure.1 はフレーム1専用。経路の提案であり実骨格や組織ではない。'
    s.frame_set(1)
    s.render.filepath='//review.png'
    bpy.context.view_layer.update()
    switchview(s,bpy.data.objects['DV.body_front'],'body_front',cs['body_front'])
    for o in list(co.objects)+list(l.objects):
        o.hide_set(True)
    for o in list(s.objects):
        if o.name.startswith('Look.'):
            o.hide_set(True)
            o.hide_render=True
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=s.objects['Body']
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type!='VIEW_3D':continue
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.shading.type='SOLID'
            rg=area.spaces.active.region_3d
            rg.view_location=(0,0,.9);rg.view_distance=2.9
            rg.view_rotation=Matrix(vec(cs['body_front']['uvw']).T.tolist()).to_quaternion()
            rg.view_perspective='ORTHO'
    tx=bpy.data.texts.new('DV01 読み方.txt')
    tx.write(a.id+'   '+a.rev+'\n\n立位 1 ／ A 2。+X 本人右、+Y 前、+Z 上。1 BU = 1 m。\n'
             '作業枝 work/livs-g1-design-validation-r01 ／ 基準 a75259de77c13d53f226f7858a8a1692f8fa199f\n'
             '撮影カメラは DV.Cameras 内。照明とカメラの表示はビューポートだけオフ。\n'
             'DV.Guides の DV.Joints は関節中心案の可視化。Outliner の目で切り替え。\n'
             '下着は全身図に必須。内部・後面などは補完案。検証用、未採用。\n')
    writej(out/'cameras.json',cs);writej(out/'landmarks.json',lm)
    p=out/'study.blend'
    s['dv_cameras_sha256']=objhash(out/'cameras.json')
    s['dv_landmarks_sha256']=objhash(out/'landmarks.json')
    bpy.ops.wm.save_as_mainfile(filepath=str(p.resolve()),compress=True,relative_remap=False)
    print('PREPARED',a.id,a.rev,p.name,p.stat().st_size,objhash(p),flush=True)

def evaluation(o,dep):
    oo=o.evaluated_get(dep)
    me=oo.to_mesh()
    try:
        verts=np.empty((len(me.vertices),3),np.float32)
        me.vertices.foreach_get('co',verts.ravel())
        mat=np.asarray(oo.matrix_world,dtype=np.float64)
        xyz=(verts@mat[:3,:3].T+mat[:3,3])*1000
        me.calc_loop_triangles()
        tris=np.empty((len(me.loop_triangles),3),np.int32)
        me.loop_triangles.foreach_get('vertices',tris.ravel())
        return xyz,tris
    finally:oo.to_mesh_clear()
def signature(v,t):
    assert len(v)>0 and np.isfinite(v).all()
    hv=hashlib.sha256()
    hv.update(np.ascontiguousarray(np.rint(v*10000),dtype='<i4'))
    hv.update(np.ascontiguousarray(t,dtype='<i4'))
    return dict(vertices=len(v),triangles=len(t),bbox_mm=np.around([v.min(0),v.max(0)],5).tolist(),
                geometry_sha256=hv.hexdigest())
def layer(o):
    if o.name.startswith('DV.'):return 'diagram'
    if o.name.startswith('Look.'):return 'style'
    if o.name=='Body':return 'body'
    if any('underwear' in c.name.lower() for c in o.users_collection):return 'garment'
    return 'detail'
def measure_camera(s,o,spec,pts):
    c=o.data
    n=spec['n']
    switchview(s,o,'',spec)
    bpy.context.view_layer.update()
    ndc=np.array([tuple(world_to_camera_view(s,o,Vector(p/1000))) for p in pts])
    pix=ndc[:,:2]*[n,-n]+[-.5,n-.5]
    analytic=project(spec,pts)
    res=np.linalg.norm(pix-analytic,axis=1)
    return dict(rows=len(pts),max_pixel_error=round(float(res.max()),6),projection=c.type,
                world_matrix_m=np.around(np.array(o.matrix_world),8).tolist(),
                shift=[c.shift_x,c.shift_y],width_at_target_mm=float(c.ortho_scale*1000 if c.type=='ORTHO'
                  else spec['d_mm']*c.sensor_width/c.lens),clip_m=[c.clip_start,c.clip_end])
def actual_guide(s,lm):
    o=s.objects['DV.Joints']
    o.hide_set(False)
    results={}
    for frame in (1,2):
        s.frame_set(frame)
        verts,faces=evaluation(o,bpy.context.evaluated_depsgraph_get())
        results[str(frame)]=signature(verts,faces)
        keys=o['vertex_order'].split(',')
        expected=dict(lm['joints'])
        if frame==2:expected.update(lm.get('joints_A',{}))
        k=o.data.shape_keys.key_blocks['A']
        kv=float(k.value)
        controls=np.array([list(x.co) for x in o.data.vertices])*(1-kv)+np.array([list(x.co) for x in k.data])*kv
        results[str(frame)]['max_center_error_mm']=np.linalg.norm(controls*1000-vec([expected[p] for p in keys]),axis=1).max().item()
        assert results[str(frame)]['max_center_error_mm']<.03
    # The parameter change is transient. It must alter displayed thickness only.
    s.frame_set(1)
    mod=o.modifiers[0]
    radius=mod.node_group.interface.items_tree['Radius (mm)'].identifier
    base=mod[radius];mod[radius]=base*1.55
    o.update_tag();bpy.context.view_layer.update()
    changed=signature(*evaluation(o,bpy.context.evaluated_depsgraph_get()))
    mod[radius]=base;o.update_tag();bpy.context.view_layer.update()
    reset=signature(*evaluation(o,bpy.context.evaluated_depsgraph_get()))
    r=results['1']
    assert r==dict(**reset,max_center_error_mm=r['max_center_error_mm'])
    assert changed['geometry_sha256']!=reset['geometry_sha256']
    assert changed['triangles']==reset['triangles']
    results['radius_test']={'original_mm':float(base),'changed_mm':float(base*1.55),
                            'changed_sha256':changed['geometry_sha256'],'reset_sha256':reset['geometry_sha256']}
    o.hide_set(True)
    return results
def collect(a):
    out=a.directory
    p=out/'study.blend'
    s=open_file(p)
    if 'dv_internal_sha256' in s:
        assert objhash(out/'internal/paths.json')==s['dv_internal_sha256']
        routes=readj(out/'internal/paths.json')['routes']
        found={}
        for o in bpy.data.collections['DV.Structure.1'].objects:
            if o.type=='EMPTY':continue
            assert o.type=='CURVE' and o.hide_render
            for label,sp in zip(o['spline_order'].split(';'),o.data.splines,strict=True):
                found[label]=vec([list(k.co[:3]) for k in sp.points])*1000
        err=max(np.abs(found[p['name']]-vec(p['points'])).max() for p in routes)
        assert len(found)==len(routes)==s['dv_routes'] and err<.001
        import csv
        seeds=list(csv.DictReader((out/'internal/organ-inputs.csv').open()))
        seed_error=max(np.abs(vec(s.objects['DV.Site.'+r['key']].location)*1000-vec([r[k] for k in ['x_mm','y_mm','z_mm']])).max() for r in seeds)
        assert seed_error<.001
        writej(out/'internal/readback.json',dict(study_sha256=objhash(p),routes=len(routes),organ_seeds=len(seeds),
            max_seed_error_mm=float(seed_error),
            paths_sha256=s['dv_internal_sha256'],max_component_error_mm=float(err)))
    lm,cs=readj(out/'landmarks.json'),readj(out/'cameras.json')
    assert s['dv_cameras_sha256']==objhash(out/'cameras.json')
    assert s['dv_landmarks_sha256']==objhash(out/'landmarks.json')
    report=dict(blend_sha256=objhash(p),blender=bpy.app.version_string,revision=s['dv_revision'],person=s['dv_person'],
                source_sha256=s['dv_source_sha256'],cameras_sha256=s['dv_cameras_sha256'],
                landmarks_sha256=s['dv_landmarks_sha256'],frames={},camera={},guide=actual_guide(s,lm))
    assert s['dv_person']==a.id
    for frame in (1,2):
        s.frame_set(frame)
        dep=bpy.context.evaluated_depsgraph_get()
        objects={}
        for o in sorted(s.objects,key=lambda o:o.name):
            kind=layer(o)
            if o.type!='MESH' or kind in ('diagram','style') or o.hide_render:continue
            v,t=evaluation(o,dep)
            objects[o.name]={**signature(v,t),'layer':kind}
            if a.cache:
                a.cache.mkdir(parents=True,exist_ok=True)
                safe=''.join(c if c.isalnum() or c in '._-' else '_' for c in o.name)
                name=f'{frame}-{safe}.npz'
                np.savez(a.cache/name,v=v,t=t)
                objects[o.name]['cache']=name
        assert 'Body' in objects and any(m['layer']=='garment' for m in objects.values()),list(objects)
        report['frames'][str(frame)]=objects
    s.frame_set(1)
    pts=vec(list(lm['joints'].values())+[q for q in lm['face'].values() if q is not None])
    for k,spec in cs.items():
        u,v,w=vec(spec['uvw'])
        c=vec(spec['center_mm'])
        steps=spec['width_mm']*.39
        # Five independent check locations plus actual points in frame.
        xy,z=project(spec,pts,z=True)
        visible=((xy>=0)&(xy<spec['n'])).all(1)&(z>spec['near_mm'])&(z<spec['far_mm'])
        test=np.vstack(([c+steps*(x*u+y*v)+10*w for x,y in [(0,0),(-1,.7),(-1,-.8),(1,1),(.9,-1)]],
                        pts[visible]))
        report['camera'][k]=measure_camera(s,s.objects['DV.'+k],spec,test)
    maxerr=max(r['max_pixel_error'] for r in report['camera'].values())
    report['max_projection_error_px']=maxerr
    writej(out/'readback.json',report)
    print('READBACK',s.name,len(cs),'cameras; max px delta',maxerr,flush=True)
    assert maxerr<.05
def render(a):
    out=a.directory
    p=out/'study.blend'
    s=open_file(p)
    cs=readj(out/'cameras.json')
    assert s['dv_cameras_sha256']==objhash(out/'cameras.json')
    assert s['dv_person']==a.id
    if a.samples:
        s.cycles.samples=a.samples
        s.cycles.adaptive_min_samples=min(s.cycles.samples,12)
    s.render.use_persistent_data=True
    base=a.cache or out/'renders'
    base.mkdir(parents=True,exist_ok=True)
    for frame in a.frames:
        s.frame_set(frame)
        for k in (a.views or cs):
            spec=cs[k]
            if frame not in spec['frames']:continue
            if a.phase=='compact' and spec['detail']:continue
            if a.phase=='details' and not spec['detail']:continue
            fn=base/f'{frame}-{k}.png'
            sha=objhash(p)
            md=dict(study_sha256=sha,person=a.id,revision=s['dv_revision'],frame=frame,view=k,
                    samples=s.cycles.samples,n=a.pixels or spec['n'],camera_sha256=s['dv_cameras_sha256'])
            receipt=fn.with_suffix('.json')
            if a.resume and fn.is_file() and receipt.is_file():
                last=readj(receipt)
                if all(last.get(u)==v for u,v in md.items()) and last['png_sha256']==objhash(fn):
                    continue
            start=time.monotonic()
            switchview(s,s.objects['DV.'+k],k,spec,a.pixels)
            bpy.context.view_layer.update()
            s.render.filepath=str(fn)
            bpy.ops.render.render(write_still=True)
            md['png_sha256']=objhash(fn)
            writej(receipt,md)
            print('DONE',fn.name,round(time.monotonic()-start,2),'s',flush=True)
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=('prepare','collect','render'))
    ap.add_argument('id',choices=('M01','F01'))
    ap.add_argument('directory',type=Path)
    ap.add_argument('--rev',default='r01')
    ap.add_argument('--source',type=Path)
    ap.add_argument('--fixed',type=Path)
    ap.add_argument('--cache',type=Path)
    ap.add_argument('--samples',type=int)
    ap.add_argument('--pixels',type=int)
    ap.add_argument('--frames',type=int,nargs='+',default=[1,2])
    ap.add_argument('--views',nargs='+')
    ap.add_argument('--phase',choices=['all','compact','details'],default='all')
    ap.add_argument('--resume',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.directory=args.directory.resolve()
    if args.source:args.source=args.source.resolve()
    if args.cache:args.cache=args.cache.resolve()
    {'prepare':prepare,'collect':collect,'render':render}[args.mode](args)
if __name__=='__main__':run()
