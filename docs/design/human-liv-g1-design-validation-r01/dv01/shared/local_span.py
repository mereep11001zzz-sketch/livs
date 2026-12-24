"""Disambiguate contours that include more than one region of a connected Body.

The original measurements are immutable. This supplement evaluates chords on those exact
cuts, as well as the change in arm/trunk connectivity in a short vertical sweep.
"""
from pathlib import Path
import argparse
import csv
import json

import numpy as np
from cut import inside, bounds, plane, table, json_save
from checkpoint import profiles
from identity import readj, digest
from measure import loadmesh,joints


def intervals(loops,axis,k):
    """Sorted material intervals at the specified orthogonal coordinate. Half-open endpoints."""
    hits=[]
    for q in loops:
        p=np.roll(q,-1,axis=0)
        y=q[:,1-axis]
        w=p[:,1-axis]
        sel=(y>k)!=(w>k)
        s=(k-y[sel])/(w[sel]-y[sel])
        hits.extend(q[sel,axis]+s*(p[sel,axis]-q[sel,axis]))
    hits.sort()
    assert len(hits)%2==0
    return [(float(a),float(b)) for a,b in zip(hits[::2],hits[1::2]) if b-a>1e-6]


def near_zero(seg):
    for a,b in seg:
        if a<=0<=b:return (a,b)
    return (None,None)


def rounded(x):return round(float(x),4) if x is not None else ''


def arm_bridge(loops,j,z):
    """Check *one and the same* outer loop around the origin and the upper-arm guide."""
    q=next((poly for poly in loops if inside(poly,[0.,0.])),None)
    if q is None:return '-',None
    arms=''
    for side in ('R','L'):
        a=j['shoulder.'+side]
        b=j['elbow.'+side]
        t=(a[2]-z)/(a[2]-b[2])
        if not 0<=t<=1:continue
        c=(a+(b-a)*t)[:2]
        if inside(q,c):arms+=side
    return arms or 'none',bounds(q)[0]


def annotate(study,cache,out):
    meta=readj(study/'readback.json')
    assert meta['blend_sha256']==digest(study/'study.blend')
    lm=readj(study/'landmarks.json')
    assert digest(study/'landmarks.json')==meta['landmarks_sha256']
    out.mkdir(parents=True,exist_ok=True)
    rows=[];feet=[];sweep=[];proof=[]
    for frame in (1,2):
        items=profiles(study,frame)
        j=joints(lm,frame)
        md=meta['frames'][str(frame)]['Body']
        prefix=study/f'measure/sections-{frame}'
        assert readj(prefix.with_suffix('.json'))['body_geometry_sha256']==md['geometry_sha256']
        data={r['curve']:r for r in csv.DictReader(prefix.with_suffix('.csv').open(encoding='utf8'))}
        for name,(p,loops) in items.items():
            if p['selected'] is None:continue
            base=dict(person=meta['person'],revision=meta['revision'],frame=frame,plane=name)
            part=p['region']
            info=data[f"{name}__{p['selected']}"]
            role=info['role']
            flags=[]
            span=np.array([float(info['width_u_mm']),float(info['depth_v_mm'])])
            arm=''
            if role=='joined_region':flags.append('joined')
            if role=='nearest_only':flags.append('outside')
            if name in ('H15','H16','T01'):flags.append('neck_base')
            if part=='torso' and name in ('T01','T02','T03','T04','T05','T06','T07','T08'):
                arm,_=arm_bridge(loops,j,p['center'][2])
                if arm not in ('none','-'):flags.append('arms')
            if part=='head' and name[1:].isdigit() and 4<=int(name[1:])<=11:flags.append('check_ears')
            if part=='foot':
                assert np.allclose(np.abs(p['v']),[0,0,1]) and abs(p['u'][2])<1.e-5
                flags.append('vertical_foot')
                if span[1]>200:flags.append('extends_above_foot')
                for h in [3.,9.,16.,30.,45.,65.,90.]:
                    v=(h-p['center'][2])/p['v'][2]
                    seg=intervals(loops,0,v)
                    sign=1 if name.endswith('_R') else -1
                    use=[]
                    for a,b in seg:
                        x=lambda u:sign*(p['center'][0]+u*p['u'][0]+v*p['v'][0])
                        assert x(a)*x(b)>0
                        if x(a)>0:use.append((a,b))
                    trunk=(use[-1][1]-use[0][0]) if use else None
                    occupied=sum(b-a for a,b in use)
                    feet.append(dict(**base,z_mm=h,axis_v=rounded(v),pieces=len(use),
                        extent_u_mm=rounded(trunk),material_u_mm=rounded(occupied) if use else '',
                        intervals_u_mm=json.dumps([[rounded(a),rounded(b)] for a,b in use],separators=(',',':'))))
            result=dict(**base,curve=info['curve'],role=role,arms_in_center_loop=arm,
                        flags='|'.join(flags),curve_width_mm=rounded(span[0]),curve_depth_mm=rounded(span[1]))
            for i,k in enumerate(('u','v')):
                # All selected non-profile anchor positions in this series are the plane origins.
                assert np.linalg.norm(np.array(p['anchor'])-p['center'])<.002
                a,b=near_zero(intervals(loops,i,0.))
                if a is not None:
                    assert p['anchor_inside'] and b-a<span[i]+.002,(name,frame,span,a,b)
                result[k+'_neg_mm']=rounded(a)
                result[k+'_pos_mm']=rounded(b)
                result[k+'_chord_mm']=rounded(b-a) if a is not None else ''
            rows.append(result)
        mesh=loadmesh(cache,md)
        reference=items['T06'][0]['center'][2]
        def probe(z):
            q=plane('sweep','thorax','torso',[0,0,z])
            loops,off=mesh.lines(q)
            arm,width=arm_bridge(loops,j,z+off)
            return dict(person=meta['person'],revision=meta['revision'],frame=frame,
                        z_mm=round(z+off,6),vs_T06_mm=round(z+off-reference,6),loops=len(loops),
                        arms_in_center_loop=arm,center_curve_width_mm=rounded(width))
        # From inside both drawn upper-arm axes to just below the shoulders.
        lo=max(j['elbow.'+s][2] for s in 'RL')+1.
        hi=min(j['shoulder.'+s][2] for s in 'RL')-1.
        grid=np.unique(np.r_[np.arange(lo,hi,4.),hi,reference+np.array([-6,-4,-2,0,2,4,6])])
        samples=[probe(z) for z in grid if lo<=z<=hi]
        primary=next(r for r in samples if abs(r['vs_T06_mm'])<.002)
        assert abs(primary['center_curve_width_mm']-float(data['T06__'+str(items['T06'][0]['selected'])]['width_u_mm']))<.01
        fine=[]
        for a,b in zip(samples[:-1],samples[1:]):
            if a['arms_in_center_loop']==b['arms_in_center_loop']:continue
            for s in 'RL':
                if (s in a['arms_in_center_loop'])==(s in b['arms_in_center_loop']):continue
                left,right=a,b
                while right['z_mm']-left['z_mm']>.025:
                    mid=probe((left['z_mm']+right['z_mm'])*.5)
                    fine.append(mid)
                    if (s in left['arms_in_center_loop'])==(s in mid['arms_in_center_loop']):left=mid
                    else:right=mid
                proof.append(dict(person=meta['person'],revision=meta['revision'],frame=frame,side=s,
                            z_low_mm=left['z_mm'],z_high_mm=right['z_mm'],
                            joined_above=s in right['arms_in_center_loop'],
                            T06_mm=reference,arms_at_T06=primary['arms_in_center_loop']))
        sweep+=sorted({r['z_mm']:r for r in samples+fine}.values(),key=lambda r:r['z_mm'])
        del mesh
    table(out/'anchor-chords.csv',rows)
    table(out/'foot-slices.csv',feet)
    table(out/'arm-sweep.csv',sweep)
    table(out/'arm-transitions.csv',proof)
    json_save(out/'span.json',dict(study_sha256=meta['blend_sha256'],chords=len(rows),feet=len(feet),
             sampled_arm_levels=len(sweep),brackets=len(proof),
             scope='Non-profile closed contours vs axis chords and bounded rays. Chords may include adjoining regions. Feet separated by world X sign below 91 mm. Arm guide from shoulder to elbow, sampled at 4 mm intervals plus T06 offsets, changes bracketed to 0.025 mm. Not an anatomical segmentation.'))
    print(meta['person'],meta['revision'],len(rows),len(feet),
          [(t['frame'],t['side'],t['z_low_mm'],t['arms_at_T06']) for t in proof],flush=True)


def selfcheck():
    a=np.array([[-2.,-1.],[2,-1.],[2,3.],[-2,3.]])
    b=a.copy()*.25
    assert intervals([a],0,0)==[(-2.,2.)] and intervals([a],1,0)==[(-1.,3.)]
    assert intervals([a,b[::-1]],0,0)==[(-2.,-.5),(.5,2.)]
    assert near_zero(intervals([a,b],0,0))==(None,None)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('study',type=Path)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--out',type=Path)
    a=parser.parse_args()
    selfcheck()
    annotate(a.study,a.cache,a.out or a.study/'measure/local')
