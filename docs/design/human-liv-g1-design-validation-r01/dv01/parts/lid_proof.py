"""Measure actual Blender trials using complete polygon sections. Reject crossed states."""
from pathlib import Path
import argparse,csv
from hashlib import sha256
import numpy as np
from scipy.spatial import cKDTree
from eye_sections import (DV,meta,readj,digest,Mesh,geometry,STATIONS,SIDES,STEP,make_x,
                          cut_at,opening,edge_values,pack,table,json_save)
from lid_motion import DEFAULT,eye


def sections(v,t,pid,lm):
    # X is unchanged. Cache triangle rows for each full YZ cut. Lower
    # extremities crossed by this plane remain part of the closed section.
    ob=Mesh(v,t)
    low,high=ob.common(0)
    groups={}
    for side,label in SIDES.items():
        def f(key):
            return lm['face'][key+'_screen_'+label][0]
        a,b=f('inner_canthus'),f('outer_canthus')
        groups[side]=[(pos,x,np.flatnonzero((low<=x)&(high>=x))) for pos,x in make_x(a,b)]
    return groups


def ensure_base(v,t,check,files):
    with np.load(files,allow_pickle=False) as f:
        w,q=v.copy(),t.copy()
        w[f['iv']]=f['p']
        q[f['it']]=f['t']
    assert sha256(w).hexdigest()==check['vertices_sha256']
    assert sha256(q).hexdigest()==check['triangles_sha256']
    assert np.array_equal(w[:,0],v[:,0])
    return w,q


def run(cache,folder,pid,work,base):
    check=readj(folder/'check.json')
    rev=check['revision']
    d=meta(pid,rev)
    assert check['study_sha256']==d['blend_sha256'] and check['all_layers_exact_after_reset']
    assert check['sweep_sha256']==digest(base/(pid+'-sweep.csv'))
    assert check['recipe_sha256']==digest(Path(__file__).with_name('lid_motion.py'))
    if 'alternative_sha256' in check:
        assert check['alternative_sha256']==digest(Path(__file__).with_name('lid_rim.py'))
    if 'fold_sha256' in check:
        assert check['fold_sha256']==digest(Path(__file__).with_name('fold_control.py'))
        assert all(digest(base/f)==h for f,h in check['fold_inputs'].items())
    lm=readj(DV/pid/'r07/landmarks.json')
    target={k:x for k,x in readj(DV/pid/rev/'landmarks.json')['face'].items() if x is not None}
    v,t=geometry(cache,d,1,'Body')
    cuts=sections(v,t,pid,lm)
    probes=cKDTree(v).query(np.asarray(list(target.values())))
    globes={}
    for side,group in cuts.items():
        surface=Mesh(*geometry(cache,d,1,'Eye.'+side))
        globes[side]={pos:cut_at(surface,x) for pos,x,_ in group}
    rows=[];effects=[];summary=[];paths={}
    for name,trial in check['cases'].items():
        w,q=ensure_base(v,t,trial,work/(name+'.npz'))
        row=dict(person=pid,revision=rev,case=name)
        moved=np.flatnonzero((w!=v).any(1))
        assert len(moved)==trial['audit']['changed_vertices']
        for i,(key,xyz) in enumerate(target.items()):
            index=int(probes[1][i])
            delta=w[index]-v[index]
            effects.append({**row,'guide':key,'Body_index':index,
                'distance_to_base_xyz_mm':probes[0][i],'dx_mm':delta[0],
                'dy_mm':delta[1],'dz_mm':delta[2],'total_mm':np.linalg.norm(delta)})
        # Narrow limitation to the actual support region of the trial.
        x,y,z=v[moved].T
        assert (abs(x)>10).all() and (abs(x)<65).all()
        assert (abs(z-eye(pid,'R')[3][2])<33).all() and (y>44).all()
        identical=np.array_equal(q,t)
        used=cuts if identical else sections(w,q,pid,lm)
        problem=trial['audit']['problem_pairs']
        for side,group in used.items():
            ob=dict(**row,side=side)
            sweep=[];heights={}
            for pos,x,idx in group:
                main=not pos.isdecimal()
                if problem and not main:
                    continue
                skin=cut_at(Mesh(w,q[idx]),x)
                globe=globes[side][pos]
                if main:
                    paths[name+'_'+side+'_'+pos]=pack(skin)
                if problem:
                    # Projected exposure is undefined with a self-crossing rim.
                    continue
                a=opening(skin,globe)
                lo,hi=max(a,key=lambda t:t[1]-t[0]) if a else ('','')
                width=sum(y-x0 for x0,y in a)
                record={**ob,'position':pos,'x_mm':x,'intervals':len(a),'opening_mm':width,
                        'low_z_mm':lo,'up_z_mm':hi}
                for mark,z in [('up',hi),('low',lo)]:
                    r=edge_values(skin,globe,z,mark=='up') if main and len(a)==1 else ('','','')
                    for k,n in zip(('y_mm','YZ_gap_mm','ray_gap_mm'),r):
                        record[mark+'_'+k]=n
                rows.append(record)
                if main:
                    heights[pos]=width
                else:
                    sweep.append(record)
            samples=[x for x in sweep if x['intervals']]
            total=STEP*sum(x['opening_mm'] for x in samples) if sweep else ''
            largest=max((x['opening_mm'] for x in samples),default=(0 if sweep else ''))
            rate=trial['controls'].get('closure',trial['controls'].get('z_fraction',0.))
            state='reject-intersection' if problem else 'exposed' if samples else 'needs-contact-test'
            summary.append({**ob,'closure_input':rate,'status':state,
                'pairs_on_both_sides':problem,'sampled_area_mm2':total,
                'visible_stations':len(samples) if sweep else '','max_opening_mm':largest,
                'multiple_spans':sum(x['intervals']>1 for x in samples) if sweep else '',
                **{s+'_mm':heights.get(s,'') for s,_ in STATIONS}})
            print(pid,name,side,state,str(total)[:7],str(largest)[:7],flush=True)
    # Pin the baseline against the earlier independent 0.25 mm sweep.
    with (base/(pid+'-sweep.csv')).open() as f:
        neutral={(r['side'],r['position']):r for r in csv.DictReader(f) if r['revision']==rev}
    for r in rows:
        key=r['side'],r['position']
        if r['position'].isdecimal() and (r['case']=='rest' or
            (r['side'],r['case']) in [('L','right'),('R','left')]):
            match=neutral[key]
            assert r['x_mm']==float(match['x_mm']) and r['opening_mm']==float(match['opening_mm'])
    table(folder/'aperture.csv',rows)
    table(folder/'guides.csv',effects)
    table(folder/'summary.csv',summary)
    np.savez_compressed(folder/'sections.npz',**paths)
    with np.load(folder/'sections.npz',allow_pickle=False) as f:
        assert all(np.array_equal(f[k],v,equal_nan=True) for k,v in paths.items())
    json_save(folder/'results.json',dict(same_neutral_sweep=True if 'rest' in check['cases'] else None,
        unilateral_matches_neutral=True if {'right','left'}<=check['cases'].keys() else None,
        person=pid,revision=rev,study_sha256=d['blend_sha256'],
        files={f:digest(folder/f) for f in ('check.json','aperture.csv','guides.csv','summary.csv','sections.npz')}))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('person',choices=('M01','F01'))
    ap.add_argument('work',type=Path)
    ap.add_argument('--template',type=Path,default=DEFAULT)
    a=ap.parse_args()
    run(a.cache,a.folder,a.person,a.work,a.template)
