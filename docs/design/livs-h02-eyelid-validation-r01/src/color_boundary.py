"""Distinguish geometry identity from point pigment identity on the registered border."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from eye import *
from finish import attr_skin
import csv

def scan(out):
    rows=[]
    for p in SUBJECTS:
        v,ids,eyes=pair(p)
        border=ids[:,-9:]
        ref=attr_skin(v,ids,eyes)
        for a in ('E02','E32','E02+E32'):
            for choice,i in [('lo',1),('hi',2)]:
                cfg={axis:STUDY['controls'][axis][i] for axis in a.split('+')}
                for target in ('both','R','L'):
                    q,ix,ee=pair(p,cfg if target=='both' else {target:cfg})
                    assert np.array_equal(ix,ids)
                    before=attr_skin(q,ix,ee,guard=False)
                    after=attr_skin(q,ix,ee)
                    for side,ring in zip(SIDES,ix):
                        def delta(rgb,ref,scope):
                            return np.max(np.abs(rgb[scope]-ref[scope]),axis=-1)
                        old=delta(before,ref,ring[-9:])
                        new=delta(after,ref,ring[-9:])
                        core=delta(after,before,ring[:band(56)])
                        diff=delta(after,ref,ring)
                        assert not np.any(new) and not np.any(core),(p,a,target,side,new.max(),core.max())
                        assert np.array_equal(q[border],v[border])
                        if target not in ('both',side):
                            assert not np.any(diff) and np.array_equal(v[ring],q[ring])
                        rows.append(dict(subject=p,axis=a,level=choice,scope=target,side=side,vertices=old.size,
                            old_count=int(np.count_nonzero(old)),old_max=float(old.max()),
                            new_count=int(np.count_nonzero(new)),new_max=float(new.max()),
                            changed_by_guard_core=float(core.max()),changed_after_edit=float(diff.max()),
                            old_rgb=digest(before[ring[-9:]]),new_rgb=digest(after[ring[-9:]]),reference=digest(ref[ring[-9:]])))
    with open(out,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('BOUNDARY',len(rows),'side measurements','old max',max(r['old_max'] for r in rows),'new max',max(r['new_max'] for r in rows))

if __name__=='__main__':
    scan(Path(sys.argv[1]))
