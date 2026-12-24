"""F01 DV01-09 numerical probes. Supply a fresh build directory.
Regenerate all changes on restored DV01-08 arrays. Keep the original
generation pathway independent of these validation caches.
"""
from pathlib import Path
import argparse,json
import numpy as np
import connection9 as c
from integration import restore as undo8, BEFORE as SEVEN


def load(folder):
    folder=Path(folder)
    with np.load(folder/'surface.npz',allow_pickle=False) as f:
        final=dict(f)
    log=json.loads((folder/'connection-layer.json').read_text())
    path=folder/'connection-layer.npz'
    if c.sha(path)!=log['layer_sha256']:
        raise ValueError('Difference file checksum mismatch')
    with np.load(path,allow_pickle=False) as f:
        base=c.restore(final,f)
    # Verify the earlier connection layer too, including the frozen bra.
    with np.load(folder/'support-layer.npz',allow_pickle=False) as f:
        for name in ('Body','Bra','Briefs'):
            for suffix in ('','_A'):
                p=undo8(name,suffix,base[name+suffix],f)
                c.check(name+suffix,p,SEVEN)
    return base,final


def case(base,spec,settings,side=None,anchors=None):
    data=c.combine(base,spec,settings)
    if anchors:
        c.check_all(data,anchors)
    transformed={}
    for name in c.OBJECTS:
        info={}
        for suffix in ('','_A'):
            tag=name+suffix
            p,q=base[tag],data[tag]
            ids=np.flatnonzero(np.any(q!=p,axis=1))
            if side in ('R','L') and np.any(p[ids,0]*(1 if side=='R' else -1)<=0.):
                raise ValueError('Unilateral support crossed the midline')
            if suffix and not np.array_equal(ids,control):
                raise ValueError('Unilateral support had different pose selections')
            control=ids
            d=q[ids]-p[ids]
            info[tag]=dict(n=len(ids),index_i4_sha256=c.digest(ids.astype('i4')),
                           shift_mm=float(np.linalg.norm(d,axis=1).max(initial=0.)),
                           shift_sha256=c.digest(d),result_sha256=c.digest(q))
        transformed[name]=info
    return transformed


def main(folder):
    base,final=load(folder)
    spec=c.fields(base)
    checks={'neutral':case(base,spec,{},anchors=c.BEFORE)}
    single={}
    for key in c.KEYS:
        row=case(base,spec,{key:1.},side=key[-1])
        if not any(row[obj][obj]['n'] for obj in c.OBJECTS):
            raise ValueError('Inactive support')
        single[key]=row
    for side in 'RL':
        unilateral={k:1. for k in c.KEYS if k.endswith('.'+side)}
        checks[side]=case(base,spec,unilateral,side)
        mixed={'H02.canthus.'+side:.5,'H02.arch.'+side:1.,'H05.chin.'+side:.5,
               'C01.leg.'+side:.5}
        checks['partial_'+side]=case(base,spec,mixed,side)
        if checks['partial_'+side]!=case(base,spec,dict(reversed(list(mixed.items()))),side):
            raise ValueError('Coefficient order changes the surface')
    checks['combined']=case(base,spec,dict.fromkeys(reversed(c.KEYS),1.),anchors=c.FINAL)
    checks['reset']=case(base,spec,{},anchors=c.BEFORE)
    checks['reapplied']=case(base,spec,None,anchors=c.FINAL)
    if checks['combined']!=checks['reapplied'] or checks['neutral']!=checks['reset']:
        raise ValueError('Reapplying a support changed the results')
    immutable=[]
    for tag,array in base.items():
        if tag not in ('Body','Body_A','Briefs','Briefs_A'):
            if not np.array_equal(array,final[tag]):
                raise ValueError('Unexpected immutable part change')
            immutable.append(tag)
    p,t=base['Body'],base['Body_T']
    changed=np.any(p!=final['Body'],axis=1)
    kept=np.all(final['Body'][~changed]==p[~changed])
    z=p[changed,2]
    if not kept or z.min()<1465. or z.max()>1611.:
        raise ValueError('Support extended beyond the head')
    all_fields=np.concatenate([i for name,i,d in spec.values() if name=='Body'])
    if np.any(np.sort(all_fields)!=np.flatnonzero(changed)):
        raise ValueError('Support IDs outside of expected body fields')
    lower=p[:,2]<1465.
    if not np.array_equal(p[lower],final['Body'][lower]):
        raise ValueError('An unrelated figure surface changed')
    if not np.array_equal(base['Briefs'][len(base['Briefs'])//2:],
                          final['Briefs'][len(base['Briefs'])//2:]):
        raise ValueError('The inner panel changed')
    rejected=[]
    for cfg in ({'H02.arch.L':-1.e-5},{'C01.leg.M':.5},{'H05.chin.M':1.01},
                {'H02.canthus.R':True},{'unknown':.5}):
        try:c.validate(cfg)
        except ValueError:rejected.append(cfg)
        else:raise ValueError('Unsupported coefficient was accepted')
    out=dict(person='F01',version='DV01-09',source='DV01-08',
             scope='Static geometry, ordered arrays, subset tests only. No dynamic or perceptual rating.',
             base_restored_exact=True,earlier_layer_undo_to_cp7=True,rerun_exact=True,
             unilateral_crossings=0,order_invariant=True,immutable_arrays=immutable,
             n_unmoved_below_1465=int(lower.sum()),changed_body_z_mm=[float(z.min()),float(z.max())],
             inner_briefs_unchanged=True,coefficient_errors_rejected=rejected,
             single=single,compound=checks)
    (folder/'connection-replay.json').write_text(json.dumps(out,indent=2)+'\n')
    print('F01 DV01-09',len(single),'single,',len(checks),'compound scenarios. Exact undo and replay.')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    main(ap.parse_args().directory)
