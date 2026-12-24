"""Four experimental fibers on a flat carrier, sampled from animated ribbon rails."""
import bpy as b
from mathutils import Vector
from math import cos,sin,pi,sqrt
import random
N=25
ROOTS=(-.18,-.06,.06,.18)
WIDTH=.005
Z=.52
SHIFT=[(1,0.),(14,0.),(22,.06),(31,.06),(39,-.028),(48,0.),(61,0.)]
WIND=[(1,0.),(20,0.),(25,900.),(33,900.),(37,-680.),(44,-680.),(49,0.),(61,0.)]

def animate(obj,prop,keys,vec=False):
    for frame,x in keys:
        setattr(obj,prop,(x,0.,0.) if vec else x)
        obj.keyframe_insert(prop,frame=frame)
    for fc in obj.id_data.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'

def attr(geo,name,kind,domain,values):
    a=geo.attributes.new(name,kind,domain)
    for d,v in zip(a.data,values):
        if kind.startswith('FLOAT') and kind!='FLOAT':d.vector=v
        else:d.value=v

def attach_curves(obj,proxy):
    # Index lookup of both simulated ribbon rails in the CURVES object's frame.
    g=b.data.node_groups.new('Physical guide midpoints / v1','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        g.interface.new_socket(name="Geometry",in_out=direction,socket_type='NodeSocketGeometry')
    def node(kind,x,y):
        n=g.nodes.new(kind);n.location=(x,y)
        return n
    def wire(a,slot,v,t):g.links.new(a.outputs[slot],v.inputs[t])
    inp=node("NodeGroupInput",-520,480)
    out=node("NodeGroupOutput",750,300)
    pos=node('GeometryNodeInputPosition',-860,-180)
    source=node('GeometryNodeObjectInfo',-880,170)
    source.transform_space='RELATIVE'
    source.inputs['Object'].default_value=proxy
    add=node('ShaderNodeVectorMath',-110,90)
    add.operation='ADD'
    for i,label in enumerate(['rail_a','rail_b']):
        field=node("GeometryNodeInputNamedAttribute",-660,-200-250*i)
        field.data_type='INT'
        field.inputs['Name'].default_value=label
        get=node("GeometryNodeSampleIndex",-395,150-390*i)
        get.data_type='FLOAT_VECTOR'
        get.domain='POINT'
        wire(source,'Geometry',get,'Geometry')
        wire(pos,'Position',get,'Value')
        wire(field,'Attribute',get,'Index')
        wire(get,'Value',add,i)
    half=node('ShaderNodeVectorMath',85,90)
    half.operation='SCALE'
    half.inputs['Scale'].default_value=.5
    wire(add,0,half,0)
    off=node("GeometryNodeInputNamedAttribute",75,-180)
    off.data_type='FLOAT_VECTOR'
    off.inputs['Name'].default_value='fiber_offset'
    setpos=node('GeometryNodeSetPosition',470,320)
    wire(inp,'Geometry',setpos,'Geometry')
    wire(half,0,setpos,'Position')
    wire(off,'Attribute',setpos,'Offset')
    # Convert evaluated splines via a typed node. Straight edges match the measured chords.
    poly=node('GeometryNodeCurveSplineType',680,300)
    poly.spline_type='POLY'
    out.location=(915,300)
    wire(setpos,'Geometry',poly,'Curve')
    wire(poly,'Curve',out,'Geometry')
    obj.modifiers.new('Read simulated rails','NODES').node_group=g

def lines(lib,carrier,proxy,paths,followers,info):
    rng=random.Random(lib.SEED)
    name='Followers' if followers else 'Guides'
    data=b.data.hair_curves.new(name)
    obj=b.data.objects.new(name,data)
    b.context.collection.objects.link(obj)
    obj.parent=carrier
    data.surface=carrier
    data.surface_uv_map='CarrierUV'
    mapping=[];uv=[];ids=[];p=[];a=[];offset=[];radii=[]
    for idx,path in enumerate(paths):
        for k in range(followers or 1):
            dx,dy=(rng.uniform(-.00145,.00145),rng.uniform(-.0012,.0012)) if followers else (0.,0.)
            uv.append((.5+(ROOTS[idx]+dx)/.48,.5+dy/.09))
            ids.append(idx+101)
            mapping.append(dict(id=(1001+len(mapping) if followers else idx+101),guide_id=idx+101,uv=uv[-1]))
            for j,c in enumerate(path):
                t=j/(N-1)
                q=(dx*(1+t*.5),dy*(1+t*.5),0.)
                p.append(Vector(c)+Vector(q))
                a.append((idx*N+j)*2)
                offset.append(q)
                radii.append((.00025 if followers else .00075)*(1-.7*t))
    info[name]=mapping
    data.add_curves([N]*len(mapping))
    for d,co in zip(data.points,p):d.position=co
    attr(data,'guide_id','INT','CURVE',ids)
    attr(data,'fiber_id','INT','CURVE',[x['id'] for x in mapping])
    attr(data,'surface_uv_coordinate','FLOAT2','CURVE',uv)
    attr(data,'rail_a','INT','POINT',a)
    attr(data,'rail_b','INT','POINT',[idx+1 for idx in a])
    attr(data,'fiber_offset','FLOAT_VECTOR','POINT',offset)
    attr(data,'radius','FLOAT','POINT',radii)
    data.materials.append(lib.mat(name,(.94,.33,.12) if followers else (.055,.24,.3)))
    attach_curves(obj,proxy)

def groom(lib,case):
    wind_keys=WIND if case!='hair_calm' else [(t,0.) for t,_ in WIND]
    info=dict(case=case,fps=lib.FPS,frames=lib.END,seed=lib.SEED,split=0,root_z=Z,
              samples=N,rail_width=WIDTH,support_x=SHIFT,wind_x=wind_keys,roots=[])
    board=lib.mesh("Carrier",[(-.24,-.045,Z),(.24,-.045,Z),(.24,.045,Z),(-.24,.045,Z)],[(3,2,1,0)],(.14,.27,.32))
    uv=board.data.uv_layers.new(name="CarrierUV")
    for loop in board.data.loops:
        x,y,_=board.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(.5+x/.48,.5+y/.09)
    animate(board,'location',SHIFT,True)
    paths=[]
    v=[];f=[];pins=[]
    for gid,x in enumerate(ROOTS):
        L=.24 if gid<2 else .37
        turns=(1.5 if gid<2 else 2.25) if gid%2 else 0.
        R=.016 if turns else 0.
        da=2*pi*turns/(N-1)
        dz=sqrt((L/(N-1))**2-(2*R*sin(da/2))**2)
        path=[(x+R*sin(j*da),R*(1-cos(j*da)),Z-j*dz) for j in range(N)]
        paths.append(path)
        info['roots'].append(dict(id=101+gid,label=('short' if gid<2 else 'long')+('_curl' if R else '_straight'),length=L,diameter_m=.000075,turns=turns,radius_m=R,generation=1,segments=[[0,L,'dry-untreated']],rest=path))
        pins+=list(range(len(v),len(v)+4))
        for j,(cx,cy,cz) in enumerate(path):
            i=len(v)
            v.extend([(cx,cy-WIDTH/2,cz),(cx,cy+WIDTH/2,cz)])
            if j: f.append((i-2,i-1,i+1,i))
    info['pins']=pins
    center=[.113,.008,.275]
    info['support']=dict(type='sphere',center=center,r=.042)
    lib.sphere(center,.042)
    o=lib.mesh('Specimen',v,f)
    o.display_type="WIRE"
    o.hide_render=True
    h=o.modifiers.new("Support motion","HOOK")
    h.object=board
    h.vertex_indices_set(pins)
    h.matrix_inverse=board.matrix_world.inverted() @ o.matrix_world
    cl=lib.sim(o,pins,.24)
    cl.collision_settings.use_collision=case!="hair_free"
    cl.settings.mass=.035
    cl.settings.air_damping=.42
    cl.settings.quality=14
    cl.settings.tension_stiffness=85.
    cl.settings.compression_stiffness=85.
    b.ops.rigidbody.world_add()
    b.context.scene.rigidbody_world.enabled=False
    b.ops.object.effector_add(type='WIND',location=(-.5,0,.34),rotation=(0,pi/2,0))
    wind=b.context.object
    wind.name="Air"
    wind.field.noise=0.
    wind.field.seed=lib.SEED
    animate(wind.field,'strength',wind_keys)
    lines(lib,board,o,paths,0,info)
    lines(lib,board,o,paths,8,info)
    b.context.scene.frame_set(1)
    return o,info

def hair_frame(vs,info):
    dg=b.context.evaluated_depsgraph_get()
    board=b.data.objects['Carrier'].evaluated_get(dg)
    mx=board.matrix_world
    out=dict(shift=mx.translation.x,wind=b.data.objects['Air'].evaluated_get(dg).field.strength)
    for name in ['Guides','Followers']:
        ob=b.data.objects[name].evaluated_get(dg)
        assert len(ob.data.curves)==len(info[name])
        roots=error=0.
        center=Vector(info['support']['center'])
        nearest=1.e9
        for i,mp in enumerate(info[name]):
            u,v=mp['uv']
            target=mx@Vector(((u-.5)*.48,(v-.5)*.09,Z))
            roots=max(roots,(ob.matrix_world@ob.data.points[i*N].position-target).length)
            for j in range(N):
                k=i*N+j
                vertex=ob.matrix_world@ob.data.points[k].position
                if j:
                    edge=vertex-last
                    t=max(0.,min(1.,(center-last).dot(edge)/max(edge.length_squared,1e-20)))
                    nearest=min(nearest,(last+edge*t-center).length-info['support']['r'])
                last=vertex
                l=2*((mp['guide_id']-101)*N+j)
                aim=(vs[l]+vs[l+1])*.5+ob.data.attributes['fiber_offset'].data[k].vector
                error=max(error,(vertex-aim).length)
        out[name+'_binding_m']=error
        out[name+'_root_m']=roots
        out[name+'_gap_m']=nearest
        if b.context.scene.frame_current==1 and nearest<.004:
            raise ValueError('Insufficient initial display clearance')
    return out
