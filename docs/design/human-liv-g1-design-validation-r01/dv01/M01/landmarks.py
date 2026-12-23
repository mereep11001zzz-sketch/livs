"""表面の目安を3Dの頂点へ対応づける。内部の関節中心は補完案。"""
import json
from pathlib import Path

import numpy as np

from anatomy import ABDUCTION_DEG, SHOULDER
import pose
from extremities import FINGERS, TOES, hand_to_world, foot_to_world
from portrait import EYE_R, FORWARD, eye_center


def nearest(P, xyz, weights=(1.,.4,1.)):
    k = np.argmin(np.sum(((P-np.array(xyz))*weights)**2, axis=1))
    return P[k].tolist()


def face_points(V):
    # 眼球の可視中心は Eye.R/L の最前列の極。輪郭点は近傍の Body 頂点から選ぶ。
    P = V[V[:,2]>1554.]
    marks = {}
    for side, screen in ((1,'screen_left'),(-1,'screen_right')):
        ex,ey,ez = eye_center(side)
        marks['pupil_'+screen] = [ex,ey+FORWARD+EYE_R[1],ez]
        for name, x,y,z in (
            ('outer_canthus',55.,94.,1690.),
            ('inner_canthus',16.7,100.5,1684.7),
            ('upper_lid',35.9,104.5,1696.35),
            ('lower_lid',35.9,103.,1683.4),
            ('brow_outer',66.2,81.,1703.45),
            ('brow_inner',12.2,120.,1701.),
            ('nose_wing',20.,121.,1644.1),
            ('nostril',11.6,129.1,1640.8),
            ('mouth_corner',32.1,106.,1611.85),
            ('cupid_peak',8.,121.,1622.1),
            ('cheek_outline',74.2,38.,1657.5),
            ('jaw_turn',68.1,32.,1595.3),
            ('ear_rim_top',90.,12.,1688.9),
            ('ear_rim_outer',103.,6.,1669.3),
            ('ear_lobe',80.,28.,1624.2),
        ):
            sx = x*side
            if name in ('mouth_corner','cupid_peak'):
                sx -= .45
            if name in ('upper_lid','lower_lid','outer_canthus','inner_canthus'):
                z += .16*side
            if name == 'mouth_corner':
                z += .37*side
            marks[name+'_'+screen] = nearest(P,(sx,y,z))
    fixed = {
        'nose_tip_projection': (0.,139.4,1647.3),
        'subnasal_projection': (-.1,120.2,1634.2),
        'lip_contact_mid': (-.35,117.,1611.7),
        'lower_lip_bottom': (-.45,115.,1601.5),
        'chin_tip': (-.7,93.,1558.),
    }
    for name,pt in fixed.items():
        marks[name] = nearest(P,pt)
    for name in ('ear_root_left','ear_root_right','skull_vertex','occiput'):
        marks[name] = None
    return marks


def write_json(V,path):
    face = face_points(V)
    joints = {
        'pelvis':[0.,-3.,943.],
        'lumbar':[0.,-30.,1120.],
        'thorax':[0.,-25.,1314.],
        'neck':[0.,-19.,1507.],
        'skull':[0.,14.,1672.],
    }
    arms, fingers, toes = {},{},{}
    for side,code in ((1,'.R'),(-1,'.L')):
        for name,(x,y,z) in {
            'shoulder': SHOULDER, 'elbow': (253.,-31.,1130.),
            'wrist': (318.,33.,902.), 'palm': (319.,39.,846.),
            'hip': (91.,-1.,943.), 'knee': (120.,8.,541.),
            'ankle': (156.,0.,99.), 'toe': foot_to_world(0.,19.,144.),
        }.items():
            key = name + code
            pt = [x*side,y,z]
            joints[key] = pt
            if name in ('elbow','wrist','palm','shoulder'):
                arms[key] = pose.rotate(np.array([pt]),np.ones(1))[0].tolist()
        for group,table,convert in ((fingers,FINGERS,hand_to_world),(toes,TOES,foot_to_world)):
            for name,rows in table.items():
                group[name+code] = [convert(u,v,w,side) for u,v,w,*_ in rows[1:]]
    data = {
        'person':'M01', 'revision':'DV01-M01-01', 'units':'mm',
        'face':face, 'joints':joints, 'joints_A':arms,
        'extra': {'fingers':fingers,'toes':toes,
                  'abduction_deg':ABDUCTION_DEG,
                  'face_anchors':'Body vertices and eye poles',
                  'digit_anchor':'MCP / MTP, interphalangeal joints, distal pad center. Thumb includes CMC.'},
    }
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
