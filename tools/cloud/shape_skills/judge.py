"""Independent gates. Only this evaluation stage may see measured holdouts and truth."""
from pathlib import Path

import numpy as np

from camera import CAM, load_capture
from correct import sample_matrix
from generate import lock_mask
from geometry import LIMIT, Refused, frame, geometry_stats, require, xy_local


def compare(reference, trial, source, split):
    ref, nr, cr = load_capture(Path(reference)/(split+'.npz'),split)
    test, nt, ct = load_capture(Path(trial)/(split+'.npz'),split,source)
    result = {}
    for i,key in enumerate(CAM[split]):
        known = (cr[i]>0) & (ct[i]>0)
        both = known & (ref[i]>0) & (test[i]>0)
        require(both.sum()>LIMIT['min_signal_pixels'], 'missing evaluation view: '+key)
        u,v = nr[i][both],nt[i][both]
        angle = np.rad2deg(np.arctan2(np.linalg.norm(np.cross(u,v),axis=1),(u*v).sum(1)))
        result[key] = dict(count=int(both.sum()), depth_mm=rms(ref[i][both]-test[i][both]),
                           normal_deg=rms(angle),
                           mask_px=int((known & ((ref[i]>0)!=(test[i]>0))).sum()))
    return result


def rms(x):
    return float(np.mean(np.square(x))**.5)


def aggregate(views, field):
    return float(np.average([v[field]**2 for v in views.values()],
                            weights=[v['count'] for v in views.values()])**.5)


def sections(model, region, center=None):
    """Two meridians through the support axis, plus one through the estimated defect."""
    cfg = model.region(region)
    x,y,z = frame(cfg['axis'])
    extent = np.deg2rad(cfg['span'])
    angles = np.linspace(-extent, extent, 301)[:,None]
    axes = [x,y]
    if center is not None and np.linalg.norm(center)>1.e-5:
        a,b = center/np.linalg.norm(center)
        axes.append(a*x+b*y)
    d = np.concatenate([z*np.cos(angles)+v*np.sin(angles) for v in axes])
    radii = 1./(sample_matrix(model.level,d)@(1./model.r))
    return radii.reshape(len(axes),-1)


def assess(target, before, after, proposal, ref_path, raw_path, new_path):
    """Read-only check. The edited object is opt-in; fail closed on missing evidence."""
    require(before.sha==proposal['source'] and before.level==after.level==target.level,
            'unsynchronized samples or source')
    name = proposal['region']
    support = before.region(name)
    fixed = lock_mask(before,proposal['operation']['locked'])
    fixed |= xy_local(before.rays,support)[1] >= 1.-LIMIT['collar']
    drift = float(abs(after.r-before.r)[fixed].max())
    old = geometry_stats(before)
    new = geometry_stats(after)
    fail = []
    if drift>LIMIT['max_drift_mm']:
        fail.append('protected movement')
    if np.max(abs(after.r-before.r))>LIMIT['max_move_mm']:
        fail.append('excess motion')
    if new['max_dihedral_deg']>old['max_dihedral_deg']+LIMIT['dihedral_slack_deg']:
        fail.append('new crease')
    if new['euler']!=2:
        fail.append('topology')
    center = np.array(proposal['center_uv'])
    cuts = [sections(m,name,center) for m in (target,before,after)]
    section_error = [rms(c-cuts[0]) for c in cuts[1:]]
    if section_error[1] > LIMIT['section_ratio']*section_error[0]:
        fail.append('section')
    peak = [float(np.max(abs(m.r-target.r))) for m in (before,after)]
    if peak[1]>LIMIT['shape_peak_mm']:
        fail.append('peak')
    report = dict(drift_mm=drift,section_mm=section_error,peak_mm=peak,
                  volume_mm3=[target.volume(),old['volume_mm3'],new['volume_mm3']],
                  dihedral_deg=[old['max_dihedral_deg'],new['max_dihedral_deg']])
    for split,ratio in [('observe','observed_ratio'),('reserve','reserved_ratio')]:
        a = compare(ref_path,raw_path,before.sha,split)
        b = compare(ref_path,new_path,after.sha,split)
        scores = {}
        for field,limit in [('depth_mm',ratio),('normal_deg','normal_ratio')]:
            x,y = aggregate(a,field),aggregate(b,field)
            scores[field]=[x,y]
            if x<=0 or y>x*LIMIT[limit]:
                fail.append(split+' '+field)
        for key in a:
            for field,slack in [('depth_mm','depth_slack_mm'),('normal_deg','normal_slack_deg'),
                                ('mask_px','contour_slack_px')]:
                if b[key][field]>a[key][field]+LIMIT[slack]:
                    fail.append(key+' '+field)
        report[split]=dict(**scores,views={k:[[a[k][f],b[k][f]] for f in
                              ['depth_mm','normal_deg','mask_px']] for k in a})
    report.update(source=before.sha,candidate=after.sha,reasons=fail,technical=not fail)
    return report


def decide(before, trial, evidence, visual=None):
    """A technical failure can never be overruled by an appearance vote."""
    require(before.sha==evidence['source'] and trial.sha==evidence['candidate'],
            'decision for a different pair')
    if evidence['reasons'] or not evidence['technical']:
        return before, 'rollback'
    if visual is None:
        return before, 'pending_visual'
    require(visual.get('source')==before.sha and visual.get('candidate')==trial.sha
            and isinstance(visual.get('reason'),str) and visual['reason'].strip(),
            'missing or unbound independent review')
    if visual.get('improved') is True and visual.get('regression') is False:
        return trial, 'keep_for_test'
    return before, 'rollback'
