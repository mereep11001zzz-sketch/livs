"""F01 | Proposed centres and neutral-pose surface points for R04."""
import json
import numpy as np
from portrait import EX, EYE_Z, aperture, lips
from figure import pose_A
from digits import centres, yaw
from surface import globe


def facial(p):
    q = p[p[:,2]>1460]
    x,y,z = q.T
    face = {}

    def point(name,mask,score):
        entry = q[np.argmin(np.where(mask,score,np.inf))]
        if not np.any(mask):
            raise ValueError('No vertices for '+name)
        face[name] = np.round(entry,5).tolist()

    def near(name,xx,zz,ymin=90.,y0=None):
        score = (x-xx)**2+(z-zz)**2
        score += -.021*y if y0 is None else .17*(y-y0)**2
        point(name,y>ymin,score)

    for sign,suffix in [(1,'_screen_left'),(-1,'_screen_right')]:
        xx = sign*x
        ex = EX+.36*(sign<0)
        ez = EYE_Z+.21*(sign<0)
        pupil = globe(sign)[0][0]
        face['pupil'+suffix] = pupil.round(5).tolist()
        high,low,_ = aperture(abs(pupil[0])-ex,sign)
        near('upper_lid'+suffix,pupil[0],ez+high,99.,103.7)
        near('lower_lid'+suffix,pupil[0],ez+low,99.,103.6)
        near('outer_canthus'+suffix,sign*(ex+20.10+.80*(sign<0)),
             ez+1.29+.53*(sign<0),88.,93.5)
        near('inner_canthus'+suffix,sign*(ex-15.65),ez-6.37,100.,106.)
        near('brow_inner'+suffix,sign*12.96,1597.14)
        near('brow_outer'+suffix,sign*56.43,1597.65,68.)
        near('nose_wing'+suffix,sign*16.42,1537.1,110.)
        near('nostril'+suffix,sign*8.90,1534.47,114.,123.7)
        near('mouth_corner'+suffix,sign*26.57,1511.6,96.)
        near('cupid_peak'+suffix,sign*5.95,lips(5.95,1518)[2],105.)
        point('cheek_outline'+suffix,(xx>59.)&(xx<68.9)&(y>39),
              -xx+(z-1549.5)**2*.28)
        point('jaw_turn'+suffix,(xx>43.)&(y>25),
              -xx+(z-1502.5)**2*.42)
        point('ear_rim_top'+suffix,(xx>73.8)&(y<31.)&(z<1591.),-z)
        point('ear_rim_outer'+suffix,(xx>70.)&(y<33.),
              -xx+(z-1539.)**2*.40)
        point('ear_lobe'+suffix,(xx>68.6)&(y<36.),z)
        point('ear_root'+('_left' if sign==1 else '_right'),
              (xx>61)&(xx<70)&(y>20),
              (xx-66.5)**2+(y-31.)**2+(z-1548.)**2)

    point('nose_tip_projection',(z>1530.)&(z<1554.),-y)
    near('subnasal_projection',0.,1529.7,114.)
    near('lip_contact_mid',0.,lips(0.,1510)[1],114.)
    near('lower_lip_bottom',0.,lips(0.,1510)[3],113.)
    point('chin_tip',(y>85.)&(z>1460),z+.002*x**2)
    point('skull_vertex',z>1690,-z)
    point('occiput',z>1500,y)
    if len(face)!=41:
        raise RuntimeError('R04 key mismatch')
    return face


def planned():
    mid = dict(pelvis=[0,-1,943],lumbar=[0,-18,1084],thorax=[0,-19,1240],
               neck=[0,-1,1427],skull=[0,11,1566])
    changed = {}
    for sign,tag in [(1,'.R'),(-1,'.L')]:
        arm = dict(shoulder=[153.,-5.,1304.],elbow=[192.4,-18.,1087.],
                   wrist=[247.,34.,852.],palm=[251.,39.,802.])
        leg = dict(hip=[89.,-5.,906.],knee=[92.,22.,528.],ankle=[126.,0.,89.],
                   toe=[126.+121.*np.sin(yaw(sign)),121.*np.cos(yaw(sign)),18.])
        for k,v in {**arm,**leg}.items():
            xyz = np.array(v)*[sign,1.,1.]
            mid[k+tag] = xyz.round(5).tolist()
            if k in arm:
                changed[k+tag] = pose_A(xyz[None,:])[0].round(5).tolist()
    return mid, changed


def export_points(path,p,version):
    joints,changed = planned()
    report = dict(id='F01',version=version,unit='mm',face=facial(p),
                  joints=joints,joints_A=changed,extra=centres())
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
