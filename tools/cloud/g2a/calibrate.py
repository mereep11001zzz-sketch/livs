"""G2a-0. Calibration only: two integrators, known solids and preregistered negatives."""
import math
import time
import numpy as np
from common import RULES, LIMIT, ROOT, DOCS, require, save, digest, file_sha
from metrology import moments, shift, errors, within, same_boundary, combine
from independent import measure, physical


def box_mesh(size, center):
    xy = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    v = np.array([[a, b, z] for z in (-1, 1) for a, b in xy])*np.asarray(size)/2+center
    f = [(2,1,0), (0,3,2), (4,5,6), (6,7,4)]
    for i in range(4):
        k = (i + 1) % 4
        f.extend([(i,k,k+4), (i,k+4,i+4)])
    return v, np.array(f)


def both(v, f, rho):
    measured = moments(v, f, rho)
    check = measure(v, f, rho)
    require(physical(measured['inertia_kg_m2']), 'unphysical primary tensor')
    return measured, check


def compare_box(measured, ref):
    delta = errors(measured, ref, box=True)
    require(within(delta), 'box mass, CoM or inertia out of tolerance')
    a, b = [np.asarray(q['inertia_kg_m2']) for q in (measured,ref)]
    active = abs(b) > LIMIT['kg_m2_floor']
    require(physical(a) and (a[active]*b[active] > 0).all(), 'box sign or principal inequality')
    return delta


def about_origin(q):
    return {**q, 'inertia_kg_m2':q['inertia_kg_m2']+shift(q['mass_kg'], q['com_m'])}


def boxes(bad):
    b = RULES['box']
    size = np.array(b['size_m'])
    delta = np.array(b['center_offset_m'])
    rho, mass = b['density'], b['mass_kg']
    principal = np.diag(mass/12*(size@size - size**2))
    output = {}
    for name, deg, displaced, transform in [
            ('center',0,False,False), ('offset',0,True,False),
            ('yaw45',45,True,False), ('yaw90',90,True,False), ('TR01_45',45,True,True)]:
        x = math.radians(deg)
        c, s = math.cos(x), math.sin(x)
        R = np.array([[c,-s,0],[s,c,0],[0,0,1]])
        if transform:
            R = np.array(b['TR01']) @ R
        d = delta if displaced else np.zeros(3)
        v, f = box_mesh(size, d)
        v = v @ R.T
        measured, check = both(v, f, rho)
        ref = dict(mass_kg=mass, com_m=R @ d, inertia_kg_m2=R @ principal @ R.T)
        # Independent closed form in the unrotated local frame.
        ref0 = {**ref, 'inertia_kg_m2':R @ (principal+np.diag([0.,1.,1.])*mass*d[0]**2) @ R.T}
        extent_error = max(abs(np.ptp(v @ R, axis=0)-size))
        require(extent_error <= LIMIT['m'], 'box extents')
        checks = [compare_box(q,ref) for q in (measured,check)]
        checks.extend(compare_box(about_origin(q),ref0) for q in (measured,check))
        output[name] = dict(rotation=R, reference=ref, analytic_origin=ref0['inertia_kg_m2'],
                            mesh=measured, flux=check, max_dimension_error_m=extent_error,
                            tetra_origin=about_origin(measured)['inertia_kg_m2'],
                            flux_origin=about_origin(check)['inertia_kg_m2'], errors=checks)
        if transform:
            w = np.array(b['invalid_transform']) @ np.array(b['TR01']).T
            wrong = measure(v @ w.T, f, rho)
            bad('wrong_frame', lambda: compare_box(wrong,ref))
            lost = {**measured,'inertia_kg_m2':np.diag(np.diag(measured['inertia_kg_m2']))}
            bad('lost_cross_terms', lambda: compare_box(lost,ref))
            bad('parallel_axis_twice', lambda: compare_box(about_origin(about_origin(check)),ref0))
            require(abs(check['inertia_kg_m2'][0][2]-.010) < 1e-5 and
                    np.allclose(check['com_m'],[-.070710678,0,.070710678],atol=1e-8), 'TR01 sign')
    require(abs(output['yaw45']['flux']['inertia_kg_m2'][0][1]+.010) < 1e-5, 'LIVS sign')
    bad('impossible_principal_moments',lambda:require(physical(np.diag(b['invalid_diagonal'])),
                                                     'principal triangle inequality'))
    bad('hole', lambda:measure(v,f[:-1],rho))
    bad('one_inverted_face',lambda:measure(v,np.vstack([f[0,::-1],f[1:]]),rho))
    bad('all_inverted',lambda:measure(v,f[:,::-1],rho))
    bad('duplicate_face',lambda:measure(v,np.vstack([f,f[:2]]),rho))
    bad('zero_density',lambda:measure(v,f,0.))
    # Check a signed cavity, a two-part partition, and the same contour identity.
    v, f = box_mesh(size, np.zeros(3))
    inner = v*.5
    shells = both(np.vstack([v,inner]),np.vstack([f,8+f[:,::-1]]),rho)
    core = both(inner, f, rho)
    ref = output['center']['reference']
    restored = [combine([a,b]) for a,b in zip(shells,core)]
    for shell, q in zip(shells,restored):
        require(abs(shell['mass_kg']-mass*7/8)<=LIMIT['kg'],'shell partition')
        compare_box(q,ref)
    def seam(a, side, w):
        same_boundary('split.R', side, v[:4], w, np.arange(4), np.array(a))
    seam(range(4),'split.R',v[:4])
    bad('duplicate_boundary',lambda:seam([0,1,2,2],'split.R',v[:4]))
    bad('seam_moved',lambda:seam(range(4),'split.R',v[:4]+[0,.002,0]))
    bad('wrong_side',lambda:seam(range(4),'split.L',v[:4]))
    return dict(cases=output, shell=shells, core=core, restored=restored)


def taper_mesh(kind, n, half):
    spec = RULES['taper']
    ratio = spec['ratio']
    area = np.array(spec['area_m2'])
    t = np.linspace(0,1,2*half+1)
    phi = np.arange(n)*2*np.pi/n
    ring = np.c_[np.cos(phi)*math.sqrt(ratio/np.pi), np.sin(phi)/math.sqrt(np.pi*ratio)]
    r = (np.sqrt(np.interp(t,[0,.5,1],area)) if kind=='area-linear'
         else np.interp(t,[0,.5,1],np.sqrt(area)))
    z = spec['length_m']*t
    xy = r[:,None,None]*ring[None,:,:]
    v = np.c_[xy.reshape(-1,2), np.repeat(z,n)]
    q = np.arange(2*half*n)
    k = np.where((q+1)%n==0, q+1-n, q+1)
    j = np.arange(n)
    h = (j+1)%n
    faces = np.vstack([np.c_[q,k,k+n], np.c_[q,k+n,q+n],
                       np.c_[h,j,np.full(n,len(v))],
                       np.c_[j+len(q),h+len(q),np.full(n,len(v)+1)]])
    return np.vstack([v,[0,0,0],[0,0,z[-1]]]),faces


def taper():
    t = RULES['taper']
    a,b,c = t['area_m2']
    L, rho = t['length_m'], t['density']
    target = L*(a+2*b+c)/4
    frustum = L/6*(a+2*b+c+math.sqrt(a*b)+math.sqrt(b*c))
    n, half = t['around'][-1],t['rings_per_half'][-1]
    rows = []
    controls = [(t['rejected'],n,1)]
    controls += [(t['accepted'],m,half) for m in t['around'][:-1]]
    controls += [(t['accepted'],n,k) for k in t['rings_per_half']]
    for kind,s,k in controls:
        v,f = taper_mesh(kind,s,k)
        a1,b1 = both(v,f,rho)
        require(within(errors(a1,b1,box=True)), 'taper integrals disagree')
        factor = np.sinc(2./s)
        exact = a1['volume_m3']/factor
        err = abs(target - b1['volume_m3'])*rho
        rows.append(dict(mode=kind, around=s, steps_per_half=k, mesh=a1, flux=b1,
                         angular_deficit_m3=exact-a1['volume_m3'], axial_deficit_m3=target-exact,
                         abs_mass_error_kg=err, meets_mass=bool(err<=LIMIT['kg'])))
    require(not rows[0]['meets_mass'] and rows[-1]['meets_mass'], 'taper negative not discriminated')
    require(abs(rows[0]['axial_deficit_m3']-(target-frustum))<1e-12,'radius reference')
    angular = [q['angular_deficit_m3'] for q in rows[1:] if q['steps_per_half']==half]
    axial = [q['axial_deficit_m3'] for q in rows[1:] if q['around']==n]
    require(max(np.diff(angular))<0 and max(np.diff(axial))<0,'discretization convergence')
    return dict(reference_m3=target, frustum_m3=frustum,
                ideal_mass_shortfall_kg=(target-frustum)*rho, sweeps=rows)


def run(out):
    started = time.monotonic()
    out.mkdir(parents=True,exist_ok=False)
    refused = {}
    def bad(key, fn):
        try:
            fn()
        except ValueError as err:
            refused[key]=str(err)
            return
        raise RuntimeError('missed required negative '+key)
    box = boxes(bad)
    require(sorted(refused)==sorted(RULES['box']['invalid']), 'missing negative')
    report = dict(protocol=digest(RULES), meter=file_sha(ROOT/'independent.py'),
                  holdout_seal=file_sha(DOCS/'holdout-seal.json'), box=box, negatives=refused,
                  taper=taper(), stage='G2a-0', passed=True)
    save(out/'calibration.json',report)
    save(out/'elapsed.json',dict(calibrate_seconds=time.monotonic()-started))
    print('G2a-0',len(box['cases']),'frames,',len(refused),'negatives plus taper',digest(report))
