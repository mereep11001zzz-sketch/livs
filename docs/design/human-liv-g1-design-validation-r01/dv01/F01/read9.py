"""CP9 post-save inspection, Blender CPU in a fresh process.
Read the actual editable .blend and a newly generated native surface. Report
registered seam clearance, edge projection and visibility on both static poses.
No scene edits apart from frame selection. No render or Blender write.
"""
import sys,json,csv,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector

folder,table=map(Path,sys.argv[sys.argv.index('--')+1:])
cams=json.loads(table.read_text())
s=bpy.context.scene
if s['version']!='DV01-09' or s['person']!='F01':
    raise ValueError('Wrong candidate')
sha=lambda arr:hashlib.sha256(np.ascontiguousarray(arr)).hexdigest()
mesh_names=('Body','Eye.R','Eye.L','Bra','Briefs')
f=np.load(folder/'surface.npz',allow_pickle=False)
pairs=[('Bra','armhole.R',16625),('Bra','armhole.R',16626),
       ('Bra','underband.R',16336),('Bra','underband.R',16337),
       ('Briefs','leg.R',19576),('Briefs','leg.R',19577),
       ('Briefs','leg.L',18053),('Briefs','leg.L',18054)]

def coords(x):
    p=np.empty((len(x),3),'f4')
    x.foreach_get('co',p.ravel())
    return p

def triangles(me):
    t=np.empty((len(me.polygons),3),'i4')
    me.loops.foreach_get('vertex_index',t.ravel())
    return t

def compare():
    out={}
    for name in mesh_names:
        obj=s.objects[name]
        if obj.hide_render or not np.array_equal(np.asarray(obj.matrix_world),np.eye(4)):
            raise ValueError(name+' must remain visible at the origin')
        m=obj.data
        if not np.array_equal(triangles(m),f[name+'_T']):
            raise ValueError(name+' triangle ordering changed')
        p=coords(m.vertices)
        if not np.array_equal(p,(f[name]*.001).astype('f4')):
            raise ValueError(name+' vertex ordering or units changed')
        info={'Standing':sha(p)}
        if name+'_A' in f:
            if not np.array_equal(p,coords(m.shape_keys.key_blocks['Standing'].data)):
                raise ValueError('Standing key mismatch')
            a=coords(m.shape_keys.key_blocks['A'].data)
            if not np.array_equal(a,(f[name+'_A']*.001).astype('f4')):
                raise ValueError('A key mismatch')
            info['A']=sha(a)
        if name+'_G' in f:
            g=np.empty(len(p),'f4')
            m.attributes['NeutralTone'].data.foreach_get('value',g)
            if not np.array_equal(g,f[name+'_G'].astype('f4')):
                raise ValueError('Neutral material attribute changed')
            info['NeutralTone']=sha(g)
        out[name]=info
    return out


def clearance(meshes,arrays):
    skin=meshes['Body']
    entries=[]
    for name,zone,i in pairs:
        j=i+(16644 if name=='Bra' else 19583)
        p=arrays[name]
        outer=p[i].astype(float)
        inner=p[j].astype(float)
        def gap(pos):
            ok,q,n,k=skin.closest_point_on_mesh(Vector(pos))
            if not ok:raise ValueError('Nearest point failed')
            return [float(np.linalg.norm(np.asarray(q)-pos)*1000.),k]
        entries.append(dict(part=zone,object=name,outer=i,inner=j,
                            outer_mm=(outer*1000.).round(6).tolist(),
                            thickness_mm=float(np.linalg.norm(outer-inner)*1000.),
                            inner_skin_mm_face=gap(inner),outer_skin_mm_face=gap(outer)))
    return entries


def visibility(meshes,arrays,record,camera):
    # Three inset positions along each neighbouring face. No shared-edge
    # tie and no infinite-resolution inference from a subpixel projection.
    c=cams[camera]
    mid=np.array(c['center_mm'])
    u,v,w=np.asarray(c['uvw'])
    pin=mid+w*c['d_mm']
    offset=np.asarray(c['shift'])*np.array([-c['n'],c['n']])
    def pixel(x):
        factor=c['n']/c['width_mm']
        d=x-mid
        if c['projection']=='PERSP':factor*=c['d_mm']/(c['d_mm']-d@w)
        return offset+np.array([c['n']/2.-.5+factor*(d@u),c['n']/2.-.5-factor*(d@v)])
    name='Briefs' if record['group']=='C01.leg' else 'Body'
    x=arrays[name]
    a,b=(int(record['vertex'+k]) for k in ('0','1'))
    i,j=(int(record['triangle'+k]) for k in ('0','1'))
    left,right=x[[a,b]].astype(float)*1000.
    centre=pixel((left+right)*.5)
    if np.any((centre<-.5)|(centre>=c['n']-.5)):return None
    values=[]
    for face in (i,j):
        triangle=list(meshes[name].data.polygons[face].vertices)
        if not {a,b}.issubset(triangle):raise ValueError('Unregistered adjacent triangle')
        centroid=x[triangle].astype(float).mean(0)*1000.
        count=0
        for t in (.2,.5,.8):
            point=((1.-t)*left+t*right)*.82+centroid*.18
            n=pin-point if c['projection']=='PERSP' else w.copy()
            n/=np.linalg.norm(n)
            origin=Vector((point+1600.*n)*.001)
            ray=Vector(-n)
            hits=[]
            for key,obj in meshes.items():
                ok,loc,normal,k=obj.ray_cast(origin,ray,distance=2.)
                if ok:hits.append((float((loc-origin).length),key,k))
            if not hits:raise ValueError('Ray missed all objects')
            _,hit,index=min(hits)
            count+=int(hit==name and index==face)
        values.append(count)
    return [camera,name,a,b,i,j,*centre.round(5),round(float(np.linalg.norm(pixel(left)-pixel(right))),6),*values]


def prior_samples(objects,arrays,frame):
    # No torso or leg vertex of Body differs at these matched openings.
    # Recover native CP8 outer coordinates from the reversible layer.
    suffix='_A' if frame==2 else ''
    key='Briefs'+suffix
    p=f[key].copy()
    with np.load(folder/'connection-layer.npz',allow_pickle=False) as rec:
        p[rec['Briefs_ids']]-=rec[key+'_delta']
        p[rec[key+'_round_ids']]=rec[key+'_round_values']
        if np.min(f['Body'][rec['Body_ids'],2])<1465.:
            raise ValueError('The torso or leg may have changed')
    anchors=json.loads((Path(__file__).resolve().parent/'anchors8.json').read_text())
    if sha(p)!=anchors['DV01-08'][key]:
        raise ValueError('Prior clothing sample mismatch')
    return clearance(objects,dict(arrays,Briefs=(p*.001).astype('f4')))


prior={}
result=dict(person=s['person'],version=s['version'],mesh_m_f32_sha256=compare(),
            camera_file_sha256=hashlib.sha256(table.read_bytes()).hexdigest(),
            scope='Stored poses. Distances at registered garment samples only. Pixels count from 0 at upper-left centres.',
            frames={})
with (folder/'connection-edges.csv').open() as src:
    rows=list(csv.DictReader(src))
with (folder/'connection-visibility.csv').open('w',newline='') as fp:
    writer=csv.writer(fp,lineterminator='\n')
    writer.writerow(('frame','camera','object','vertex0','vertex1','face0','face1','u','v','length_px','first_face0_of3','first_face1_of3'))
    for frame in (1,2):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        objects={k:s.objects[k].evaluated_get(dg) for k in mesh_names}
        arrays={k:coords(v.data.vertices) for k,v in objects.items()}
        inspect={}
        for name,p in arrays.items():
            tag=name+('_A' if frame==2 and name+'_A' in f else '')
            err=np.abs(p-(f[tag]*.001).astype('f4')).max()
            if err>2.e-7:raise ValueError(name+' evaluated pose mismatch')
            inspect[name]=dict(sha256=sha(p),max_mm=float(err*1000.))
        result['frames'][str(frame)]=dict(evaluated=inspect,samples=clearance(objects,arrays))
        prior[str(frame)]=prior_samples(objects,arrays,frame)
        for r in rows:
            if int(r['frame'])!=frame:continue
            if r['group']=='C01.leg':
                if not int(r['outer_to_closure']) or float(r['angle09_deg'])<=90.:continue
                views=('body_front','body_back','body_right','body_left','pelvis','leg_R_back','leg_R_right')
            elif r['group']=='H02.canthus':
                views=('art_head','eyes','eye_q','head_q35','head_q-35')
            else:continue
            for view in views:
                if frame not in cams[view]['frames']:continue
                values=visibility(objects,arrays,r,view)
                if values:writer.writerow([frame,*values])
        print(frame,inspect,flush=True)
with (folder/'connection-seams.csv').open('w',newline='') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow(('frame','part','object','outer','inner','thickness08_mm','thickness09_mm',
                'inner_to_skin08_mm','inner_to_skin09_mm','outer_to_skin08_mm','outer_to_skin09_mm'))
    for frame,row in result['frames'].items():
        for original,current in zip(prior[frame],row['samples']):
            labels=['part','object','outer','inner']
            if any(original[k]!=current[k] for k in labels):raise ValueError('Seam correspondence')
            measurements=[]
            for k in ('thickness_mm','inner_skin_mm_face','outer_skin_mm_face'):
                for value in (original,current):
                    a=value[k] if k=='thickness_mm' else value[k][0]
                    measurements.append(round(a,5))
            w.writerow([frame,*[current[k] for k in labels],*measurements])
(folder/'connection-inspection.json').write_text(json.dumps(result,indent=2)+'\n')
