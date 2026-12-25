"""Neutral SI graph. Anatomical labels name artificial compartments, not a rig."""
import numpy as np
from common import RULES as Q, ROOT, digest, load, require, frame

STATES=load(ROOT/'registered.json')
TISSUES=('bone','other','muscle','fat')
ORDER=[Q['mass_order'].index(n) for n in TISSUES]
RHO=np.array(Q['density'])[ORDER]
BASE=STATES['P0']
PARTS=tuple(BASE['tissues_kg'])


def volumes(row):
    return np.asarray(row)[ORDER]/RHO


def signed(key):
    return -1 if key.endswith('.L') else 1


def graph(spec):
    joints={}
    for key, xyz in Q['joints_m'].items():
        for suffix in (('.R','.L') if key in Q['mirror'] else ('',)):
            name=key+suffix
            s=signed(name)
            point=np.array(xyz,dtype=float)
            if key in ('HIP','KNEE','ANK','HEEL','MTP','TOE'):
                point[0]=spec['half_stance_m']
            if key=='KNEE':
                point[2]=spec['knee_z_m']
            point[0]*=s
            parent=Q['parents'][key]
            axes=[]
            for label,a,b in Q['neutral_axes_deg'].get(key,[]):
                sign=(s if 's' in label else 1)*(-1 if label[0]=='-' else 1)
                axes.append(dict(axis_parent=sign*np.eye(3)['XYZ'.index(label[-1])],
                                 limits_rad=np.deg2rad([a,b])))
            joints[name]=dict(xyz_m=point,parent=parent+suffix if parent in Q['mirror'] else parent,
                              control_axes=axes)
    return joints


ROLE={
    'pelvis': ('ROOT','L5S1','IF19/10/11','MU027/048-052','AD27-28'),
    'waist': ('L5S1','T12','IF18','MU020-026','AD20-26'),
    'thorax': ('T12','C7','IF16/17','MU015-019','AD09-12/19'),
    'head': ('C7','AO','IF03','proxy','proxy'),
    'upper': ('GH','EL','IF04-09','proxy','proxy'),
    'lower': ('EL','WR','IF04-09','proxy','proxy'),
    'hand': ('WR',None,'IF04-09','proxy','proxy'),
    'thigh': ('HIP','KNEE','IF10-13','MU053-058','AD29-32'),
    'shank': ('KNEE','ANK','IF12-14','MU059-066','AD34-36'),
    'foot': ('ANK','MTP','IF15','MU067-071','AD37-39'),
}


def structure(spec):
    require(set(spec)==set(BASE),'unexpected structure fields')
    require(set(spec['tissues_kg'])==set(PARTS),'incorrect region ID')
    for part in PARTS:
        numbers=spec['tissues_kg'][part]
        require(len(numbers)==4 and all(type(x) in (int,float) and np.isfinite(x) and x>0
                                       for x in numbers), 'nonpositive or invalid tissue '+part)
    for k in ('knee_z_m','half_stance_m','knee_ratio'):
        require(type(spec[k]) in (int,float) and np.isfinite(spec[k]) and spec[k]>0,'bad '+k)
    require(.09<spec['knee_z_m']<.95,'invalid leg length')
    nodes=graph(spec)
    parts={}
    for key in PARTS:
        kind=key.split('.')[0]
        side=key[len(kind):]
        def node(k):
            return k+side if k in Q['mirror'] else k
        def pos(k):
            return nodes[node(k)]['xyz_m']
        a,b,link,mu,ad=ROLE[kind]
        if kind in ('upper','lower','thigh','shank'):
            axes=frame(pos(a)-pos(b))
        elif kind=='hand':
            axes=frame(pos('EL')-pos('WR'))
        else:
            axes=np.eye(3)
        parts[key] = dict(side=side[1:] or 'C',proxy=kind in Q['proxies'],
            start=node(a),end=node(b),attachment=link,muscle_ref=mu,support_ref=ad,
            origin_m=pos(a),frame_rows=axes,structure_id='structure/'+key,
            surface_id='surface/'+key,rest_frame='rest/'+key,edit_id='control/'+key,
            tissue_ids={t:key+'.'+t for t in TISSUES})
    return dict(identity=Q['id'],edition=Q['edition'],seed=Q['seed'],units=Q['units'],
                axes=Q['axes'],density_kg_m3=dict(zip(TISSUES,RHO.tolist())),
                neutral_tick=0,input_sha=digest(spec),joints=nodes,parts=parts)


def stations(kind, spec, vol):
    """Area at constrained cuts in proximal order for limbs, upward for trunk."""
    r=Q['sections'][kind]
    a,b=r['ends']
    if kind=='thigh':
        length=.95-spec['knee_z_m']
    elif kind=='shank':
        length=spec['knee_z_m']-.09
    elif kind in ('upper','lower'):
        p,q=r['path']
        length=np.linalg.norm(np.subtract(Q['joints_m'][p],Q['joints_m'][q]))
    else:
        length=r['z'][1]-r['z'][0]
    mid=(4*vol/length-a-b)/2
    require(mid>0,'infeasible middle section '+kind)
    ratios=r['r'].copy()
    if kind in ('thigh','shank'):
        ratios[2 if kind=='thigh' else 0]=spec['knee_ratio']
    return length,(a,mid,b),ratios
