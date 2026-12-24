"""F01 DV01-09. Local corrections on a freshly generated DV01-08.
All source poses and all recorded triangles are checked before use.
No stored coordinates, deltas or external mesh enter the production recipe.
"""
from pathlib import Path
import json
import numpy as np
from integration import AFTER,check,boundary,digest,sha
from field import gate
from canthus9 import local_shape
from brow9 import arch
from labial9 import chin
from leg9 import turning_edge

ROOT=Path(__file__).resolve().parent
BEFORE=AFTER
FINAL=dict(BEFORE,**json.loads((ROOT/'anchors9.json').read_text())['DV01-09'])
BASE='30e10aa2dbf0f81ebfd20164b4c46a63f186bcd5'
SOURCE='9dd725963253c933cc2d43fd2d54cf442447a53980b85fe21cdbf2285de9bdae'
OBJECTS=('Body','Briefs')
GROUPS={'H02.canthus':'hingeA','H02.arch':'archC','H05.chin':'mouthC','C01.leg':'fitC'}
KEYS=tuple(f'{part}.{side}' for part in GROUPS
           for side in ('RLM' if part=='H05.chin' else 'RL'))


def validate(coefficients):
    if coefficients is None:
        return
    for key,v in coefficients.items():
        if key not in KEYS or isinstance(v,bool) or not 0.<=float(v)<=1.:
            raise ValueError(f'Unsupported control {key}={v}')


def check_all(data,anchors):
    if set(data)!=set(anchors):
        raise ValueError('Unexpected generated arrays')
    for tag,value in data.items():
        check(tag,value,anchors)


def fields(data):
    # Every control reads the same CP8 support. The two sides are distinct.
    # The resulting head displacements and the lateral brief edge are static
    # in both poses. Retain the original floating-point values per pose.
    check_all(data,BEFORE)
    p,t=data['Body'],data['Body_T']
    spec={'H02.canthus':('Body',*local_shape(p,t)),
          'H02.arch':('Body',*arch(p)),
          'H05.chin':('Body',*chin(p)),
          'C01.leg':('Briefs',*turning_edge(data['Briefs'],data['Briefs_T']))}
    for name in OBJECTS:
        active=np.concatenate([i for obj,i,d in spec.values() if obj==name])
        if len(active)!=len(np.unique(active)):
            raise ValueError('Separate support windows unexpectedly overlap')
        if not np.allclose(data[name][active],data[name+'_A'][active],atol=1.e-10,rtol=0.):
            raise ValueError('The selected support is not stationary across poses')
    return spec


def weight(key,x,coefficients):
    if coefficients is None:
        return np.ones(len(x))
    left,right=(float(coefficients.get(key+'.'+side,0.)) for side in ('L','R'))
    k=np.where(x>0.,right,left)
    if key=='H05.chin':
        middle=float(coefficients.get(key+'.M',0.))
        k=middle+gate(np.abs(x),0.,7.)*(k-middle)
    return k


def combine(data,spec,coefficients=None):
    validate(coefficients)
    result=dict(data)
    for name in OBJECTS:
        for suffix in ('','_A'):
            result[name+suffix]=data[name+suffix].copy()
    for key,(name,i,d) in spec.items():
        h=weight(key,data[name][i,0],coefficients)
        active=h>0.
        j=i[active]
        add=d[active]*h[active,None]
        result[name][j]+=add
        result[name+'_A'][j]+=add
    return result


def restore(final,records):
    check_all(final,FINAL)
    base=dict(final)
    for name in OBJECTS:
        ids=records[name+'_ids']
        for suffix in ('','_A'):
            tag=name+suffix
            p=final[tag].copy()
            p[ids]-=records[tag+'_delta']
            p[records[tag+'_round_ids']]=records[tag+'_round_values']
            check(tag,p,BEFORE)
            base[tag]=p
    check_all(base,BEFORE)
    return base


def record(data,final,spec):
    records={}
    stats={}
    for name in OBJECTS:
        p,t=data[name],data[name+'_T']
        marked=np.any(p!=final[name],axis=1)
        if not np.array_equal(marked,np.any(data[name+'_A']!=final[name+'_A'],axis=1)):
            raise ValueError('Pose selection mismatch')
        ids=np.flatnonzero(marked)
        fi=np.flatnonzero(marked[t].any(1))
        ring=np.unique(t[fi])
        ring=ring[~marked[ring]]
        records[name+'_ids']=ids.astype('i4')
        records[name+'_faces']=fi.astype('i4')
        records[name+'_ring']=ring.astype('i4')
        entries={}
        for key,(obj,sel,raw) in spec.items():
            if obj!=name:continue
            pos=np.searchsorted(ids,sel)
            if not np.array_equal(ids[pos],sel):
                raise ValueError('Support index mismatch')
            records[key+'_rows']=pos.astype('i4')
            entries[key]=dict(n=len(sel),id_sha256=digest(sel.astype('i4')),
                              native_delta_sha256=digest(raw),
                              range_mm=[p[sel].min(0).tolist(),p[sel].max(0).tolist()])
        info={'vertices':len(p),'changed':len(ids),'fixed':len(p)-len(ids),
              'fixed_ring':len(ring),'touching_triangles':len(fi),'supports':entries}
        for suffix in ('','_A'):
            tag=name+suffix
            before,after=data[tag],final[tag]
            d=after[ids]-before[ids]
            extra=ids[np.any((after[ids]-d)!=before[ids],axis=1)]
            records[tag+'_delta']=d
            records[tag+'_round_ids']=extra.astype('i4')
            records[tag+'_round_values']=before[extra]
            if not (np.array_equal(before[ids]+d,after[ids]) and
                    np.array_equal(before[~marked],after[~marked])):
                raise ValueError('Difference file failed exact replay')
            report=boundary(before,after,t,fi,ring)
            report.update(round_rows=len(extra),fixed_ring_matches=True,
                          shift_mm_max=float(np.linalg.norm(d,axis=1).max()),
                          delta_sha256=digest(d))
            info['standing' if not suffix else 'A']=report
        stats[name]=info
    restore(final,records)
    return records,stats


def build(out,data):
    spec=fields(data)
    final=combine(data,spec)
    check_all(final,FINAL)
    records,stats=record(data,final,spec)
    layer=out/'connection-layer.npz'
    np.savez_compressed(layer,**records)
    code={key:sha(ROOT/key) for key in ('canthus9.py','brow9.py','labial9.py','leg9.py',
                                         'connection9.py','anchors9.json','anchors8.json')}
    report=dict(person='F01',version='DV01-09',reference_version='DV01-08',
                reference_commit=BASE,reference_blend_sha256=SOURCE,
                trials=GROUPS,coefficients=dict.fromkeys(KEYS,1.),
                vertices_and_order_preserved=True,index_origin=0,unit='mm',
                objects=stats,code_sha256=code,layer_sha256=sha(layer))
    (out/'connection-layer.json').write_text(json.dumps(report,indent=2)+'\n')
    np.savez_compressed(out/'surface.npz',**final)
    with np.load(out/'surface.npz',allow_pickle=False) as f:
        check_all(f,FINAL)
    return final
