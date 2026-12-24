"""Numerical restoration and independent control probes for F01.

Run after build.sh with one generated directory as argument. This script
does not save a new Blender file. It uses the support archive only to check
undo. The normal build starts from the independent F01 fields.
"""
import argparse
from pathlib import Path
import json
import numpy as np
import planes,limbs
from control8 import KEYS,validate
from garments import underwear
from integration import BEFORE,AFTER,check,restore,change,digest,check_archive,OBJECTS


def load(folder):
    check_archive(folder/'surface.npz')
    with np.load(folder/'surface.npz',allow_pickle=False) as f:
        after={tag:f[tag] for name in OBJECTS for tag in (name,name+'_A',name+'_T')}
    before={}
    with np.load(folder/'support-layer.npz',allow_pickle=False) as records:
        for name in OBJECTS:
            before[name+'_T']=after[name+'_T']
            for suffix in ('','_A'):
                key=name+suffix
                before[key]=restore(name,suffix,after[key],records)
    return before,after


def reconstruct(before):
    weights={}
    pose,clothes=underwear(before['Body'],before['Body_T'],weights)
    # Original A-pose data was stored before the small lid/ala offsets.
    # Re-evaluation can differ by an IEEE-754 ulp at stationary head points.
    err=float(np.abs(pose-before['Body_A']).max())
    if err>1.e-10:
        raise ValueError('Pose weights lost registration')
    for name,(p,t,m,a,g) in clothes.items():
        for tag,array in ((name,p),(name+'_A',a),(name+'_T',t),(name+'_G',g)):
            check(tag,array,BEFORE)
    return weights,err


def case(before,weights,settings,expected=None,side=None):
    validate(settings)
    records={}
    for name in OBJECTS:
        p,t,a=(before[name+suffix] for suffix in ('','_T','_A'))
        q,b=change(name,p,t,a,weights,settings)
        if expected:
            check(name,q,expected)
            check(name+'_A',b,expected)
        changed=np.any(p!=q,axis=1)|np.any(a!=b,axis=1)
        if side in ('R','L') and np.any(changed & (p[:,0]*(1 if side=='R' else -1)<=0)):
            raise AssertionError('Unilateral edit crossed midline')
        records[name]=dict(n=int(changed.sum()),max_mm=float(np.linalg.norm(q[changed]-p[changed],axis=1).max(initial=0.)),
                           sha256=digest(q),sha256_A=digest(b))
    return records


def main(folder):
    before,after=load(folder)
    weights,err=reconstruct(before)
    checks={}
    checks['neutral']=case(before,weights,{},BEFORE)
    for side in 'RL':
        values={key:1. for key in KEYS if key.endswith('.'+side)}
        checks[side]=case(before,weights,values,side=side)
        subset={'H02.upper.'+side:1.,'H02.lower.'+side:.5,'H02.cant.'+side:1.,
                'U01.crest.'+side:1.,'U03.carpus.'+side:.5,'L01.patella.'+side:1.}
        checks['partial_'+side]=case(before,weights,subset,side=side)
        if checks['partial_'+side]!=case(before,weights,dict(reversed(list(subset.items()))),side=side):
            raise ValueError('Input order affects the evaluated surface')
    # Exercise each support alone at its tested end, retaining its changed
    # IDs and maximal native displacement. These are numerical probes only.
    single={}
    for key in KEYS:
        side=key[-1]
        row={}
        for name in OBJECTS:
            if key[0]=='H' and name!='Body':continue
            if key[0]=='C' and name!=key.split('.')[1]:continue
            p,t,a=(before[name+suffix] for suffix in ('','_T','_A'))
            if key[0]=='H':
                ids,d=planes.apply(p,{key:1.})
                e=d
            else:
                ids,d,e=limbs.apply(p,a,t,name,weights[name],weights.get(name+'_binding'),{key:1.})
            if side in 'RL' and np.any(p[ids,0]*(1 if side=='R' else -1)<=0.):
                raise AssertionError('Patch crosses the selected side: '+key)
            if len(ids):
                row[name]=dict(n=len(ids),index_i4_sha256=digest(ids.astype('i4')),
                               change_sha256=digest(d),change_A_sha256=digest(e),
                               max_mm=float(np.linalg.norm(d,axis=1).max()))
        if not row:
            raise ValueError('Inactive patch: '+key)
        single[key]=row
    checks['combined']=case(before,weights,dict.fromkeys(reversed(KEYS),1.),AFTER)
    checks['reset']=case(before,weights,{},BEFORE)
    checks['reapplied']=case(before,weights,dict.fromkeys(KEYS,1.),AFTER)
    rejected=[]
    for entry in ({'H02.upper.R':1.01},{'not_registered':.5},{'U01.crest.L':-.03}):
        try:validate(entry)
        except ValueError:rejected.append(entry)
        else:raise AssertionError('Invalid control accepted')
    report=dict(person='F01',version='DV01-08',coefficient_test=[0.,.5,1.],
                probe_scope='Numerical control integrity on neutral surfaces, not usability, animation or guaranteed ranges.',
                single=single,sets=checks,coefficient_errors_rejected=rejected,
                reconstructed_weight_max_error_mm=err,restored_exact=True,
                reapplication_exact=True,unilateral_crossings=0,order_invariant=True)
    (folder/'support-replay.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Restored all CP7 supports, unilateral and compound checks recorded, CP8 exact',len(single))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    main(parser.parse_args().folder)
