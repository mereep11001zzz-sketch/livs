"""Headless H02. Generate real .blend files with editable keys and layered masks."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
from motion import *
from look import dress
from audit import writejson,writecsv,dec,build_tree,contact,surface,summarize,norm
from sweep import variants

def array(obj,attr='co'):
    data=obj.data.vertices
    out=np.empty(len(data)*3,dtype=np.float32)
    data.foreach_get(attr,out)
    return out.reshape(-1,3)

def rig(person,recipe,moving=False,n=FINE,hood=None):
    if hood is not None and (moving or recipe!='partial'):
        raise ValueError('Hood redistribution is a static partial-only trial')
    sc=setup()
    v,ids,eyes=pair(person,recipe,n,hood=hood)
    anchor=pair(person,recipe,n)[0] if hood is not None else None
    actors=dress(v,ids,eyes,mesh,material,anchor)
    coll=bpy.data.collections.new("H02.L2 | reveal for dissection")
    sc.collection.children.link(coll)
    coll.hide_render=coll.hide_viewport=True
    for ix,(side,e) in zip(ids,eyes.items()):
        for name,(coords,faces) in layers(e,v[ix],anterior=hood is not None).items():
            tag=name+'.'+side
            mat=bpy.data.materials.get('Layer.'+name) or material('Layer.'+name,SWATCH[name])
            actors[tag]=mesh(tag,coords,faces,mat,coll)
    for tag,obj in actors.items():
        obj['region']='H02'
        obj['adult']=person
        obj['anatomical_side']=tag.split('.')[-1] if tag[-1] in SIDES else 'both'
        obj['layer']='support proxy' if obj.name in coll.objects else 'external'
    for i,side in enumerate(SIDES):
        for lab,a,b in [('Rim',0,1),('Lip',1,6),('Plate bed',6,15),('Fold',15,16),('Return',16,30),
                        ('Orbit transition',30,band(45)),('Fixed crop',ids.shape[1]-9,ids.shape[1])]:
            group=actors['H02.Surface'].vertex_groups.new(name=side+' | '+lab)
            group.add(ids[i,a:b].ravel().tolist(),1.,'REPLACE')
    lighting()
    for label in SHOTS:
        shot(sc,label)
    sc.camera=bpy.data.objects['H02.front']
    sc['subject']=person
    sc['input']=json.dumps(recipe,sort_keys=True)
    sc['chart']='H02.surface.v1'
    sc['ring_points']=n
    sc['rest_digest']=digest(v)
    sc['motion']=moving
    if hood is not None:
        sc['hood_profile']=json.dumps(hood)
        bpy.data.texts.new('H02.hood.json').write(json.dumps(dict(transition=hood,anterior=True)))
    info=bpy.data.texts.new("H02.study.json")
    info.write(json.dumps(dict(person=person,model=STUDY[person],edit=expand(recipe),layer=SCULPT[person],
                               chart=sc['chart'],units='mm constructed',timeline=TIME if moving else None),indent=2))
    if moving:
        bind(sc,person,recipe,actors,n)
    sc.render.resolution_x,sc.render.resolution_y=1200,576
    sc.cycles.samples=48
    sc.render.filepath='//renders/H02-'
    bpy.context.view_layer.objects.active=actors['H02.Surface']
    actors['H02.Surface'].select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.region_3d.view_perspective='CAMERA'
            sp.shading.type='SOLID'
            sp.shading.light='STUDIO'
            sp.shading.color_type='VERTEX'
            sp.overlay.show_overlays=False
    bpy.context.view_layer.update()
    return sc,actors

def save_original(path,person,recipe,moving):
    t=time.monotonic()
    sc,actors=rig(person,recipe,moving)
    build=time.monotonic()-t
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    t=time.monotonic()
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    print('SOURCE',path.name,len(actors),sum(len(o.data.vertices) for o in actors.values()),sc['rest_digest'],
          'generate_s',dec(build),'save_s',dec(time.monotonic()-t),'size',path.stat().st_size,flush=True)

def load_source(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    if sc['chart']!='H02.surface.v1':
        raise ValueError('wrong study')
    return sc

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('job',choices=['orig','expose','verify','axes','proof'])
    parser.add_argument('--persons',nargs='+',default=SUBJECTS)
    parser.add_argument('--cases',nargs='+',default=['base'])
    parser.add_argument('--source',type=Path)
    parser.add_argument('--shots',nargs='+',default=['front','detail'])
    parser.add_argument('--res',type=int,nargs=2,default=[840,400])
    parser.add_argument('--samples',type=int,default=16)
    parser.add_argument('--frames',nargs='+',type=int,default=[1])
    parser.add_argument('--mode',choices=['edit','still','animate','layers'],default='edit')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder=args.out.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    for person in args.persons:
        if args.job=='axes':
            from shoot import render_axes
            render_axes(person,folder,args,rig)
            continue
        for tag in args.cases:
            name=person+'-'+tag
            if tag not in STUDY['recipes']:
                raise ValueError(tag)
            if args.job=='orig':
                moving=args.mode=='animate' or (args.mode=='edit' and tag in ('base','mix','mono'))
                save_original(folder/(name+'.blend'),person,tag,moving)
                continue
            filename=(args.source.resolve() if args.source else folder)/(name+'.blend')
            sc=load_source(filename)
            assert (sc['subject'],json.loads(sc['input']))==(person,tag)
            if args.job=='expose':
                for frame in args.frames:
                    sc.frame_set(frame)
                    for camera in args.shots:
                        capture(sc,folder/(f'{name}-{camera}-{frame:03d}.png'),camera,args.res,args.samples)
            if args.job=='verify':
                from examine import inspect
                inspect(sc,folder,name,fast=args.mode=='still')
            if args.job=='proof':
                from shoot import proof
                proof(sc,folder,name,args)
    print('PEAK_RSS_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)

if __name__=='__main__':
    main()
