"""Headless Cycles photography of baked originals and CPU states. Never resaves a .blend."""
import sys, bpy as b, csv, json, struct, hashlib, time
from mathutils import Vector
from pathlib import Path as P

HOME=P(__file__).resolve().parents[1]
V=Vector
CASES=('pin','layers','layers_off','disk_soft','disk_firm','hair','hair_free','hair_calm','warp','weft','pin_off')
ANGLES={'front':(0,-1,0),'back':(0,1,0),'left':(-1,0,0),'right':(1,0,0),'top':(0,0,1),'bottom':(0,0,-1)}
AQUA=(.019,.234,.267); CORAL=(.73,.14,.027); ROCK=(.095,.135,.165); BRASS=(.79,.40,.095)
GRAY=(.43,.43,.43)
def mat(label,col):
    m=b.data.materials.new(label)
    m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*col,1.)
    node.inputs['Roughness'].default_value=.68
    return m

def use_mat(obj,m):
    obj.data.materials.clear()
    obj.data.materials.append(m)
def geo(name,v,faces,m):
    me=b.data.meshes.new(name)
    me.from_pydata(v,[],faces)
    me.update()
    ob=b.data.objects.new(name,me)
    b.context.collection.objects.link(ob)
    use_mat(ob,m)
    return ob

def camera(s,target,direction,width):
    data=b.data.cameras.new('Orthographic')
    data.type='ORTHO'
    data.clip_start=.005
    data.clip_end=12
    data.ortho_scale=width
    cam=b.data.objects.new('Reference camera',data)
    s.collection.objects.link(cam)
    s.camera=cam
    def move(d):
        cam.location=V(target)+V(d).normalized()*1.7
        cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler()
        b.context.view_layer.update()
    move(direction)
    return move

def lighting(s,target,res,samples):
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=samples
    s.cycles.seed=731
    s.cycles.max_bounces=3
    s.cycles.diffuse_bounces=1
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    s.render.resolution_x=res
    s.render.resolution_y=res
    s.render.resolution_percentage=100
    s.render.film_transparent=False
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=12
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    w=b.data.worlds.new('Softbox')
    s.world=w;w.use_nodes=True
    bg=w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.80,.86,.90,1)
    bg.inputs['Strength'].default_value=.48
    # Separate the photographic backdrop from the illumination, identical across trials.
    g=w.node_tree
    ray=g.nodes.new('ShaderNodeLightPath')
    backdrop=g.nodes.new('ShaderNodeBackground')
    backdrop.inputs['Color'].default_value=(.87,.925,.96,1.)
    backdrop.inputs['Strength'].default_value=1.55
    mix=g.nodes.new('ShaderNodeMixShader')
    for socket,source in enumerate((ray.outputs['Is Camera Ray'],bg.outputs[0],backdrop.outputs[0])):
        g.links.new(source,mix.inputs[socket])
    g.links.new(mix.outputs[0],g.nodes.get('World Output').inputs[0])
    for loc,power,size,tint in [((-.42,-.42,.65),9.,.44,(1,.91,.83)),((.42,.34,.5),6.,.32,(.87,.95,1.))]:
        l=b.data.lights.new('Window','AREA')
        l.shape='DISK';l.size=size;l.energy=power;l.color=tint
        ob=b.data.objects.new('Light',l)
        s.collection.objects.link(ob)
        ob.location=V(target)+V(loc)
        ob.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler()
    return w

def shot(s,p,kind,frame,view,fp,identity):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():return
    s.render.filepath=str(p)
    start=time.perf_counter()
    b.ops.render.render(write_still=True)
    m=s.camera.matrix_world
    rec=dict(case=kind,frame=frame,view=view,samples=s.cycles.samples,ortho_m=s.camera.data.ortho_scale,
             camera_to_world=[round(x,8) for row in m for x in row],source_sha=identity,
             output_sha=hashlib.sha256(p.read_bytes()).hexdigest(),seconds=round(time.perf_counter()-start,4))
    print(json.dumps(rec,separators=(',',':')),file=fp,flush=True)
    print('SHOT',kind,frame,view,rec['seconds'],flush=True)

def baked(case,folder,mode,fp):
    root=HOME/'assets'/f'{case}.blend'
    asset=hashlib.sha256(root.read_bytes()).hexdigest()
    rows=list(csv.DictReader(open(HOME/'evidence/authoring.csv')))
    assert asset==next(r['asset_sha256'] for r in rows if r['case']==case)
    hashes={int(r['frame']):r['reopen'] for r in csv.DictReader(open(HOME/'evidence/frame_hashes.csv')) if r['case']==case}
    b.ops.wm.open_mainfile(filepath=str(root),use_scripts=False,load_ui=False)
    s=b.context.scene
    o=b.data.objects['Specimen']
    assert o.modifiers['Dynamics'].point_cache.is_baked
    mono=mode=='gray'
    if case.startswith('disk'):target,d,width=(0,0,.13),(.62,-1,.56),.368
    elif case.startswith('hair'):target,d,width=(.005,0,.337),(.12,-1,.195),.659
    elif case.startswith('pin'):target,d,width=(0,-.053,.26),(.78,-1,.58),.565
    elif case.startswith('layers'):target,d,width=(0,0,.257),(.47,-1,.38),.411
    else:target,d,width=(0,0,.24),(0,-1,.08),.393
    if mode=='test':frames=[30 if case=='hair' else 61]
    elif mono:frames=[30 if case.startswith('hair') else 61]
    elif case in ('warp','weft','pin_off'):frames=[1,4,31,61]
    elif case=='layers_off':frames=[1,3,4,5,6,61]
    else:frames=range(1,62)
    lighting(s,target,576 if not mono else 384,18 if not mono else 16)
    move=camera(s,target,d,width)
    m0=mat('Inspection base',GRAY if mono else AQUA)
    m1=mat('Secondary',GRAY if mono else CORAL)
    mr=mat('Support',(.24,.24,.24) if mono else ROCK)
    if case.startswith('hair'):
        use_mat(b.data.objects['Guides'],mat('Guide',(.11,.11,.11) if mono else (.012,.10,.13)))
        use_mat(b.data.objects['Followers'],mat('Follower',(.27,.27,.27) if mono else (.58,.17,.042)))
        use_mat(b.data.objects['Carrier'],mr)
        # Inspection diameter only. No vertex, offset, cache or saved asset is changed.
        for key in ('Guides','Followers'):
            for point in b.data.objects[key].data.attributes['radius'].data:
                point.value*=2.6
    else:
        o.data.materials[0]=m0
        if len(o.data.materials)>1:o.data.materials[1]=m1
        for poly in o.data.polygons:poly.use_smooth=True
    if 'Obstacle' in b.data.objects:
        ob=b.data.objects['Obstacle']
        use_mat(ob,mr)
        if not case.startswith('disk'):
            for poly in ob.data.polygons:poly.use_smooth=True
    for i in frames:
        s.frame_set(i)
        e=o.evaluated_get(b.context.evaluated_depsgraph_get())
        xyz=[a for v in e.data.vertices for a in (e.matrix_world@v.co)]
        assert hashlib.sha256(struct.pack('<%df'%len(xyz),*xyz)).hexdigest()==hashes[i]
        if mono:
            for angle,orientation in ANGLES.items():
                move(orientation)
                shot(s,folder/case/(angle+'.png'),case,i,angle,fp,asset)
        else:
            shot(s,folder/case/f'{i:03d}.png',case,i,'oblique',fp,asset)

def main():
    mode,out,*cases=sys.argv[sys.argv.index('--')+1:]
    out=P(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    with (out/(mode+'.jsonl')).open('a') as fp:
        for case in cases:
            if case not in CASES:raise ValueError(case)
            baked(case,out,mode,fp)
if __name__=='__main__':main()
