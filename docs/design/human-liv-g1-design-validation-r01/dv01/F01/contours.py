"""Independent local probes on the actual Blender mesh. No viewport dependency."""
import bpy, json, math, sys
from mathutils.bvhtree import BVHTree
from pathlib import Path
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--')+1:]
scene = bpy.context.scene
if scene.get('person') != 'F01':
    raise ValueError('Expected an F01 design original')
scene.frame_set(1)
nodes = bpy.context.evaluated_depsgraph_get()
objects = {k:scene.objects[k].evaluated_get(nodes) for k in ('Body','Eye.R','Eye.L')}


def first(name,start,direction,axis):
    hit,q,_,_ = objects[name].ray_cast(Vector(start)*.001,Vector(direction),distance=.44)
    return round(1000*q[axis],5) if hit else None


def station(origin,direction,axis,lo,hi,inc):
    xs = np.arange(lo,hi+.5*inc,inc)
    ys = [first('Body',origin(u),direction,axis) for u in xs]
    if None in ys:
        raise ValueError(('Probe lost the silhouette',lo,hi,inc))
    return dict(start=float(lo),step=inc,values=ys,
                max_mm=max(ys),min_mm=min(ys),range_mm=round(max(ys)-min(ys),5),
                second_order_mm=round(float(np.abs(np.diff(ys,n=2)).max()),5))


def visible_eye(name,x):
    # A physical front ray from the pupil column. The design camera is
    # perspective, so these millimetres are not the artwork measurements.
    values=[]
    for z in np.arange(1561.,1598.,.1):
        body = first('Body',(x,218.,z),(0,-1,0),1)
        globe = first('Eye.'+name,(x,218.,z),(0,-1,0),1)
        if globe is not None and body is not None and globe>body:
            values.append(round(float(z),2))
    if not values or max(np.diff(values))>.11:
        raise ValueError('Check eyelid continuity in the central column')
    return dict(x=x,first_visible_mm=values[0],last_visible_mm=values[-1],
                height_mm=round(values[-1]-values[0],3),step_mm=.1)


def registration(cam):
    # Fixed F01 portrait and source crop from the original review. Side R
    # is screen left. Visibility is sampled from the mesh, without styling.
    basis = np.asarray(cam['uvw'])
    u,v,w = map(Vector,basis)
    centre = np.asarray(cam['center_mm'])
    origin = Vector((centre+basis[2]*cam['d_mm'])*.001)
    if cam['projection']!='PERSP' or max(map(abs,cam['shift']))>1e-8:
        raise ValueError('Unrecognised F01 camera')
    trees = {k:BVHTree.FromObject(ob,nodes) for k,ob in objects.items()}
    def exposed(x,y,side):
        ray = ((u*(x-174.5)-v*(y-161.))*(cam['width_mm']/400)-w*cam['d_mm']).normalized()
        globe = trees['Eye.'+side].ray_cast(origin,ray,2.5)[3]
        if globe is None:
            return False
        body = trees['Body'].ray_cast(origin,ray,2.5)[3]
        return body is not None and globe<body
    eyes = {}
    for side,ctr in [('R',135.65),('L',213.35)]:
        ys = [float(y) for y in np.arange(139.,185.,.05) if exposed(ctr,y,side)]
        data = dict(x=ctr,top=round(min(ys),2),bottom=round(max(ys),2),
                    height=round(max(ys)-min(ys),2))
        sign = -1 if side=='R' else 1
        for name,sg in [('outer',sign),('inner',-sign)]:
            for dx in np.arange(30.,11.,-.1):
                x = ctr + sg*dx
                yy = [y for y in np.arange(154.,173.,.25) if exposed(x,y,side)]
                if yy:
                    data[name] = [round(float(x),2),round(float(np.mean(yy)),3)]
                    break
        # Actual occupied iris surface, including the limbal border. The
        # central normal describes the surface and is not a gaze tracker.
        mesh = objects['Eye.'+side].data
        vertices = np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',vertices.ravel())
        verts = vertices.astype(float)*1000.
        iris = [i for i,m in enumerate(mesh.materials)
                if m.name.split('.')[0] in ('Limbus','Iris','Pupil')]
        slot = np.empty(len(mesh.polygons),np.int32)
        mesh.polygons.foreach_get('material_index',slot)
        corners = np.empty(len(mesh.loops),np.int32)
        mesh.loops.foreach_get('vertex_index',corners)
        idx = np.unique(corners.reshape(-1,3)[np.isin(slot,iris)])
        pt = verts[idx]
        rel = (pt-centre)@basis.T
        projected = rel[:,:2]*(cam['d_mm']/(cam['d_mm']-rel[:,2:]))*400/cam['width_mm']
        projected = projected*[1.,-1.]+[174.5,161.]
        normal = np.asarray(mesh.vertices[0].normal)
        if idx[0]!=0 or normal[1]<.5:
            raise ValueError('Expected front pole')
        data['pupil_px'] = np.round(projected[0],3).tolist()
        data['pole_normal_deg_XY'] = round(math.degrees(math.atan2(normal[0],normal[1])),3)
        data['limbal_diameter_px'] = round(float(np.ptp(projected[:,0])),3)
        data['iris_obscured_top_px'] = round(float(data['top']-projected[:,1].min()),3)
        data['iris_obscured_bottom_px'] = round(float(projected[:,1].max()-data['bottom']),3)
        # Physical separation for a ray meeting the visible globe at each
        # lid boundary. Use a 0.02 px inward offset from the sampled edge.
        gaps = []
        for z in (data['top']+.02,data['bottom']-.02):
            ray = ((u*(ctr-174.5)-v*(z-161.))*(cam['width_mm']/400)-w*cam['d_mm']).normalized()
            hit = trees['Eye.'+side].ray_cast(origin,ray,2.5)[0]
            distance = trees['Body'].find_nearest(hit)[3]
            gaps.append(round(distance*1000.,4))
        data['visible_top_bottom_to_skin_mm'] = gaps
        eyes[side] = data
    eyes['outer_horizontal_px'] = round(eyes['L']['outer'][0]-eyes['R']['outer'][0],2)
    return eyes


result = dict(person='F01',version=scene['version'],frame=1,unit='mm')
result['globe_visible_Z'] = {k:visible_eye(k,x) for k,x in [('R',35.02),('L',-35.38)]}
result['under_ala_Y_at_X10_Z'] = station(lambda z:(10.,218.,z),(0,-1,0),1,1526.,1533.,.5)
result['masseter_width_R_at_Y46.82_Z'] = station(lambda z:(182.,46.82,z),(-1.,0,0),0,1488.,1532.,1.)
a=math.radians(8.15)
c,s=math.cos(a),math.sin(a)
for side,x in [('medial',-16.),('lateral',21.)]:
    result[side+'_arch_Z_local_Y'] = station(lambda y:(126+x*c+y*s,y*c-x*s,-20.),(0,0,1),2,-37.,89.,1.)
if len(args)>1:
    c = json.loads(Path(args[1]).read_text(encoding='utf-8'))
    result['art_head_globe_visible_px'] = registration(c['art_head'])
for k,v in result.items():
    if isinstance(v,dict):
        print(k,{q:b for q,b in v.items() if q!='values'})
with Path(args[0]).open('x',encoding='utf-8') as f:
    f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
