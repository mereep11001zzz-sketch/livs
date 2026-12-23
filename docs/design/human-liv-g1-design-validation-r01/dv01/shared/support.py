"""Interior feasibility probes for the same neutral body in Blender. Proposed paths, not solids or rigs."""
from pathlib import Path
import json, sys
import numpy as np
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cut import table, json_save, roundvec, unit
from optic import vec, PUPILS

class Surface:
    def __init__(self,scene):
        scene.frame_set(1)
        self.ob=scene.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
        self.to=self.ob.matrix_world
        self.back=self.to.inverted_safe()
        assert np.allclose(np.linalg.svd(np.array(self.to)[:3,:3],compute_uv=False),1,atol=.0001)
    def query(self,point):
        a=self.back@Vector(vec(point)*.001)
        hit,loc,no,i=self.ob.closest_point_on_mesh(a)
        if not hit:raise ValueError(point)
        mm=1000.*(a-loc).length
        # The nearest face normal alone is ambiguous on edges. Use independent first exits.
        votes=0
        for u in [(1,.1881,.101),(-.206,-.921,-.052),(.231,-.331,.69)]:
            d=Vector(u).normalized()
            ok,ph,n,idx=self.ob.ray_cast(a,d,distance=4)
            votes+=int(ok and n.dot(d)>0)
        return (mm if votes>=2 else -mm),np.array(self.to@loc)*1000
    def ray(self,point,direction):
        a=self.back@Vector(vec(point)*.001)
        d=self.back.to_3x3()@Vector(unit(direction))
        hit,loc,no,i=self.ob.ray_cast(a,d,distance=4)
        if not hit:return None
        return np.array(self.to@loc)*1000.
    def radial(self,point,direction):
        q=self.ray(point,direction)
        return float(np.linalg.norm(q-point)) if q is not None else 0.

def lerp(a,b,f):return a+(b-a)*f
def trunk_translation(lm):
    # The same control axes used in natural stance; update proposals when the trunk moves
    # relative to the ankle origin. No interpolation of an earlier mesh.
    jj=lm['joints']
    base=[-3,-30,-25,-19,14] if jj['skull'][2]>1610 else [-1,-18,-19,-1,11]
    controls=[vec(jj[n]) for n in ('pelvis','lumbar','thorax','neck','skull')]
    z=[a[2] for a in controls]
    delta=[a[1]-b for a,b in zip(controls,base)]
    return lambda level:float(np.interp(level,z,delta))

def pathdata(pid,lm,surf):
    male=pid=='M01'
    j={k:vec(v) for k,v in lm['joints'].items()}
    f={k:vec(v) for k,v in lm['face'].items() if v is not None}
    dy=trunk_translation(lm)
    pairs=[]
    def add(name,kind,cp,points,provenance='placement proposal'):
        coords=vec(points);assert coords.ndim==2 and coords.shape[1]==3 and len(coords)>=2
        pairs.append(dict(name=name,layer=kind,sections=cp,points=[roundvec(p) for p in coords],basis=provenance))
    # A vertebral sequence is a centreline proposal, not the external midpoint of an old guide.
    ze=float(np.mean([f[p][2] for p in PUPILS]))
    zn,zt,zw,zp=(j[k][2] for k in ('neck','thorax','lumbar','pelvis'))
    zs=j['shoulder.R'][2]
    ao=vec([0,dy(ze)-7,ze-(62 if male else 58)])
    c7=vec([0,dy(zn)-31,zs+(70 if male else 60)])
    sternum=vec([0,surf.radial([0,0,zs],[0,1,0])*.73,zs-8])
    spine=[ao,lerp(ao,c7,.4)+[0,8,0],c7,[0,dy(zt)-(50 if male else 41),zt],
           [0,dy((zt+zw)*.5)-(46 if male else 42),(zt+zw)*.5],j['lumbar'],j['pelvis']+[0,-34,29],j['pelvis']+[0,-46,-50]]
    add('axis.spine','axis','CP01/03/05/06/07/08',spine)
    # Lobes and cavities are NOT modelled. These are alternative datum and passage locations.
    add('passage.air','passage','CP02/03/05',[[0,71+dy(ze),ze-53],[0,34+dy(ze-67),ze-67],[0,21+dy(zn),zn],[0,15+dy(zs),zs],[0,dy(.48*zs+.52*zt),.48*zs+.52*zt]])
    add('passage.food','passage','CP02/03/05/06/07',[[0,61+dy(ze),f['lip_contact_mid'][2]],[0,9+dy(ze-110),ze-110],
        [0,2+dy(zn),zn],[0,-4+dy(zs),zs],[0,-15+dy(zt),zt],[-14,-9+dy(lerp(zt,zw,.45)),lerp(zt,zw,.45)],[-43,8+dy(lerp(zt,zw,.6)),lerp(zt,zw,.6)]])
    add('axis.sternum','axis','CP04/05',[sternum,sternum+[0,6,-36],
        [0,surf.radial([0,0,zt-60],[0,1,0])*.70,zt-60]])
    # Twelve indexed thoracic levels. The lower floating paths do not join the sternum.
    for sign,side,sk in [(1,'R','screen_left'),(-1,'L','screen_right')]:
        def jj(k):return j[k+'.'+side]
        def addside(name,kind,cp,pts,basis='placement proposal'):add(name+'.'+side,kind,cp,pts,basis)
        shoulder,elbow,wrist,palm,hip,knee,ankle,toe=map(jj,['shoulder','elbow','wrist','palm','hip','knee','ankle','toe'])
        turn=f.get('jaw_turn_'+sk,vec([sign*60,28,f['chin_tip'][2]+35]))
        tm=vec([sign*(54 if male else 49),dy(ze)+(18 if male else 21),ze-33])
        ramus=vec([.84*turn[0],turn[1]-11,turn[2]+5])
        sym=f['chin_tip']+[0,-18,15]
        addside('axis.jaw','axis','CP02',[tm,lerp(tm,ramus,.55)+[0,-3,0],ramus,
                lerp(ramus,sym,.42)+[sign*9,5,-2],lerp(ramus,sym,.76)+[sign*4,4,0],sym])
        addside('axis.zygoma','axis','CP02',[tm+[0,1,13],[sign*(60 if male else 54),55+dy(ze),ze-17],
                [sign*(43 if male else 40),73+dy(ze),ze-24]])
        addside('axis.cranialBase','axis','CP01/02',[ao,tm+[0,1,10]])
        cheek=f['cheek_outline_'+sk]
        commiss=f['mouth_corner_'+sk]
        addside('muscle.zygomatic','muscle','CP02',[cheek+[-sign*16,11,1],
                 [sign*(46 if male else 44),75+dy(ze),lerp(cheek[2],commiss[2],.55)],commiss+[-sign*2,-9,1]])
        addside('muscle.masseter','muscle','CP02',[[sign*(59 if male else 53),44+dy(ze),ze-15],
                 [sign*.84*abs(turn[0]),37+dy(ze),ze-52],ramus+[sign*4,7,8]])
        addside('axis.clavicle','axis','CP04',[sternum+[sign*11,0,7],
                [shoulder[0]*.41,sternum[1]*.8,zs+12],[shoulder[0]*.76,11+dy(zs),zs+23],shoulder+[0,3,19]])
        addside('axis.scapula','axis','CP04/05',[shoulder+[0,-4,12],
                [shoulder[0]*.64,dy(zs+9)-52,zs+9],[shoulder[0]*.52,dy(zt-50)-57,zt-50],
                [shoulder[0]*(.80 if male else .66),dy(zs-40)-(44 if male else 35),zs-(51 if male else 36)],shoulder+[0,-4,12]])
        addside('muscle.neck','muscle','CP02/03/04',[[sign*(53 if male else 43),dy(ze-69)-9,ze-69],
              [sign*(42 if male else 35),dy(zn)+18,zn],[sign*23,sternum[1]-9,zs+12]])
        for index in range(12):
            t=index/11
            w=np.interp(t,[0,.12,.36,.64,.8,1],[.48,.64,.79,.83,.75,.59])
            start=zs+19-(zs-zw-10)*t
            end=1.0 if index<=6 else [.939,.883,.81,.66,.58][index-7]
            points=[]
            for phase in np.linspace(.044,end,17):
                phi=phase*np.pi
                z=start-(21+36*t)*phase**1.18
                origin=vec([0,dy(z)-8,z])
                ray=vec([sign*np.sin(phi),-np.cos(phi),0])
                radial=surf.radial(origin,ray)
                # Capping the ray prevents selection of arm width when the two contours join.
                lat=min(abs(shoulder[0])*.92,174 if male else 146)
                lim=1/np.hypot(ray[0]/lat,ray[1]/(109 if male else 97))
                mag=min(lim,radial-4)*(.76*abs(ray[1])**2+w*ray[0]**2)
                points.append(origin+ray*mag)
            # A radial hit may pass through the axillary bridge. Restrict isolated radial spikes.
            original=vec(points)
            for ix in range(1,len(points)-1):
                base=.5*(original[ix-1]+original[ix+1])
                dxy=original[ix,:2]-base[:2]
                if np.linalg.norm(dxy)>4:
                    points[ix][:2]=base[:2]+unit(dxy)*4
            addside(f'rib.level{index+1:02d}','rib','CP05/06',points,'12 proposed levels inside measured surface')
        addside('axis.pelvis','axis','CP08',[spine[-2],[hip[0]*.91,dy(zp)-44,zp+59],hip+[0,0,17],hip,[0,41+dy(zp),hip[2]-40]])
        addside('axis.humerus','axis','CP04/09',[shoulder,elbow],'body control points')
        addside('axis.radius','axis','CP10',[elbow+[0,7,0],lerp(elbow,wrist,.5)+[sign*6,7,0],wrist+[0,10,0]])
        addside('axis.ulna','axis','CP10',[elbow+[0,-9,0],lerp(elbow,wrist,.5)+[-sign*5,-7,0],wrist+[0,-10,0]])
        addside('axis.hand','axis','CP11',[wrist,palm],'body control points')
        addside('axis.femur','axis','CP12/13',[hip,lerp(hip,knee,.14)+[sign*24,-10,0],lerp(hip,knee,.52)+[sign*10,1,0],knee])
        addside('axis.tibia','axis','CP13/14',[knee,lerp(knee,ankle,.45)+[0,9,0],ankle])
        addside('axis.fibula','axis','CP13/14',[lerp(knee,ankle,.09)+[sign*21,0,0],lerp(knee,ankle,.54)+[sign*14,-6,0],
                ankle+[sign*12,-5,0]])
        addside('axis.foot','axis','CP15',[ankle+[0,-31,33-ankle[2]],ankle,lerp(ankle,toe,.58)+[0,0,-5],toe])
        addside('muscle.biceps','muscle','CP04/09/10',[shoulder+[0,15,13],lerp(shoulder,elbow,.50)+[0,23,0],
            elbow+[0,15,0],lerp(elbow,wrist,.11)+[0,11,0]])
        addside('muscle.triceps','muscle','CP04/09',[shoulder+[0,-12,-3],lerp(shoulder,elbow,.48)+[0,-26,0],elbow+[0,-15,-2]])
        addside('muscle.flexor','muscle','CP10/11',[elbow+[-sign*14,0,2],lerp(elbow,wrist,.35)+[-sign*15,7,0],
                wrist+[-sign*6,0,0],palm])
        addside('muscle.quadriceps','muscle','CP08/12/13',[hip+[0,20,32],lerp(hip,knee,.5)+[0,39,0],
                knee+[0,24,-1],lerp(knee,ankle,.11)+[0,14,0]])
        addside('muscle.hamstrings','muscle','CP08/12/13',[hip+[0,-35,0],lerp(hip,knee,.62)+[0,-32,0],
                knee+[sign*14,-16,0],lerp(knee,ankle,.09)+[sign*13,-5,0]])
        addside('tendon.achilles','tendon','CP13/14/15',[knee+[0,-18,0],lerp(knee,ankle,.34)+[0,-43,0],
                lerp(knee,ankle,.84)+[0,-20,0],ankle+[0,-22,0],ankle+[0,-32,32-ankle[2]]])
        addside('passage.arm','passage','CP04/09/10/11',[shoulder+[-sign*14,2,0],elbow+[-sign*11,0,0],
                wrist+[-sign*7,5,0],palm+[-sign*9,3,0]])
        addside('passage.leg','passage','CP08/12/13/14/15',[hip+[-sign*15,24,0],lerp(hip,knee,.51)+[-sign*19,10,0],
                 knee+[-sign*6,-11,0],ankle+[-sign*12,-6,0],lerp(ankle,toe,.6)])
        addside('passage.bronchus','passage','CP05',[[0,dy(.48*zs+.52*zt),.48*zs+.52*zt],[sign*38,dy(zt-11),zt-11],
                    [sign*62,dy(zt-43)-2,zt-43]])
    for key in ('fingers','toes'):
        for k,q in lm['extra'][key].items():
            add('axis.'+key+'.'+k,'digit','CP11' if key=='fingers' else 'CP15',q,'digital control points')
    return pairs
def assess(surf,paths,lm,out):
    rows=[];inside=[];joint_checks=[]
    for k,x in lm['joints'].items():
        d,q=surf.query(x)
        dist={title:round(surf.radial(x,ray),4) for title,ray in [
                    ('R',[1,0,0]),('L',[-1,0,0]),('front',[0,1,0]),('back',[0,-1,0]),('up',[0,0,1]),('down',[0,0,-1])]}
        joint_checks.append(dict(key=k,x_mm=x[0],y_mm=x[1],z_mm=x[2],skin_gap_mm=round(d,5),**dist))
    table(out/'joint-clearance.csv',joint_checks)
    for p in paths:
        q=vec(p['points'])
        stations=[]
        for a,b in zip(q,q[1:]):
            for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)/4.))),endpoint=False):
                stations.append(lerp(a,b,t))
        stations.append(q[-1])
        dd=np.array([surf.query(t)[0] for t in stations])
        worst=stations[int(np.argmin(dd))]
        rows.append(dict(name=p['name'],layer=p['layer'],CP=p['sections'],n=len(dd),
                         length_mm=round(np.linalg.norm(np.diff(q,axis=0),axis=1).sum(),4),
                         min_skin_clearance_mm=round(dd.min(),4),outside=int((dd<-.01).sum()),
                         x_mm=round(worst[0],4),y_mm=round(worst[1],4),z_mm=round(worst[2],4)))
    table(out/'path-clearance.csv',rows)
    return dict(proposed_paths=len(paths),stations=sum(r['n'] for r in rows),
           outside_joint_centers=[r['key'] for r in joint_checks if r['skin_gap_mm']<0],
           outside_paths=[r['name'] for r in rows if r['outside']],min_center_gap_mm=min(r['skin_gap_mm'] for r in joint_checks),
           min_path_gap_mm=min(r['min_skin_clearance_mm'] for r in rows))
def organ_inputs(surf,lm,out):
    """Seed positions to test clearances. No organ shapes or capacities are inferred."""
    jj=lm['joints']
    skull,neck,thorax,lumbar,pelvis=[vec(jj[n]) for n in ('skull','neck','thorax','lumbar','pelvis')]
    xt=abs(jj['shoulder.R'][0])
    zt,zb=thorax[2],lumbar[2]
    anchors=[
        ('CP01','brain','頭蓋内の配置原点',[0,-12,skull[2]+33]),
        ('CP03','airway','頸部気道',[0,21,neck[2]]),
        ('CP03','esophagus','頸部食道',[0,2,neck[2]]),
        ('CP05','lung.R','右肺',[xt*.36,1,zt-5]),
        ('CP05','lung.L','左肺',[-xt*.36,1,zt-5]),
        ('CP05','heart','心臓',[-xt*.115,31,zt-39]),
        ('CP06','diaphragm.R','右横隔膜の検討点',[xt*.27,8,lerp(zt,zb,.36)]),
        ('CP06','diaphragm.L','左横隔膜の検討点',[-xt*.27,8,lerp(zt,zb,.43)]),
        ('CP07','liver','肝臓',[xt*.27,25,lerp(zt,zb,.54)]),
        ('CP07','stomach','胃',[-xt*.26,28,lerp(zt,zb,.61)]),
        ('CP07','kidney.R','右腎',[xt*.245,-25,lerp(zt,zb,.92)]),
        ('CP07','kidney.L','左腎',[-xt*.245,-25,lerp(zt,zb,.87)]),
        ('CP08','bladder','膀胱',[0,30,pelvis[2]-28])]
    rows=[]
    dy=trunk_translation(lm)
    for cp,k,n,q in anchors:
        q[1]+=dy(q[2])
        d,p=surf.query(q)
        dirs=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
        values=[round(surf.radial(q,v),4) for v in dirs]
        rows.append(dict(CP=cp,key=k,label=n,x_mm=q[0],y_mm=q[1],z_mm=q[2],outer_gap_mm=round(d,4),
          **dict(zip(['R','L','front','back','up','down'],values)),status='placement seed only; no volume or tissue collision test'))
    table(out/'organ-inputs.csv',rows)
    return rows

def display(scene,paths):
    co=bpy.data.collections.new('DV.Structure.1')
    scene.collection.children.link(co)
    hues={'axis':(.13,.40,.72),'rib':(.29,.52,.67),'muscle':(.66,.15,.07),'digit':(.35,.25,.59),
          'passage':(.02,.46,.43),'tendon':(.77,.44,.13)}
    for typ,v in hues.items():
        g=bpy.data.curves.new('DV.P01.'+typ,'CURVE')
        g.dimensions='3D';g.resolution_u=1
        g.bevel_depth=.0017 if typ in ('axis','muscle') else .00092
        g.bevel_resolution=2;g.use_fill_caps=True
        index=[]
        for p in paths:
            if p['layer']!=typ:continue
            line=g.splines.new('POLY');line.points.add(len(p['points'])-1)
            for vtx,w in zip(line.points,p['points']):vtx.co=(*list(vec(w)*.001),1.)
            index.append(p['name'])
        o=bpy.data.objects.new(g.name,g);co.objects.link(o)
        o['scope']='自然立位の中心経路案。容積・解剖骨・器官・リグは含まない。'
        o['spline_order']=';'.join(index)
        o.color=(*v,1);o.show_in_front=True
        m=bpy.data.materials.new('DV.'+typ)
        m.diffuse_color=o.color
        o.data.materials.append(m)
        o.hide_render=True
        o.hide_set(True)
def build(scene,lm,pid,out,include=True):
    out.mkdir(exist_ok=True)
    surf=Surface(scene)
    paths=pathdata(pid,lm,surf)
    result=assess(surf,paths,lm,out)
    refs=organ_inputs(surf,lm,out)
    result['organ_inputs']=len(refs)
    result['organ_seeds_outside']=[r['key'] for r in refs if r['outer_gap_mm']<0]
    json_save(out/'paths.json',dict(person=pid,frame=1,unit='mm',summary=result,
                  scope='Interior guide hypotheses; sample spacing <=4 mm; excludes collisions between paths, tissues and organs.',
                  routes=paths))
    if include:
        display(scene,paths)
        co=bpy.data.collections['DV.Structure.1']
        for r in refs:
            o=bpy.data.objects.new('DV.Site.'+r['key'],None)
            co.objects.link(o)
            o.empty_display_size=.008
            o.location=Vector((r['x_mm'],r['y_mm'],r['z_mm']))*.001
            o['scope']=r['label']+'の配置検討用。形や容積は未定。'
            o.hide_render=True
            o.hide_set(True)
    print('ROUTES',pid,result,flush=True)
    return result
if __name__=='__main__':
    base,out=map(Path,sys.argv[sys.argv.index('--')+1:])
    base=base.resolve();out=out.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(base/'study.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene;lm=json.loads((base/'landmarks.json').read_text())
    build(s,lm,s['dv_person'],out,False)
