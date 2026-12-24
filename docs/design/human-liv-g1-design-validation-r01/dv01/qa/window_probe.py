"""Explain every unmatched vertical trace in a pair, without altering the fixed plan."""
import argparse,csv
from pathlib import Path
import numpy as np
from span_compare import profile
from span_sections import PLAN,unpack,readj,digest
from cut import table


def examine(base,pid,margin):
    plan=readj(PLAN/(pid+'-plan.json'))
    src=base/pid
    header=readj(src/'trace-index.json')
    assert digest(src/'traces.npz')==header['traces']
    cols=header['trace_columns']
    with np.load(src/'traces.npz',allow_pickle=False) as data:
        for row in csv.DictReader((src/'vertical.csv').open()):
            if int(row['only_one'])==0:
                continue
            frame,layer,name=[row[k] for k in ['frame','layer','section']]
            pl=plan['frames'][frame]['sections'][name]
            points=data[row['trace']]
            cols_u=points[:,[cols.index('U_a_mm'),cols.index('U_b_mm')]]
            mask=np.isfinite(cols_u[:,0])^np.isfinite(cols_u[:,1])
            assert mask.sum()==int(row['only_one'])
            v=points[mask,cols.index('V_mm')]
            first=pl['half_u']
            last=first+margin
            pos=[]
            for i,key in enumerate(('a','b')):
                rev=src/header[key]
                meta=readj(rev/'sections.json')['frames'][frame][layer]['vertical']
                path=rev/meta['file']
                assert digest(path)==meta['sha256']
                with np.load(path,allow_pickle=False) as doc:
                    curves=unpack(doc,name)
                assert np.allclose(profile(curves,v,first)[:,0],cols_u[mask,i],equal_nan=True)
                pos.append(profile(curves,v,last)[:,0])
            for z,old,current in zip(v,*pos):
                ok=np.isfinite(old) and np.isfinite(current)
                yield dict(person=pid,pose=frame,layer=layer,section=name,V_mm=z,
                           half_U_original_mm=first,half_U_extra_mm=last,
                           previous_U_mm=old if np.isfinite(old) else '',current_U_mm=current if np.isfinite(current) else '',
                           difference_mm=current-old if ok else '',both_after_extension=bool(ok))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('--margin',type=float,default=21.)
    args=p.parse_args()
    rows=[r for pid in ['M01','F01'] for r in examine(args.base,pid,args.margin)]
    if rows:
        table(args.base/'window-check.csv',rows)
    print(len(rows),'one-sided rows,',sum(r['both_after_extension'] for r in rows),'covered with wider window')
