"""S3. Estimate a local edit from calibrated first-hit images only.

No reference vertices, latent support settings, evaluation views, labels or
hidden-side samples enter this module. A radial graph is a deliberate limit.
"""
from functools import lru_cache

import numpy as np
from scipy.sparse import csr_matrix, eye
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

from camera import CAM, STEP, load_capture, rays_2d
from generate import change, lock_mask, support_field
from geometry import (LIMIT, Shape, camera_frame, require, topology, unit, xy_local)
from sculpt import check_delta, footprint, laplace


@lru_cache(maxsize=3)
def angular_basis(level):
    rays, faces, _ = topology(level)
    corners = rays[faces]
    return cKDTree(unit(corners.mean(1))), np.linalg.inv(corners.transpose(0,2,1))


def sample_matrix(level, directions):
    """For a unit ray d and triangle directions U, c=inv(U)@d. The intersection
    distance is 1/sum(c_i/r_i). Thus inverse radial samples are linear in 1/r.
    """
    rays, faces, _ = topology(level)
    tree, inv = angular_basis(level)
    idx = tree.query(directions,k=8)[1]
    weights = np.einsum('nkij,nj->nki',inv[idx],directions)
    i = np.arange(len(idx))
    best = weights.min(-1).argmax(1)
    a = weights[i,best]
    require(np.min(a)>-1.e-7,'ray outside angular triangulation')
    return csr_matrix((a.ravel(), faces[idx[i,best]].ravel(), np.arange(0,3*len(i)+1,3)),
                      shape=(len(i),len(rays)))


def observations(item, reference_file, before_file):
    ref, ref_n, confidence = load_capture(reference_file,'observe')
    cand, cand_n, valid = load_capture(before_file,'observe',item.sha)
    points, weights, view_id = [],[],[]
    changes = {}
    for i, (origin, ray) in enumerate(rays_2d(CAM['observe'])):
        name = list(CAM['observe'])[i]
        known = (confidence[i]>0) & (valid[i]>0)
        both = known & (ref[i]>0) & (cand[i]>0)
        changes[name] = dict(
            mask_pixels=int((known & ((ref[i]>0)!=(cand[i]>0))).sum()),
            joint_pixels=int(both.sum()),
            depth_rms_mm=float(np.mean((ref[i][both]-cand[i][both])**2)**.5) if both.any() else None,
            mean_normal_deg=float(np.rad2deg(np.arccos((ref_n[i][both]*cand_n[i][both]).sum(1)
                                                        .clip(-1,1))).mean()) if both.any() else None)
        angle = ref_n[i] @ (-ray)
        trusted = known & (ref[i]>0) & (angle>=LIMIT['min_incidence'])
        if not trusted.any():
            continue
        p = origin[trusted] + ray*ref[i][trusted,None]
        d = unit(p)
        A = sample_matrix(item.level,d)
        predicted = d / (A@(1./item.r))[:,None]
        # Reproject the candidate hits. A point behind another surface is not
        # an observation. Permit one pixel of slant-dependent depth quantisation.
        uv = predicted @ camera_frame(CAM['observe'][name]).T
        ij = np.rint((CAM['pixels']-1)*.5 + uv[:,:2]*[1./STEP,-1./STEP]).astype(int)
        x,y = ij.T
        require(((ij>=0)&(ij<CAM['pixels'])).all(), 'outside sensor')
        incidence = cand_n[i,y,x] @ (-ray)
        different = abs((CAM['distance']-uv[:,2])-cand[i,y,x])
        visible = ((incidence>LIMIT['min_incidence']) & (valid[i,y,x]>0)
                   & (different*np.maximum(.05,incidence)<STEP))
        points.append(p[visible])
        weights.append((angle[trusted]*confidence[i][trusted]*valid[i,y,x])[visible])
        view_id.append(np.full(visible.sum(),i))
    require(points and sum(map(len,points))>=LIMIT['min_signal_pixels'], 'no trusted overlap')
    p = np.vstack(points)
    return (sample_matrix(item.level,unit(p)),np.linalg.norm(p,axis=1),
            np.concatenate(weights),np.concatenate(view_id),changes)


def estimate(item, matrix, measured, reliability, allowed, prior):
    """Regularised inverse-depth fit with hard zero rows outside the stroke."""
    idx = np.flatnonzero(allowed)
    require(len(idx)>=6, 'underconstrained support')
    m = matrix[:,idx]
    sel = (m.getnnz(axis=1)>0)
    a = m[sel]
    error = 1./measured[sel] - matrix[sel]@(1./prior)
    w = reliability[sel]**.5
    wa = a.multiply(w[:,None]).tocsr()
    L = laplace(item.level)[:,idx]
    # Constrain curvature of the correction field; no smoothing of the base.
    H = wa.T@wa + .044*(L.T@L) + .000002*eye(len(idx))
    correction = spsolve(H.tocsc(),wa.T@(w*error))
    r = prior.copy()
    r[idx] = 1./(1./prior[idx]+correction)
    return r


def propose(item, reference_file, before_file, locked=()):
    A, distances, confidence, view, raw = observations(item,reference_file,before_file)
    fixed = lock_mask(item,locked)
    seen = np.asarray(A.T@confidence).ravel()>.04
    full = estimate(item,A,distances,confidence,seen,item.r)
    diff = full-item.r
    claims = {}
    for support in item.spec['supports']:
        name = support['id']
        _, t = xy_local(item.rays,support)
        mask = t < 1.-LIMIT['collar']
        cover = float(np.mean(seen[mask]))
        require(cover>=LIMIT['known_min_fraction'], 'insufficient coverage: '+name)
        signal = mask & (abs(diff)>LIMIT['residual_mm'])
        claims[name] = dict(coverage=cover, hits=int(signal.sum()),
                            energy=float(diff[signal]@diff[signal]))
    name = max(claims,key=lambda k:claims[k]['energy'])
    report = dict(source=item.sha, region=name, evidence=claims, projection=raw)
    if claims[name]['hits'] < LIMIT['min_signal_pixels']:
        require(np.count_nonzero(abs(diff)>LIMIT['residual_mm'])<LIMIT['min_signal_pixels'],
                'difference outside supported area')
        report.update(action='unchanged',region=None)
        return item, report
    require(name not in locked, 'observed difference is locked')
    require(sum(v['hits']>=LIMIT['min_signal_pixels'] for v in claims.values())==1,
            'multiple independent defects')
    support = item.region(name)
    xy,t = xy_local(item.rays,support)
    local = (t<1.-LIMIT['collar']) & seen
    peak_idx = np.argmax(abs(diff)*local)
    amplitude = float(diff[peak_idx])
    sign = 1 if amplitude>0 else -1
    half = local & (sign*diff >= .5*abs(amplitude))
    center = np.average(xy[half],axis=0,weights=abs(diff[half]))
    # Solid angle, accounting for unequal weights at different latitudes.
    p = item.rays[item.faces]
    area = 2*np.arctan2(np.abs(np.linalg.det(p)),1.+(p*np.roll(p,1,axis=1)).sum((1,2)))
    omega = float(area @ half[item.faces].mean(1))
    radius = float(np.rad2deg(np.arccos(np.clip(1.-omega/(2*np.pi),-1.,1.))))
    action = ('push' if sign<0 else 'restore_support'
              if radius>=LIMIT['broad_half_radius_deg'] else 'pull')
    op = dict(op='fit',region=name,center=[0,0],radius=1.5,locked=list(locked))
    domain = footprint(item,op)>0
    # A broad loss first changes the semantic support, preserving residual
    # material. Local inverse-depth detail follows in exactly the same frame.
    prior = item
    if action=='restore_support':
        field = support_field(item.rays,support,item.spec['seed'])
        h = field[local]
        gain = float((diff[local]@h)/(h@h))
        gain = min(gain,LIMIT['max_move_mm'],18.-support['height'])
        if gain>0:
            prior = change(item,{name+'.height':support['height']+gain},locked)
    # A pinned isolated hole in a moving support creates a new crease. Permit
    # only one- or two-vertex islands completely surrounded by observed,
    # editable support. This changes neither coverage nor observation counts.
    # Larger gaps, missing boundaries and locked vertices remain immutable.
    from scipy.sparse.csgraph import connected_components
    graph = laplace(item.level).copy()
    graph.setdiag(0)
    graph.eliminate_zeros()
    graph.data[:] = 1.
    holes = np.flatnonzero(domain & ~seen)
    fill = np.zeros_like(seen)
    if holes.size:
        n,labels = connected_components(graph[holes][:,holes],directed=False)
        touches = (graph@(~domain).astype(float))[holes]>0
        boundary = np.bincount(labels,weights=touches,minlength=n)>0
        small = np.bincount(labels,minlength=n)<=2
        fill[holes] = (small & ~boundary)[labels]
    active = domain & (seen | fill)
    adjusted = np.where(active,prior.r,item.r)
    r = estimate(item,A,distances,confidence,active,adjusted)
    report['inferred_indices'] = np.flatnonzero(fill).tolist()
    report['inference'] = 'curvature of the residual on enclosed holes only'
    result = check_delta(prior,r,domain)
    check_delta(item,r,domain & ~fixed)
    changed = abs(r-item.r)
    visible = ((A @ (changed>LIMIT['residual_mm']).astype(float))>.5)
    counts = np.bincount(view[visible],minlength=len(CAM['observe']))
    report.update(action=action,operation=op,center_uv=center.tolist(),half_radius_deg=radius,
                  recommended_peak_mm=amplitude,actual_peak_mm=float(changed.max()),
                  changed=int((changed>0).sum()),support_delta_mm=prior.region(name)['height']-support['height'],
                  affected_pixels=dict(zip(CAM['observe'],counts.tolist())),
                  expected='reduce depth and normal discrepancy without moving locked supports',
                  candidate=result.sha)
    return result, report
