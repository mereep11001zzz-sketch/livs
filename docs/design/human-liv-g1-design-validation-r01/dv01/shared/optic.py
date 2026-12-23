"""DV01 optics. Millimetres, pixel centres, unshifted square pixels, Blender +Z camera back."""
import csv, math, json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
DV=HERE.parent
DESIGN=DV.parents[1]
SOURCE=DESIGN/'human-liv-adult-reference-r02/original-concept.png'
AXES={
    'front':((-1,0,0),(0,0,1),(0,1,0)),
    'left':((0,-1,0),(0,0,1),(-1,0,0)),
    'right':((0,1,0),(0,0,1),(1,0,0)),
    'back':((1,0,0),(0,0,1),(0,-1,0)),
    'top':((1,0,0),(0,1,0),(0,0,1)),
    'bottom':((-1,0,0),(0,1,0),(0,0,-1))}
VIEWS=tuple(AXES)
CENTER_Z={'M01':1678,'F01':1576}
HEIGHT={'M01':1800,'F01':1700}
PUPILS=('pupil_screen_left','pupil_screen_right')
# Absolute source pixel space. The full figure uses the same nominal focal length for both subjects.
FULL_XY={'M01':(370.5,532.),'F01':(664.5,532.)}
BODY_N=1024
FACE_N=400
def face_ref(pid):
    with (DESIGN/'human-liv-face-identity-r04/landmarks.csv').open(encoding='utf8') as f:
        return {r['feature']:r for r in csv.DictReader(f) if r['person']==pid}
def reg(pid):
    rr=face_ref(pid)
    xy=np.array([[float(rr[k][j]) for j in ('x_px','y_px')] for k in PUPILS])
    return xy.mean(0),np.linalg.norm(xy[1]-xy[0])
def vec(v): return np.asarray(v,dtype=float)
def unit(v):
    n=np.linalg.norm(v)
    if n<1e-9: raise ValueError(v)
    return vec(v)/n
def axes(yaw,pitch=0):
    """Positive yaw sees anatomical right. Positive pitch looks down."""
    y,p=map(math.radians,(yaw,pitch))
    u=np.array([-math.cos(y),math.sin(y),0.])
    w=np.array([math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)])
    return np.array([u,np.cross(w,u),w])
def camera(c,scale,basis,n,*,d=4000,ref=False,shift=(0,0),near=5,far=15000,label='',pose=(1,),detail=False):
    basis=np.array(AXES[basis] if isinstance(basis,str) else basis,dtype=float)
    assert abs(np.linalg.det(basis)-1)<1e-7
    return dict(center_mm=vec(c).tolist(),width_mm=float(scale),uvw=basis.tolist(),n=int(n),d_mm=float(d),
                projection='PERSP' if ref else 'ORTHO',shift=list(map(float,shift)),near_mm=float(near),far_mm=float(far),
                title=label,frames=list(pose),detail=detail)
def project(spec, xyz, N=None, *, z=False):
    xyz=vec(xyz)
    n=float(N or spec['n'])
    uvw=(xyz-vec(spec['center_mm']))@vec(spec['uvw']).T
    dz=spec['d_mm']-uvw[...,2:]
    xy=uvw[...,:2].copy()/spec['width_mm']
    if spec['projection']=='PERSP':
        xy=xy*spec['d_mm']/dz
    xy=(xy-vec(spec['shift']))*[n,-n]+(n-1)/2
    if z:return xy,dz[...,0]
    return xy
def source_xy(pid, spec, xyz, face):
    n=FACE_N if face else BODY_N
    xy=project(spec,xyz,n)
    target=reg(pid)[0] if face else vec([FULL_XY[pid][0],511.5])
    return xy+target-(n-1)/2
def face_cam(pid,points,delta=0,tilt=0,d=1850,n=1000):
    pupils=np.array([points['face'][k] for k in PUPILS],dtype=float)
    ctr=pupils.mean(0)
    ratio=reg(pid)[1]
    s=camera(ctr,FACE_N,axes(delta,tilt),n,d=d,ref=True,label='原画の顔｜両瞳合わせ')
    x,y=project(s,pupils,FACE_N)
    s['width_mm']*=np.linalg.norm(x-y)/ratio
    offset=(project(s,pupils,FACE_N).mean(0)-(FACE_N-1)/2)*np.array([1,-1])/FACE_N
    s['shift']=offset.tolist()
    return s
def body_cam(pid,n=1536,d=7000,scale=2148,tilt=0,yaw=0):
    return camera((0,0,900),scale,axes(yaw,tilt),n,d=d,ref=True,
                  shift=(0,(FULL_XY[pid][1]-(BODY_N-1)/2)/BODY_N),label='原画の立位｜共通の仮想カメラ')
def cameras(pid,lm):
    spec={}
    def add(name,*args,**kw):
        assert name not in spec
        spec[name]=camera(*args,**kw)
    j={k:vec(v) for k,v in lm['joints'].items()}
    f={k:vec(v) for k,v in lm['face'].items() if v is not None}
    z=CENTER_Z[pid]
    eyes=(f[PUPILS[0]]+f[PUPILS[1]])/2
    for view in VIEWS:
        add('body_'+view,(0,0,900),2080,view,1408,pose=(1,2),label='全身')
        # Skip torso occlusion at the underside of the head. No geometry is cut or replaced.
        add('head_'+view,(0,10,z),344,view,896,near=(4000+f['chin_tip'][2]-z-23 if view=='bottom' else 5),label='頭部')
    for a in (35,-35,135):
        add('head_q'+str(a),(0,10,z),344,axes(a,0),896,label='頭部斜め')
    add('body_q',(0,0,900),2080,axes(33,0),1408,label='立位斜め')
    spec['art_body']=body_cam(pid)
    spec['art_head']=face_cam(pid,lm)
    add('eyes',eyes,158,'front',864,label='左右眼・眉稜')
    add('eye_q',f[PUPILS[0]],106,axes(42,8),768,label='眼瞼から頬')
    lip=f['lip_contact_mid']
    add('nose',0.6*lip+0.4*f['nose_tip_projection'],130,'front',800,label='鼻・唇')
    add('nose_q',0.6*lip+0.4*f['nose_tip_projection'],134,axes(-43,-17),800,label='鼻下面と口周囲')
    add('jaw',(0,24,f['chin_tip'][2]),300,axes(-57,-6),800,label='頬・下顎角・頸')
    for side,sign in [('R',1),('L',-1)]:
        view='right' if sign==1 else 'left'
        opposite='left' if sign==1 else 'right'
        # A fixed close-up aimed at the side of the head. Held between revisions.
        ear=(sign*(85 if pid=='M01' else 73),-5,eyes[2]-26)
        add('ear_'+side,ear,162,view,768,label='耳介と付着部')
        add('ear_rear_'+side,ear,168,axes(sign*132,6),736,label='耳の後側・乳様突起側')
        shoulder=j['shoulder.'+side]
        add('shoulder_'+side,shoulder+[0,0,-40],436,axes(sign*28,-9),768,pose=(1,2),label='肩・腋・上腕')
        # Clip for the medial viewpoint in the sagittal plane between opposite limbs.
        palm=j['palm.'+side]
        hc=palm+unit(palm-j['wrist.'+side])*42
        fc=j['ankle.'+side]*[1,1,0]+[sign*12,62,64]
        for av in ('front','back',view,opposite):
            add('hand_'+side+'_'+av,hc,296,av,704,near=4000-abs(hc[0])+90 if av==opposite else 5,
                label='手・母指と四指',detail=True)
            # Distal forearm close-up in A for separated arm measurement.
            ja={**j,**{k:vec(v) for k,v in lm.get('joints_A',{}).items()}}
            cc=(ja['shoulder.'+side]+ja['wrist.'+side])*.5
            add('arm_'+side+'_'+av,cc,808,av,768,pose=(2,),near=4000-abs(cc[0])+100 if av==opposite else 5,
                label='上肢・Aポーズ',detail=True)
            lc=j['knee.'+side].copy();lc[2]=505
            add('leg_'+side+'_'+av,lc,1070,av,864,near=4000-abs(lc[0]) if av==opposite else 5,label='下肢',detail=True)
        for av in ('front','back',view,opposite,'bottom','top'):
            near=4000-abs(fc[0]) if av==opposite else 4000+fc[2]-145 if av=='top' else 5
            add('foot_'+side+'_'+av,fc,384,av,704,near=near,label='足・踵と足趾',detail=True)
    add('shoulder_back',(0,0,j['shoulder.R'][2]-60),796,'back',880,pose=(1,2),label='肩帯後面')
    add('waist',(0,0,j['lumbar'][2]),778,axes(26,2),880,label='下部胸郭から骨盤')
    add('pelvis',(0,0,j['hip.R'][2]-50),740,'front',880,pose=(1,2),label='骨盤と大腿の接続')
    add('knee',(0,0,j['knee.L'][2]),605,axes(-29,6),800,label='膝と下腿')
    add('feet_q',(0,63,70),644,axes(25,23),896,label='足背と足趾')
    return spec
def guard_frame(spec,pid):
    for k,s in spec.items():
        if k.startswith('body_') and not k.endswith(('_top','_bottom')):
            p=project(s,[[0,0,0],[0,0,HEIGHT[pid]]])
            assert np.all(p>=0) and np.all(p<s['n'])
    assert len(spec)==len(set(spec))
    assert set(AXES)==set(k[5:] for k in spec if k.startswith("body_") and k!='body_q')
    return spec

def detail_clipping(spec,pid):
    """Only previously unused detail shots. No change of direction, scale or aim.

    Clip through the gap medial to the hand, and at the root for the arm
    in pose 2. A far plane keeps the opposite limb out of the outer shot.
    """
    for side,outer,inner in [('R','right','left'),('L','left','right')]:
        for part,x in [('hand',218 if pid=='M01' else 192),
                       ('arm',206 if pid=='M01' else 153)]:
            a=spec[part+'_'+side+'_'+inner]
            b=spec[part+'_'+side+'_'+outer]
            a['near_mm']=a['d_mm']-abs(a['center_mm'][0])+x
            b['far_mm']=b['d_mm']+abs(b['center_mm'][0])-x
        foot=spec['foot_'+side+'_bottom']
        foot['far_mm']=foot['d_mm']-foot['center_mm'][2]+145
    head=spec['head_top']
    head['far_mm']=spec['head_bottom']['d_mm']*2-spec['head_bottom']['near_mm']
    # The supplementary photographs are not calibrated cameras. Add approximate
    # diagnostic views without changing the original comparison frames.
    z=CENTER_Z[pid]
    spec['head_high']=camera((0,25,z-13),376,axes(-21,27),896,label='顔を斜め上から')
    spec['head_low']=camera((0,25,z-14),376,axes(33 if pid=='M01' else -19,-29),896,label='顔を斜め下から')
    for side,sign in [('R',1),('L',-1)]:
        palm=spec['hand_'+side+'_front']['center_mm']
        ankle=spec['foot_'+side+'_front']['center_mm']
        arm=spec['arm_'+side+'_front']['center_mm']
        spec['hand_'+side+'_q']=camera(palm,312,axes(sign*51,9),768,label='自然に下ろした手',detail=True)
        spec['foot_'+side+'_q']=camera(ankle,380,axes(sign*13,34),768,label='つま先側の斜め上',detail=True)
        for tag,fac in [('ventral',-1),('dorsal',1)]:
            spec['arm_'+side+'_'+tag]=camera(arm,848,axes(sign*fac*90,fac*42),808,
                near=3890 if fac<0 else 5,far=4110 if fac>0 else 15000,pose=(2,),
                label='Aポーズ上腕・前腕の長軸を含む斜め',detail=True)
    return spec
