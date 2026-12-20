"""BF8. Offline checks of the supplementary paired-head evidence."""
import csv,math,json
from pathlib import Path
if not __debug__:raise RuntimeError('assertions required')
ev=Path(__file__).resolve().parents[1]/'evidence/heads55'
def table(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def trace(folder):
    return [r for r in map(json.loads,(folder/'flexor-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']

def validate(rows):
    assert rows
    for r in rows:
        assert float(r['pair'])==0
        for h in ['super_','deep_']:
            assert all(float(r[h+k])==0 for k in ['bone','biceps','ulna_wall','self']),r
            assert 0<=float(r[h+'drift_mm'])<.002 and 0<=float(r[h+'plane_mm'])<.002,r
            assert -1.00001<=float(r[h+'cos'])<-.9999,r
            assert float(r[h+'area_mm2'])>0 and float(r[h+'ml'])>0
    for key in ['drift_mm','plane_mm','cos']:
        print('BF8',len(rows),key,'max',max(float(r[h+key]) for h in ['super_','deep_'] for r in rows))
    print('PASS two heads, free wall, adjacent muscles and bone, oriented contact')
if __name__=='__main__':
    rows=table(ev/'grid.csv')
    assert [(r['rig'],int(r['profile']),int(r['frame'])) for r in rows]==[(s,k,i) for s in 'MF' for k in range(11) for i in range(134)]
    validate(rows)
    for s in 'MF':
        a=[r for r in rows if r['rig']==s]
        for h in ['super_','deep_']:
            volume=[float(r[h+'ml'])/float(a[int(r['profile'])*134][h+'ml']) for r in a]
            area=[float(r[h+'area_mm2']) for r in a]
            print(s,h,'area mm2',min(area),max(area),'volume ratios',min(volume),max(volume))
    before=trace(ev.parent/'load54')
    after=trace(ev)
    assert len(before)==len(after)==2740
    for r,b in zip(after,before):
        for k in ('n','stage','keys','grip','piece','contact','config','layer','pose','span'):
            assert b[k]==r[k],(r['n'],k)
        for k in ('axis','factor','angle','weights','rendered','enabled','held','rest','peer','peer_drive'):
            assert b['flexor'].get(k)==r['flexor'].get(k),(r['n'],k)
        q=r['flexor']
        assert len(q['rest_mm'])==len(q['posed_mm'])==14 and min(q['posed_mm'])>0
        assert len(q['areas'])==2 and min(q['areas'])>0
    print('PASS 2740 paired poses, contacts, controls and peer')
    print('Inset px/mm',min(r['flexor']['inset_scale'] for r in after),max(r['flexor']['inset_scale'] for r in after))
    geo=table(ev/'geometry.csv')
    samples=table(ev/'patch.csv')
    validate(samples)
    assert len(geo)==736 and len(samples)==1472
    errors=[]
    for i,g in enumerate(geo):
        n=int(g['n'])
        r=after[n]
        for j,mode in enumerate(['run','off']):
            p=samples[2*i+j]
            assert (p['stage'],p['n'],p['hash'],p['mode'])==(r['stage'],str(n),r['flexor']['hash'],mode)
            for k,h in enumerate(['deep','super']):
                errors.append(abs(float(p[h+'_area_mm2'])-r['flexor']['areas'][k]))
                assert abs(float(p[h+'_ml'])-float(g[('run' if j==0 else 'ref')+'_'+h+'_ml']))<.0001
    print('Panel vs surface mm2, peak absolute error',max(errors))
    assert max(errors)<.01
    print('PASS 736 Win64 poses and 736 matched counterfactual surfaces')
