"""Read evaluated Blender data after re-opening an actual source, including intermediate instants."""
import bpy
from audit import *
from motion import TIME,state,path,changes
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def extract(ob):
    result=np.empty(len(ob.data.vertices)*3,dtype='f')
    ob.data.vertices.foreach_get('co',result)
    return result.reshape(-1,3)

def manifest(sc):
    desc={}
    for ob in sorted(sc.objects,key=lambda o:o.name):
        record={'matrix':np.array(ob.matrix_world).round(8).tolist(),'type':ob.type}
        if ob.type=='MESH':
            data=ob.data
            keys=data.shape_keys
            record.update(verts=len(data.vertices),faces=len(data.polygons),sha=digest(extract(ob)),
                          material=[m.name for m in ob.data.materials],keys=[])
            if keys is not None:
                for k in keys.key_blocks:
                    pts=np.empty(3*len(k.data),dtype='f')
                    k.data.foreach_get('co',pts)
                    record['keys'].append((k.name,digest(pts)))
            for attr in data.color_attributes:
                c=np.empty(4*len(attr.data),dtype='f')
                attr.data.foreach_get('color',c)
                record[attr.name]=digest(c)
        if ob.type=='CAMERA':
            record.update(projection=ob.data.type,scale=ob.data.ortho_scale)
        if ob.type=='LIGHT':
            record.update(light=ob.data.type,color=list(ob.data.color),size=ob.data.size,power=ob.data.energy)
        desc[ob.name]=record
    graphs={}
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        graphs[m.name]=dict(nodes={n.name:{i.name:list(i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str)
                                                else i.default_value for i in n.inputs if hasattr(i,'default_value') and not i.is_linked} for n in m.node_tree.nodes},
                            links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links])
    return dict(subject=sc['subject'],recipe=sc['input'],fps=sc.render.fps,frames=sc.frame_end if sc['motion'] else 1,
                engine=sc.render.engine,device=sc.cycles.device,seed=sc.cycles.seed,color=sc.view_settings.view_transform,
                look=sc.view_settings.look,size=[sc.render.resolution_x,sc.render.resolution_y],objects=desc,graphs=graphs)

def aim_report(sc,side):
    ob=sc.objects['Globe.'+side]
    v=ob.matrix_world.to_3x3()@Vector((0.,-1.,0.))
    return np.rad2deg(np.arctan2(v.x,-v.y)),np.rad2deg(np.arcsin(v.z))

def classify_motion(sc,points,ids,e,blink,yaw,pitch):
    rot=[]
    opening=[]
    for s,ix in zip(SIDES,ids):
        turns=aim_report(sc,s)
        rot.append(max(abs(turns[0]-yaw),abs(turns[1]-pitch)))
        g=points[ix]
        opening.extend((g[0,len(ix[0])//4,2],g[0,len(ix[0])*3//4,2]))
    return dict(closure=dec(blink),yaw_deg=dec(yaw),pitch_deg=dec(pitch),rotation_error_deg=dec(max(rot)),
                upper_R=dec(opening[0]),lower_R=dec(opening[1]),upper_L=dec(opening[2]),lower_L=dec(opening[3]))

def inspect(sc,folder,name,fast=False):
    person=sc['subject']
    rec=json.loads(sc['input'])
    sc.frame_set(1)
    path0=folder/(name+'-manifest.json')
    writejson(path0,manifest(sc))
    bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
    initial,ids,e=pair(person,rec,sc['ring_points'])
    surface_obj=sc.objects['H02.Surface']
    moving=sc['motion']
    if moving:
        times=set(float(t) for t in (range(1,97) if not fast else (1,12,14,16,23,37,52,63,76,82,96)))
        if not fast:
            times.update(t+.5 for t in range(1,96))
            times.update(f for f,_,_,_ in path(person))
    else:
        times={1.}
    previous=None
    rows=[]
    cuts=[]
    samples={}
    # Only repeat invariant BVH queries for distinct evaluated vertex buffers.
    cache={}
    for t in sorted(times):
        start=time.monotonic()
        frame=int(t)
        sc.frame_set(frame,subframe=t-frame)
        dg=bpy.context.evaluated_depsgraph_get()
        pts=extract(surface_obj.evaluated_get(dg))
        eval_ms=1000*(time.monotonic()-start)
        blink,yaw,pitch=state(person,t) if moving else (0.,0.,0.)
        m=classify_motion(sc,pts,ids,e,blink,yaw,pitch)
        sha=digest(pts)
        closed=blink>.99999
        if (sha,closed) not in cache:
            tree,faces=build_tree(pts,ids)
            stats=contact(pts,ids,e,closed,tree,faces)
            quality=surface(pts,ids)
            cache[sha,closed]={**stats,**quality}
        if t in {1,12,14,37,63,96}:
            samples[str(frame)]={o.name:extract(o.evaluated_get(dg)) for o in sc.objects if o.type=='MESH'}
            if t==1:
                assert norm(pts-initial).max()<=.001 and sc['rest_digest']==digest(initial)
                for ix,side in zip(ids,SIDES):
                    row,curve=summarize(e[side],pts[ix],tree)
                    cuts.extend([{'side':side,**el} for el in curve])
            if t in {1,14,37,63,96}:
                for tag,expected in changes(person,rec,blink,pitch).items():
                    err=norm(samples[str(frame)][tag]-expected).max()
                    if err>.001:
                        raise ValueError(f'{name} {t} {tag} expected vs reopened {err}')
        if frame==t:
            jump=0 if previous is None else dec(norm(pts-previous).max())
            previous=pts
        else:
            jump=None
        still=blink==0 and pitch==0
        diff=dec(norm(pts-initial).max()) if still else None
        info=dict(frame=dec(t),**m,ms_set_and_extract=dec(eval_ms),max_step_mm=jump,neutral_max_diff_mm=diff,
                  mesh=sha,**cache[sha,closed])
        rows.append(info)
        if not info['valid_contact'] or info['rotation_error_deg']>.001 or (still and diff>.001):
            print('ALERT',name,dec(t),info['first_pairs'],info['min_globe_mm'],info['rotation_error_deg'],diff,flush=True)
    writecsv(folder/(name+'-times.csv'),rows)
    writecsv(folder/(name+'-curves.csv'),cuts)
    if not fast:
        geom=folder/'raw'
        geom.mkdir(exist_ok=True)
        np.savez_compressed(geom/(name+'.npz'),idx=ids,**{frame+'_'+tag:pts for frame,d in samples.items() for tag,pts in d.items()})
    print('REOPEN',name,'samples',len(rows),'unique',len(cache),'valid',sum(r['valid_contact'] for r in rows),
          'min_globe',min(r['min_globe_mm'] for r in rows),'max_move',max(r['max_step_mm'] or 0 for r in rows),
          'max_angle',max(r['outer_angle_deg'] for r in rows),'far',max(r['seam_gap_mm'] for r in rows),flush=True)
