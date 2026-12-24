"""Blender 4.3.2. New SI test pieces only. One point cache per file."""
import bpy as b
import sys, json, time, math, hashlib, struct
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import sqrt, pi, cos, sin, atan2
from array import array

sys.dont_write_bytecode=True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FPS, END, SEED = 30, 61, 731
CATEGORIES = ('disk_soft', 'disk_firm', 'pin', 'pin_off', 'layers', 'layers_off', 'warp', 'weft', 'hair', 'hair_calm', 'hair_free')
def mat(name, color):
    m=b.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.roughness=.76
    return m

def mesh(name, points, faces, color=(.10,.39,.47)):
    me=b.data.meshes.new(name)
    me.from_pydata(points,[],faces)
    me.update()
    ob=b.data.objects.new(name,me)
    b.context.collection.objects.link(ob)
    me.materials.append(mat(name,color))
    return ob

def grid(nx, ny, position, base=0):
    vs=[position(x/(nx-1),y/(ny-1)) for y in range(ny) for x in range(nx)]
    fs=[]
    for y in range(ny-1):
        for x in range(nx-1):
            i=base+y*nx+x
            fs.append((i,i+1,i+1+nx,i+nx))
    return vs,fs

def pin_group(o,ids):
    group=o.vertex_groups.new(name="Support")
    group.add(ids,1.0,"REPLACE")
    return group.name

def set_active(o):
    for obj in b.context.selected_objects: obj.select_set(False)
    o.select_set(True)
    b.context.view_layer.objects.active=o

def collider(o):
    o.name="Obstacle"
    o.data.materials.append(mat("Obstacle",(.235,.263,.29)))
    o.modifiers.new("Contact","COLLISION")
    c=o.collision
    c.thickness_outer=.002
    c.thickness_inner=.001
    c.cloth_friction=4
    return o

def sphere(center,r):
    b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=center)
    o=collider(b.context.object)
    o['r']=r
    return o

def sim(o, pins, bend, self_distance=0):
    m=o.modifiers.new("Dynamics","CLOTH")
    s=m.settings
    s.quality=10
    s.mass=.075
    s.air_damping=.65
    s.tension_stiffness=120
    s.compression_stiffness=s.tension_stiffness
    s.shear_stiffness=8
    s.bending_model='ANGULAR'
    s.bending_stiffness=bend
    s.tension_damping=3
    s.compression_damping=3
    s.shear_damping=2
    s.bending_damping=.5
    if pins:
        s.vertex_group_mass=pin_group(o,pins)
        s.pin_stiffness=1
    c=m.collision_settings
    c.use_collision=True
    c.collision_quality=6
    c.distance_min=.002
    c.self_distance_min=self_distance or .006
    c.use_self_collision=bool(self_distance)
    c.self_friction=4
    pc=m.point_cache
    pc.frame_start=1
    pc.frame_end=END
    pc.frame_step=1
    pc.use_disk_cache=False
    return m

def disk_pos(u,v):
    # Concentric square -> disk. Small, identical geometric perturbation at rim.
    a,h=2*u-1,2*v-1
    if abs(a)+abs(h)<1e-12: return (0,0,.1855)
    if abs(a)>abs(h): r=a; t=(pi/4)*(h/a)
    else: r=h; t=(pi/2)-(pi/4)*(a/h)
    x,y=.150*r*cos(t),.150*r*sin(t)
    phi=atan2(y,x)
    return (x,y,.1855+.00055*r**4*(cos(7*phi)+.45*sin(5*phi)))

def cloth(case):
    info={'case':case,'fps':FPS,'frames':END,'seed':SEED,'pins':[],'split':0}
    if case.startswith('disk'):
        n=33
        v,f=grid(n,n,disk_pos)
        b.ops.mesh.primitive_cylinder_add(vertices=96,radius=.09,depth=.18,location=(0,0,.09))
        collider(b.context.object)
        info.update(grid=[n,n],support={'type':'cylinder','r':.09,'top':.18,'bottom':0})
        info['pins']=[i for i,p in enumerate(v) if math.hypot(p[0],p[1])<=.022]
        bend=3.2 if case=='disk_soft' else 25.
    elif case in ("warp","weft"):
        nx,ny=7,17
        v,f=grid(nx,ny,lambda u,w:(.12*(u-.5),0.,.4-.32*w))
        info.update(grid=[nx,ny],pins=list(range(nx)),loaded_axis=case)
        bend=.5
    elif case in ('pin','pin_off'):
        nx,ny=17,15
        v,f=grid(nx,ny,lambda u,w:(.32*(u-.5), .28*(w-.5), .38))
        center=[0.,0.,.23]
        sphere(center,.095)
        info.update(grid=[nx,ny],pins=list(range(nx)),support={'type':'sphere','center':center,'r':.095})
        bend=.50
    else:
        nx,ny=15,13
        v,f=grid(nx,ny,lambda u,w:(.28*(u-.5),.24*(w-.5),.265))
        a,d=grid(11,9,lambda u,w:(.20*(u-.5),.16*(w-.5),.295),len(v))
        info.update(grid=[nx,ny],upper_grid=[11,9],split=len(v),pins=[i for i in range(len(v)) if i%nx in [0,nx-1]])
        v+=a
        f+=d
        bend=.08
    o=mesh("Specimen",v,f)
    if info['split']:
        o.data.materials.append(mat("Upper",(.9,.31,.12)))
        for p in o.data.polygons:
            if p.vertices[0]>=info['split']:p.material_index=1
    uv=o.data.uv_layers.new(name='Grain')
    for loop in o.data.loops:
        x,y,_=o.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(.5+x/.32,.5+y/.32)
    info.update(warp='+Y',weft='+X',seams=[],layers=2 if info['split'] else 1)
    sim(o,info['pins'],bend,.006 if case=='layers' else .005 if case=='pin' else .002 if case.startswith('disk') else 0)
    if case in ("warp","weft"):
        for loop in o.data.loops:
            x,_,z=o.data.vertices[loop.vertex_index].co
            u,w=.5+x/.12,(.40-z)/.32
            uv.data[loop.index].uv=(u,w) if case=='warp' else (w,1-u)
        info.update(warp='-Z' if case=='warp' else '-X',weft='+X' if case=='warp' else '-Z')
        o.modifiers['Dynamics'].settings.tension_stiffness=65 if case=='warp' else 12
    return o,info

def make(case):
    b.ops.wm.read_factory_settings(use_empty=True)
    b.context.preferences.filepaths.save_version=0
    s=b.context.scene
    s.name="LIVS "+case
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=1
    s.frame_start=1
    s.frame_end=END
    s.render.fps=FPS
    s.gravity=(0,0,-9.81)
    s.frame_set(1)
    if case.startswith('hair'):
        from groom import groom
        o,info=groom(sys.modules[__name__],case)
    else: o,info=cloth(case)
    set_active(o)
    m=o.modifiers['Dynamics']
    info.update(rest=[list(v.co) for v in o.data.vertices],
                faces=[list(p.vertices) for p in o.data.polygons],
                edges=[list(e.vertices) for e in o.data.edges],
                gravity=list(s.gravity),length_unit='m',up='+Z',revision=1,
                cloth={k:getattr(m.settings,k) for k in ('bending_model','mass','quality','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','tension_damping','compression_damping','shear_damping','bending_damping','pin_stiffness')},
                collision={k:getattr(m.collision_settings,k) for k in ('use_collision','distance_min','collision_quality','use_self_collision','self_distance_min','self_friction')})
    o['id']=case
    o['contract']=json.dumps(info,separators=(',',':'))
    s['notes']='LIVS design lab R01 | SI Z-up | clear bake before editing | no production asset'
    return s,o,info

def evaluate(s,o,frame):
    t=time.perf_counter_ns()
    s.frame_set(frame)
    deps=b.context.evaluated_depsgraph_get()
    e=o.evaluated_get(deps)
    coords=[e.matrix_world @ v.co for v in e.data.vertices]
    elapsed=(time.perf_counter_ns()-t)*1e-6
    return coords,elapsed

def intersections(v,fs,split):
    def bvh(faces):
        return BVHTree.FromPolygons(v,faces,all_triangles=False,epsilon=0)
    tree=bvh(fs)
    overlaps=tree.overlap(tree)
    self_hits=sum(i<j and not set(fs[i]).intersection(fs[j]) and (fs[i][0]<split)==(fs[j][0]<split) for i,j in overlaps)
    layer_hits=sum(i<j and (fs[i][0]<split)!=(fs[j][0]<split) for i,j in overlaps) if split else 0
    other=b.data.objects.get('Obstacle')
    obstacle_hits=0
    if other:
        geom=BVHTree.FromObject(other,b.context.evaluated_depsgraph_get())
        local=other.matrix_world.inverted()
        obstacle_hits=len(BVHTree.FromPolygons([local@p for p in v],fs).overlap(geom))
    return [self_hits,layer_hits,obstacle_hits]

def measure(s,o,info,case,stage,out):
    n=info['frames']
    m=o.modifiers['Dynamics']
    pc=m.point_cache
    if stage in ('reopen','extract') and not pc.is_baked: raise ValueError("Missing embedded bake")
    data={}
    stream=bytearray()
    details=[]
    # Walk the saved bake backwards once. The solver is not stepped forward in this path.
    order=list(range(1,n+1))
    if stage in ('reopen','extract'): order.reverse()
    for i in order:
        vs,ms=evaluate(s,o,i)
        values=[k for p in vs for k in p]
        if not all(map(math.isfinite,values)):raise ValueError("nonfinite")
        raw=struct.pack('<%df'%len(values),*values)
        hits=intersections(vs,info['faces'],info['split'])
        if i==1 and any(hits):raise ValueError(('initial intersection',hits))
        d=dict(frame=i,ms=round(ms,6),hits=hits,hash=hashlib.sha256(raw).hexdigest())
        if case.startswith('hair'):
            from groom import hair_frame
            d.update(hair_frame(vs,info))
        data[i]=(raw,d)
    for i in sorted(data):
        raw,detail=data[i]
        stream+=raw
        details.append(detail)
    summary={'case':case,'stage':stage,'blender':b.app.version_string,'cache_before_save':pc.info,'order':'descending' if stage in ('reopen','extract') else 'ascending','points':len(vs),'frames':n,'sha256':hashlib.sha256(stream).hexdigest(),'details':details}
    if stage=='build':
        with b.context.temp_override(scene=s,active_object=o,point_cache=pc):
            assert 'FINISHED' in b.ops.ptcache.bake_from_cache()
        assert pc.is_baked
        s.frame_set(1)
        b.ops.wm.save_as_mainfile(filepath=str(out/'assets'/f'{case}.blend'),compress=True)
        (out/'contract'/f'{case}.json').write_text(json.dumps(info,separators=(',',':'))+'\n')
        (out/'raw'/f'{case}.f32').write_bytes(stream)
    else:
        original=json.loads((out/'contract'/f'{case}.json').read_text())
        assert json.loads(json.dumps(info))==original
        if stage=='extract':(out/'raw'/f'{case}.f32').write_bytes(stream)
        before=(out/'raw'/f'{case}.f32').read_bytes()
        summary['max_abs_m']=max(abs(a-b) for a,b in zip(array('f',stream),array('f',before)))
        summary['byte_equal']=stream==before
        if not summary['byte_equal']:
            (out/'raw'/f'{case}.{stage}.f32').write_bytes(stream)
    if stage=='extract':
        summary.pop('byte_equal')
        summary.pop('max_abs_m')
    summary['is_baked']=pc.is_baked
    (out/'raw'/f'{case}.{stage}.json').write_text(json.dumps(summary))
    print("LAB",case,stage,summary['sha256'],pc.info,'bounds',min(z[2] for z in vs),max(z[2] for z in vs),'maxHits',list(map(max,zip(*(q['hits'] for q in details)))),'step ms',round(sum(q['ms'] for q in details)/n,2),'max error',summary.get('max_abs_m','-'),flush=True)

def main():
    stage,case,path=sys.argv[sys.argv.index('--')+1:]
    if case not in CATEGORIES or stage not in ('build','reopen','repeat','extract'): raise ValueError()
    out=Path(path).resolve()
    for sub in ['assets','contract','raw']:(out/sub).mkdir(parents=True,exist_ok=True)
    if stage in ('reopen','extract'):
        b.ops.wm.open_mainfile(filepath=str(out/'assets'/f'{case}.blend'),load_ui=False,use_scripts=False)
        s,o=b.context.scene,b.data.objects['Specimen']
        info=json.loads(o['contract'])
    else:
        if stage=='build' and (out/'assets'/f'{case}.blend').exists():raise FileExistsError(case)
        s,o,info=make(case)
    measure(s,o,info,case,stage,out)
if __name__=='__main__': main()
