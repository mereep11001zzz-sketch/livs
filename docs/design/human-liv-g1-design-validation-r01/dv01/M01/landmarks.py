"""表面の目安を3Dの頂点へ対応づける。内部の関節中心は補完案。"""
import json
from pathlib import Path

import numpy as np

from anatomy import ABDUCTION_DEG, SHOULDER
import pose, stance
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
            ('outer_canthus',57.,94.,1689.8),
            ('inner_canthus',15.1,101.,1684.6),
            ('upper_lid',35.9,104.5,1696.35),
            ('lower_lid',35.9,103.,1683.25),
            ('brow_outer',67.,81.,1702.6),
            ('brow_inner',10.5,120.,1704.),
            ('nose_wing',19.9,122.,1647.65),
            ('nostril',10.98,130.,1643.55),
            ('mouth_corner',30.9,106.,1612.91),
            ('cupid_peak',8.,123.5,1624.02),
            ('cheek_outline',74.2,38.,1657.5),
            ('jaw_turn',69.,32.,1592.1),
        ):
            sx = x*side
            if name in ('mouth_corner','cupid_peak'):
                sx -= .45
            if name in ('upper_lid','lower_lid','outer_canthus','inner_canthus'):
                z += .16*side
            if name == 'mouth_corner':
                z += .10*side
            marks[name+'_'+screen] = nearest(P,(sx,y,z))
        # 耳は外周の高さ・幅の極値を直接採る。根元は原画から読めない。
        ear=P[(P[:,0]*side>80.5)&(P[:,2]>1614.)&(P[:,2]<1694.)]
        marks['ear_rim_top_'+screen]=ear[ear[:,2].argmax()].tolist()
        marks['ear_rim_outer_'+screen]=ear[(ear[:,0]*side).argmax()].tolist()
        marks['ear_lobe_'+screen]=ear[ear[:,2].argmin()].tolist()
    tip=P[(np.abs(P[:,0])<8.)&(P[:,2]>1640.)&(P[:,2]<1658.)]
    marks['nose_tip_projection']=tip[tip[:,1].argmax()].tolist()
    fixed = {
        'subnasal_projection': (-.1,120.2,1634.2),
        'lip_contact_mid': (-.35,117.6,1615.06),
        'lower_lip_bottom': (-.45,115.,1603.48),
        'chin_tip': (-.7,93.,1558.),
    }
    for name,pt in fixed.items():
        marks[name] = nearest(P,pt)
    for name in ('ear_root_left','ear_root_right','skull_vertex','occiput'):
        marks[name] = None
    return marks


def write_json(V,path):
    face = {name:stance.placed(p) for name,p in face_points(V).items()}
    joints = {
        'pelvis':[0.,-3.,943.],
        'lumbar':[0.,-30.,1120.],
        'thorax':[0.,-25.,1314.],
        'neck':[0.,-15.,1507.],
        'skull':[0.,12.,1672.],
    }
    joints = {name:stance.placed(p) for name,p in joints.items()}
    arms, fingers, toes = {},{},{}
    for side,code in ((1,'.R'),(-1,'.L')):
        for name,(x,y,z) in {
            'shoulder': SHOULDER, 'elbow': (253.,-31.,1130.),
            'wrist': (320.,33.,902.), 'palm': hand_to_world(0.,0.,846.),
            'hip': (91.,-1.,943.), 'knee': (120.,8.,541.),
            'ankle': (156.,0.,99.), 'toe': foot_to_world(0.,18.5,152.),
        }.items():
            key = name + code
            pt = stance.placed([x*side,y,z])
            joints[key] = pt
            if name in ('elbow','wrist','palm','shoulder'):
                arms[key] = pose.rotate(np.array([pt]),np.ones(1))[0].tolist()
        for group,table,convert in ((fingers,FINGERS,hand_to_world),(toes,TOES,foot_to_world)):
            for name,rows in table.items():
                group[name+code] = [stance.placed(convert(u,v,w,side)) for u,v,w,*_ in rows[1:]]
    data = {
        'person':'M01', 'revision':'DV01-M01-06', 'units':'mm',
        'face':face, 'joints':joints, 'joints_A':arms,
        'extra': {'fingers':fingers,'toes':toes,
                  'abduction_deg':ABDUCTION_DEG,
                  'stance_chain_mm':stance.CHAIN,
                  'stance_note':'Y shift for design stance, before abduction. See stance.py for forearm and hand offsets.',
                  'face_anchors':'Body vertices and eye poles',
                  'digit_anchor':'MCP / MTP, interphalangeal joints, distal pad center. Thumb includes CMC.'},
    }
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
