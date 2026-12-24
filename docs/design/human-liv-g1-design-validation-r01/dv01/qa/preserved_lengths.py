"""Link measured guide deltas to the evaluated R07/R08 regression."""
import csv
from layer_replay import DV,readj,digest
from cut import table,json_save


def run(pid):
    out=DV/'qa/surface/track'/pid
    d=readj(out/'verification.json')
    roots=[DV/pid/x for x in d['revisions']]
    files=[root/'measure/lengths.csv' for root in roots]
    old,new=[list(csv.DictReader(file.open())) for file in files]
    assert len(old)==len(new)
    rows=[]
    for r,s in zip(old,new):
        key={k:r[k] for k in ('person','frame','a','b','group')}
        assert all(s[k]==key[k] for k in key)
        if r!=s:
            assert r['group']=='face landmark proposal'
        rows.append({**key,'old_mm':r['euclidean_mm'],'new_mm':s['euclidean_mm'],
                     'change_mm':round(float(s['euclidean_mm'])-float(r['euclidean_mm']),5),
                     'identical_record':r==s})
    assert d['lengths_equal']==(old==new)
    table(out/'lengths.csv',rows)
    groups={}
    for group in sorted(set(r['group'] for r in rows)):
        vs=[r for r in rows if r['group']==group]
        groups[group]=dict(rows=len(vs),same_records=sum(r['identical_record'] for r in vs),
                           max_abs_distance_change_mm=max(abs(r['change_mm']) for r in vs))
    json_save(out/'lengths.json',dict(person=pid,checksums=[digest(f) for f in files],groups=groups))
    print(pid,len(rows),sum(r['identical_record'] for r in rows),groups['face landmark proposal'])


if __name__=='__main__':
    for name in ('M01','F01'):
        run(name)
