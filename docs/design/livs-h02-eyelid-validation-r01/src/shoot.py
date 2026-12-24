"""Fixed shot list. Raw, unretouched Cycles renders of evaluated geometry."""
from scene import *
from sweep import variants
from audit import writecsv,dec
from examine import manifest
from edit import token
from support import SWATCH
from motion import TIME

def dissection(sc,globe=True):
    coll=bpy.data.collections['H02.L2 | reveal for dissection']
    coll.hide_render=coll.hide_viewport=False
    for o in sc.objects:
        if o.type=='MESH':
            o.hide_render=not (o.name.endswith('.L') and
                                (o.name.split('.')[0] in SWATCH or (globe and o.name=='Globe.L')))
    bpy.context.view_layer.update()

def proof(sc,folder,name,args):
    rec=json.loads(sc['input'])
    sc.frame_set(1)
    def snap(label,cam,res=(840,400),spp=16):
        capture(sc,folder/(name+'-'+label+'.png'),cam,res,spp)
    if args.mode=='layers':
        return layers_only(sc,snap)
    if args.mode=='animate':
        if not sc['motion']:
            raise ValueError('non-animated file')
        sc.render.use_persistent_data=True
        for frame in range(1,TIME['frames']+1):
            sc.frame_set(frame)
            snap(f'{frame:03d}','front',args.res,args.samples)
        return
    if args.mode=='still':
        for frame in (1,12,14,37,63,96):
            sc.frame_set(frame)
            snap(f'pose{frame:03d}','front',(640,304),12)
        return
    snap('front','front')
    if rec!='one':
        snap('detail','detail')
    if rec in ('mono','partial','base','mix'):
        snap('oblique','oblique')
        snap('slope','slope')
        snap('profile','profile',(756,504),20)
    if rec!='base':
        return
    for cam in ('reverse','other','up','down','back'):
        res={'other':(756,504),'back':(864,540)}.get(cam,(840,400))
        snap(cam,cam,res,20)
    sc.frame_set(14)
    snap('closed-detail','detail')
    sc.frame_set(1)
    # Alternate real illumination; no change to any material or the subject.
    key=sc.objects['Key']
    pos=key.location.copy()
    key.location=(-154.,-85.,72.)
    aim(key,(0,-14,0))
    snap('rake','front',(840,400),24)
    key.location=pos
    aim(key,(0,-14,0))
    clay=material('Reference clay',(.36,.33,.31))
    for o in sc.objects:
        if o.name.startswith(('Lashes.','Brow.','Locks.')):
            o.hide_render=True
    bpy.context.view_layer.material_override=clay
    for cam in ('front','oblique','detail'):
        snap('clay-'+cam,cam,(840,400),12)
    bpy.context.view_layer.material_override=None
    layers_only(sc,snap)

def layers_only(sc,snap):
    dissection(sc)
    snap('layers','slope',(780,520),20)
    dissection(sc,False)
    snap('layers-only','detail',(780,520),20)

def render_axes(person,folder,args,rig):
    rows=[]
    for label,cfg in variants():
        if label not in ('base','mix') and not label.startswith('E'):
            continue
        if args.cases!=['base'] and label.split('-')[0] not in args.cases:
            continue
        t=time.perf_counter()
        sc,actors=rig(person,cfg)
        meta=manifest(sc)
        generated=time.perf_counter()-t
        axis=label[:3]
        views=['detail']
        if label=='base':
            views+=['brow','profile','slope','layer']
        elif axis in ('E28','E29'):
            views=['brow']
        elif axis in ('E04','E05','E18','E19'):
            views+=['profile']
        elif axis in ('E08','E20','E21','E27','E30'):
            views+=['slope']
        elif axis in ('E01','E22','E23','E24'):
            views+=['layer']
        row=dict(subject=person,case=label,mesh=sc['rest_digest'],geometry_and_nodes=token(meta),build_and_manifest_s=dec(generated))
        for view in views:
            shot_id={'brow':'detail','layer':'slope'}.get(view,view)
            if view=='layer':
                dissection(sc,globe=False)
            res=(args.res[0],args.res[0]) if view=='brow' else args.res
            fn=person+'-'+label+'-'+view+'.png'
            t=time.perf_counter()
            capture(sc,folder/fn,shot_id,res,args.samples)
            rows.append(dict(**row,view=view,render_s=dec(time.perf_counter()-t),image=fn))
        writecsv(folder/(person+'-renders.csv'),rows)
