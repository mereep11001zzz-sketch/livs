"""Left elbow, active shortening. Work in the native Blender model in mm.

BellyGrip on Muscle is the editable input. Preview keys on Support and Skin
are derived. Rebuild their offsets on export, including at the lower LOD.
"""
from pathlib import Path
import json,sys
import bpy
import numpy as np

KEY="BellyGrip"
FLEXORS=("BicepsLong","BicepsShort","Brachialis")

def points(data):
    return np.asarray([p.co[:] for p in data])*1000.

def write(obj,p):
    assert KEY not in obj.data.shape_keys.key_blocks
    k=obj.shape_key_add(name=KEY,from_mix=False)
    k.data.foreach_set("co",(p*.001).astype('f').ravel())
    k.value=0.

def ramp(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

def volume(x,tri):
    p=x.reshape(-1,3)[tri]-x.mean(axis=(0,1))
    return np.sum(p[:,0]*np.cross(p[:,1],p[:,2]))/6.

def frame(sex):
    rig=bpy.data.objects["Drive."+sex]
    a,b=[np.array(rig.data.bones[n+"L"].head_local[:])*1000. for n in ("Arm","Fore")]
    axis=b-a
    unit=axis/np.linalg.norm(axis)
    front=np.array([0.,-1.,0.])
    front-=unit@front*unit
    front/=np.linalg.norm(front)
    paths={name:(start,end) for name,side,kind,start,end in json.loads(rig["arm_paths"])["Muscle"] if side=="L" and name in FLEXORS}
    return a,axis,unit,front,paths

def author(sex):
    a,axis,u,front,paths=frame(sex)
    ob=bpy.data.objects["Muscle"+sex]
    ob.data.calc_loop_triangles()
    triangles=np.asarray([f.vertices[:] for f in ob.data.loop_triangles])
    y=points(ob.data.vertices)
    for label,(start,end) in paths.items():
        # Preserve both attachment collars. Axial travel accumulates in
        # the middle, levels off distally, then tapers into the insertion.
        x=y[start:end].reshape(15,16,3)
        tri=triangles[(triangles.min(1)>=start)&(triangles.max(1)<end)]-start
        assert len(tri)==476
        c=x.mean(1,keepdims=True)
        t=np.arange(15)[:,None,None]
        deep=label=="Brachialis"
        length=np.linalg.norm(c[11]-c[2])
        travel=length*.047*ramp(t,2.,9.)*ramp(t,12.,10.9)
        belly=ramp(t,2.,6.5)*ramp(t,11.,7.)
        # Project each fascicle onto the anterior direction. The fundamental
        # dimensions come from its own cross sections, not the other adult.
        depth=np.ptp(x@front,axis=1)
        lift=np.median(depth[4:10])*(.095 if deep else .151)
        # At the boundary between the two heads grow mainly in depth,
        # keeping the septum separate. Follow the same axial field on
        # the anterior surface of brachialis, which starts further down.
        if deep:
            travel=length*.046*ramp(t,1.,6.)*ramp(t,11.,8.5)
            lift*=.62
        lengthwise=np.sum((x-c)*front,axis=2,keepdims=True)*front
        lateral=np.cross(front,u)
        spread={"BicepsLong":1.,"BicepsShort":-1.,"Brachialis":0.}[label]
        split=(.97 if sex=='M' else .68)*spread*belly*lateral
        if not deep:
            lift*=.87
        def solve(gain):
            radial=lengthwise*(.13*belly+gain*ramp(t,1.,4.)*ramp(t,12.,10.))
            return x-travel*u+belly*lift*front+split+radial
        original=volume(x,tri)
        lo,hi=-.33,.33
        assert 0<volume(solve(lo),tri)<original<volume(solve(hi),tri)
        for _ in range(32):
            mid=(lo+hi)*.5
            if volume(solve(mid),tri)<original:lo=mid
            else:hi=mid
        bent=solve(mid)
        assert np.array_equal(x[[0,1,12,13,14]],bent[[0,1,12,13,14]])
        print(sex,label,'volume ml',original/1000,volume(bent,tri)/1000,'travel mm',travel.max(),'lift mm',lift)
        y[start:end]=bent.reshape(-1,3)
    write(ob,y)
    for layer in ("Support","Skin"):
        o=bpy.data.objects[layer+sex]
        base=points(o.data.vertices)
        owners=np.array([sum(g.weight for g in v.groups if o.vertex_groups[g.group].name=='ArmL') for v in o.data.vertices])
        delta=transfer(sex,layer,base,owners)
        write(o,base+delta)
        print(sex,layer,"affected",np.sum(np.linalg.norm(delta,axis=1)>.001),"peak mm",np.linalg.norm(delta,axis=1).max())

def transfer(sex,layer,base,owners):
    a,axis,u,front,paths=frame(sex)
    ob=bpy.data.objects["Muscle"+sex]
    v=points(ob.data.vertices)
    d=points(ob.data.shape_keys.key_blocks[KEY].data)-v
    rows=[]
    for label,(start,end) in paths.items():
        # Superficial side of each ring. Integrate the deep flexor too.
        rows.extend((np.arange(start,end).reshape(15,16)[:,2:7]).ravel())
    q=v[rows]
    change=d[rows]
    t=(base-a)@axis/(axis@axis)
    radial=base-a-t[:,None]*axis
    r=np.linalg.norm(radial,axis=1)
    front_mm=radial@front
    profile=ramp(t,.20,.355)*ramp(t,.855,.72)*ramp(front_mm,-14,12)*ramp(r,92.,65.)
    if layer=="Skin":
        profile*=ramp(owners,.52,.95)
    if layer=="Support":
        rig=bpy.data.objects["Drive."+sex]
        _,_,_,start,end=json.loads(rig["arm_paths"])["Support"][0]
        profile[:start]=0.
        profile[end:]=0.
    j=np.flatnonzero(profile>0.)
    # Smooth shear and compression separately through the soft tissue.
    diff=base[j,None,:]-q
    axial=diff@u
    sigma=np.linalg.norm(axis)*.057
    w=np.exp(-(np.sum(diff*diff,axis=2)-.48*axial**2)/(2*sigma**2))
    mean=w@change/np.maximum(w.sum(1,keepdims=True),1e-10)
    shear=(mean@u)[:,None]*u
    response=(mean-shear)*(1.09 if layer=="Support" else 1.01)+shear*(.78 if layer=="Support" else .44)
    out=np.zeros_like(base)
    response+=front*(np.maximum(0.,mean@front)*.52)[:,None]
    out[j]=response*profile[j,None]
    return out

if __name__=="__main__":
    dst=Path(sys.argv[-1]).resolve()
    assert dst.stem=="Adults" and not dst.exists()
    for sex in 'MF':author(sex)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
