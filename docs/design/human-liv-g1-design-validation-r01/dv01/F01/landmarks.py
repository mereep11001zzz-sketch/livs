"""F01 | Proposed centres and neutral-pose surface points for R04."""
import json
import numpy as np
from portrait import EX, EYE_Z, canthi, aperture, lips, actual_height, lower_plane, HEAD_ADVANCE
from figure import pose_A, relaxed
from digits import centres, yaw
from surface import globe


def facial(p,rest,pre_alar,current=None,ledger=None):
    original_ids=np.flatnonzero(p[:,2]>1460)
    q = p[original_ids]
    # Follow the selected eyelid vertices as the tarsus turns.
    guide = rest[p[:,2]>1460]
    x,world_y,z = q.T
    y = world_y-HEAD_ADVANCE
    face = {}

    def point(name,mask,score):
        j = np.argmin(np.where(mask,score,np.inf))
        i = original_ids[j]
        entry = p[i] if current is None else current[i]
        if ledger is not None:
            ledger[name]=dict(vertex=int(i),pre=p[i].round(8).tolist(),
                              post=entry.round(8).tolist(),mm=float(np.linalg.norm(entry-p[i])))
        if not np.any(mask):
            raise ValueError('No vertices for '+name)
        face[name] = np.round(entry,5).tolist()

    def near(name,xx,zz,ymin=90.,y0=None):
        score = (x-xx)**2+(z-zz)**2
        score += -.021*y if y0 is None else .17*(y-y0)**2
        point(name,y>ymin,score)

    def seam(name,xx,zz,ymin,y0):
        u,b,v = guide.T
        b = b-HEAD_ADVANCE
        point(name,b>ymin,(u-xx)**2+(v-zz)**2+.17*(b-y0)**2)

    def feature(name,xx,zz,ymin=90.,y0=None):
        h = actual_height(zz)
        offset = lower_plane(0.,h)[0]
        near(name,xx-offset,h,ymin,y0)

    for sign,suffix in [(1,'_screen_left'),(-1,'_screen_right')]:
        xx = sign*x
        ex = EX+.36*(sign<0)
        ez = EYE_Z+.21*(sign<0)
        pupil = globe(sign)[0][0]
        face['pupil'+suffix] = pupil.round(5).tolist()
        high,low,_ = aperture(abs(pupil[0])-ex,sign)
        seam('upper_lid'+suffix,pupil[0],ez+high,99.,103.7)
        seam('lower_lid'+suffix,pupil[0],ez+low,99.,103.6)
        inner,outer = canthi(sign)
        seam('outer_canthus'+suffix,sign*(ex+outer),
             ez+aperture(outer,sign)[0],81.,89.2-2.41*(sign<0))
        seam('inner_canthus'+suffix,sign*(ex+inner),ez+aperture(inner,sign)[0],100.,106.)
        near('brow_inner'+suffix,sign*13.96,1594.63)
        near('brow_outer'+suffix,sign*(55.41+3.71*(sign<0)),1595.34+1.53*(sign<0),68.)
        # Select the existing DV01-06 support in its original coordinates.
        # Keep the same vertex when the lateral face and crease move.
        aux=pre_alar[p[:,2]>1460]
        xx0,yy0,zz0=aux.T
        yy0=yy0-HEAD_ADVANCE
        zh=actual_height(1537.1)
        xh=sign*17.12-lower_plane(0.,zh)[0]
        point('nose_wing'+suffix,yy0>110.,(xx0-xh)**2+(zz0-zh)**2-.021*yy0)
        near('nostril'+suffix,sign*8.90,1534.47,114.,123.7)
        feature('mouth_corner'+suffix,sign*29.35,1511.5,96.)
        feature('cupid_peak'+suffix,sign*6.13,lips(6.13,1518)[2],105.)
        point('cheek_outline'+suffix,(xx>59.)&(xx<70.1)&(y>32),
              -xx+(z-1546.76)**2*.28)
        point('jaw_turn'+suffix,(xx>43.)&(y>18),
              -xx+(z-actual_height(1499.6))**2*.42)
        point('ear_rim_top'+suffix,(xx>74.77)&(y<11.)&(z<1594.),-z)
        # Geometric outermost helix. The visible hairline in the drawing
        # may conceal this point, so report the two readings separately.
        point('ear_rim_outer'+suffix,(xx>70.)&(y<11.)&(z>1520.)&(z<1594.),-xx)
        point('ear_lobe'+suffix,(xx>68.6)&(y<10.),z)
        point('ear_root'+('_left' if sign==1 else '_right'),
              (xx>60)&(xx<71)&(y>-.3),
              (xx-66.5)**2+(y-6.2)**2+(z-1548.)**2)

    point('nose_tip_projection',(z>1530.)&(z<1554.),-y)
    feature('subnasal_projection',0.,1529.7,114.)
    feature('lip_contact_mid',0.,lips(0.,1510)[1],114.)
    feature('lower_lip_bottom',0.,lips(0.,1510)[3],113.)
    point('chin_tip',(y>85.)&(z>1460),z+.002*x**2)
    point('skull_vertex',z>1690,-z)
    point('occiput',z>1500,y)
    if len(face)!=41:
        raise RuntimeError('R04 key mismatch')
    return face


def planned():
    mid = dict(pelvis=[0,-1,943],lumbar=[0,-18,1084],thorax=[0,-19,1240],
               neck=[0,-1,1427],skull=[0,11,1566])
    mid = {k:relaxed(np.array([v],float))[0].round(5).tolist() for k,v in mid.items()}
    changed = {}
    for sign,tag in [(1,'.R'),(-1,'.L')]:
        arm = dict(shoulder=[153.,-5.,1304.],elbow=[192.4,-18.,1087.],
                   wrist=[247.,34.,852.],palm=[251.,39.,802.])
        leg = dict(hip=[89.,-5.,906.],knee=[92.,22.,528.],ankle=[126.,0.,89.],
                   toe=[126.+121.*np.sin(yaw(sign)),121.*np.cos(yaw(sign)),18.])
        for k,v in {**arm,**leg}.items():
            xyz = np.array(v)*[sign,1.,1.]
            xyz = relaxed(xyz[None,:])[0]
            mid[k+tag] = xyz.round(5).tolist()
            if k in arm:
                changed[k+tag] = pose_A(xyz[None,:])[0].round(5).tolist()
    return mid, changed


def export_points(path,p,version,rest,pre_alar,pre_surface,final):
    joints,changed = planned()
    extra = centres()
    extra['fingers_A'] = {key:pose_A(np.array(points,float)).round(5).tolist()
                          for key,points in extra['fingers'].items()}
    ledger={}
    face=facial(pre_surface,rest,pre_alar,p,ledger)
    if len(ledger)!=39 or any(v['mm']!=0 for k,v in ledger.items()
                               if k.startswith(('ear','nose','nostril','occiput','skull'))):
        raise ValueError('Protected facial reference changed')
    log=dict(mesh='Body',index_origin=0,unit='mm',points=ledger,
             eyes='Both pupils remain on vertex 0 of their separate, fixed globe.')
    path.with_name('support-points.json').write_text(json.dumps(log,indent=2)+'\n')
    # CP9 follows existing CP8 vertex IDs, not a fresh closest-point search.
    changes={}
    for name,info in ledger.items():
        i=info['vertex']
        delta=final[i]-p[i]
        if np.any(delta) and not name.startswith(('mouth_corner','brow_inner','cupid_peak',
                                                  'lip_contact','lower_lip')):
            raise ValueError('Protected CP8 facial reference changed: '+name)
        changes[name]=dict(vertex=i,pre=p[i].round(8).tolist(),post=final[i].round(8).tolist(),
                           mm=float(np.linalg.norm(delta)))
        face[name]=np.round(final[i],5).tolist()
    post=dict(log,source='DV01-08',version=version,points=changes)
    path.with_name('connection-points.json').write_text(json.dumps(post,indent=2)+'\n')
    report = dict(id='F01',version=version,unit='mm',face=face,
                  joints=joints,joints_A=changed,extra=extra)
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
