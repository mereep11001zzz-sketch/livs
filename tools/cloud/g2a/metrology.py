"""Primary integral via signed tetrahedra. No access to analytical case answers."""
import numpy as np
from common import LIMIT, require


def shift(mass, delta):
    """Addition to inertia about a point displaced from the mass center."""
    d = np.asarray(delta, dtype=float)
    return mass*((d @ d)*np.eye(3)-np.outer(d, d))


def moments(vertices, faces, density):
    require(np.isfinite(density) and density > 0, 'invalid density')
    v = np.asarray(vertices, dtype=float)
    center = (v.min(axis=0)+v.max(axis=0))*.5
    xyz = v - center
    tri = xyz[faces]
    signed = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2]))/6
    volume = signed.sum()
    require(np.isfinite(volume) and volume > 0, 'negative or zero signed volume')
    # Unit simplex means E[lambda_i lambda_j] = (1 + delta_ij) / 20.
    s = tri.sum(axis=1)
    r = (signed @ s)/(4*volume)
    q = (s.T*signed) @ s
    for k in range(3):
        q += (tri[:, k].T*signed) @ tri[:, k]
    q = density*(q/20 - volume*np.outer(r, r))
    return dict(volume_m3=volume, mass_kg=volume*density, com_m=r+center,
                inertia_kg_m2=np.eye(3)*np.trace(q)-q)


def combine(rows):
    mass = sum(x['mass_kg'] for x in rows)
    c = sum(x['mass_kg']*np.array(x['com_m']) for x in rows)/mass
    inertia = sum(np.asarray(x['inertia_kg_m2']) + shift(x['mass_kg'], x['com_m']-c)
                  for x in rows)
    return dict(volume_m3=sum(x['volume_m3'] for x in rows), mass_kg=mass, com_m=c,
                inertia_kg_m2=inertia)


def errors(actual, reference, *, box=False):
    a = np.asarray(actual['inertia_kg_m2'])
    b = np.asarray(reference['inertia_kg_m2'])
    tol = np.maximum(LIMIT['kg_m2_floor'], LIMIT['box_component_ratio']*abs(b)
                     if box else LIMIT['matrix_peak_ratio']*np.max(abs(b)))
    return dict(mass_kg=abs(actual['mass_kg']-reference['mass_kg']),
                com_m=np.max(abs(np.array(actual['com_m'])-reference['com_m'])),
                component_abs_kg_m2=np.max(abs(a-b)), component_tol_ratio=np.max(abs(a-b)/tol))


def within(err):
    return bool(err['mass_kg'] <= LIMIT['kg'] and err['com_m'] <= LIMIT['m']
                and err['component_tol_ratio'] <= 1.)


def same_boundary(left_id, right_id, left, right, left_keys, right_keys):
    """Require the same semantic contour in the same canonical order, not just area."""
    require(left_id == right_id, 'boundary id or side')
    require(np.array_equal(left_keys, right_keys), 'point correspondence')
    require(len(np.unique(left_keys)) == len(left_keys), 'duplicate boundary id')
    require(left.shape == right.shape and
            np.max(abs(left-right)) <= LIMIT['seam_coordinate_m'], 'moved boundary')
