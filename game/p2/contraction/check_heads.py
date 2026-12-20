"""BF8. Offline checks of the supplementary paired-head evidence."""
import csv,math,json
from pathlib import Path
if not __debug__:raise RuntimeError('assertions required')
import sys
allocation='--allocation' in sys.argv
if allocation:sys.argv.remove('--allocation')
dual='--origins' in sys.argv
ev=Path(__file__).resolve().parents[1]/('evidence/allocation57' if allocation else 'evidence/humerus56' if dual else 'evidence/heads55')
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
            if dual:
                assert max(abs(float(r[h+k])) for k in ['origin_mm','origin_plane'])<.002
                assert -1.00001<=float(r[h+'origin_cos'])<-.9999
                assert float(r[h+'origin_area'])>0
            assert float(r[h+'area_mm2'])>0 and float(r[h+'ml'])>0
    for key in ['drift_mm','plane_mm','cos']:
        print('BF8',len(rows),key,'max',max(float(r[h+key]) for h in ['super_','deep_'] for r in rows))
    if dual:
        for key in ['origin_mm','origin_plane','origin_cos']:
            print('BF10',len(rows),key,'max',max(float(r[h+key]) for h in ['super_','deep_'] for r in rows))
    print('PASS two heads, free wall, adjacent muscles and bone, oriented contact')
def check_layers(tab,patch):
    assert len(tab)==len(patch)
    for a,p in zip(tab,patch):
        assert all(a[k]==p[k] for k in ('stage','n','hash','mode'))
        assert int(a['support_self'])==int(a['skin_local_self'])==0
        assert all(float(a[k])>0 for k in list(a)[6:])
    for s in 'MF':
        print('BF12',s,sum(a['stage'][0]==s for a in tab),'sampled minima mm', {k:min(float(a[k]) for a in tab if a['stage'][0]==s) for k in list(tab[0])[6:]})

def inspect_allocation(grid):
    bc=table(ev/'biceps.csv')
    assert len(bc)==len(grid)
    for a,b in zip(grid,bc):
        assert all(a[k]==b[k] for k in ('rig','profile','frame'))
        assert all(int(b[k])==0 for k in list(b)[3:])
    for r in table(ev/'balance.csv'):
        assert float(r['new_bra_to_bic'])>float(r['old_bra_to_bic'])
        old,new=[sum(float(r[tag+'_'+k+'_ml']) for k in ('long','short','super','deep')) for tag in ('old','new')]
        assert abs(new/old-1)<.03
    a=table(ev.parents[1]/'contraction/trials/allocation-a.csv')
    b=table(ev/'probe.csv')
    assert len(a)==len(b)==200
    assert [(r['stage'],r['mode']) for r in a]==[(r['stage'],r['mode']) for r in b]
    bad=[(r['stage'],r['mode']) for r in a if float(r['super_biceps'])]
    assert bad==[('F%d-%d-2.0'%(i,j),'off') for i in range(2) for j in (1,6)]
    validate(b)
    check_layers(table(ev/'clearance.csv'),b)
    check_layers(table(ev/'envelope.csv'),table(ev/'patch.csv'))
    index=table(ev/'isolate.csv')
    assert [(r['rig'],int(r['profile']),int(r['lod'])) for r in index]==[(s,k,i) for s in 'MF' for k in (0,1,3,4,5,6) for i in range(2)]
    for r in index:
        assert all(float(r[k])==0 for k in ('old_table_mm','restored_mm','unrelated_mm'))
        if int(r['profile']) in (1,3):assert float(r['local_mm'])>0
        if not float(r['arm_target_ml']):assert float(r['right_mm'])==0
        else:assert float(r['right_mm'])>0 and r['old_factor']!=r['new_factor']
    print('BF13 right peak mm with arm depot target',max(float(r['right_mm']) for r in index),'old-table residual 0')
    surface=table(ev/'surface.csv')
    assert len(surface)==100
    for r,p in zip(surface,b[::2]):
        assert (r['stage'],r['n'],r['new_hash'])==(p['stage'],p['n'],p['hash'])
        for tag in ['skin_','support_']:
            assert float(r[tag+'cos'])>0 and float(r[tag+'area_min'])>0
    for s in 'MF':
        group=[r for r in surface if r['stage'].startswith(s)]
        for k in ['skin_before_mm','skin_after_mm']:
            delta=max(abs(float(x[k])-float(y[k])) for x,y in zip(group[:25],group[25:],strict=True))
            print('BF13',s,k,'max LOD difference mm',delta)
    for r in table(ev/'surface_win.csv'):
        for key,folder in [('old_hash','humerus56'),('new_hash','allocation57')]:
            frame=trace(ev.parent/folder)[int(r['n'])]
            assert r['stage']==frame['stage'] and r[key]==frame['flexor']['hash']
    print('PASS BF13 paired controls and sampled surfaces')
    print('PASS BF12 failure control, volume redistribution, sampled gaps, biceps and support')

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
    gaps=table(ev/'origins.csv')
    assert len(gaps)==len(rows)
    for r,g in zip(rows,gaps):
        assert [g[k] for k in ['rig','profile','frame']]==[r[k] for k in ['rig','profile','frame']]
        for h in ('deep_','super_'):
            assert 0<=float(g[h+'near_mm'])<=float(g[h+'far_mm'])
            assert all(math.isfinite(float(g[h+k])) for k in ['min','max','edge_min','edge_max','last_pair'])
    if dual:
        far=max(float(r[h+'far_mm']) for r in gaps for h in ['deep_','super_'])
        old=table(ev.parent/'heads55/origins.csv')
        assert len(old)==len(gaps) and far<.002
        print('BF10 farthest sample before/after mm', max(float(r[h+'far_mm']) for r in old for h in ['deep_','super_']),far)
        places=table((ev.parent/'humerus56' if allocation else ev)/'region.csv')
        for s in 'MF':
            p=[float(r['arm_fraction']) for r in places if r['rig']==s and r['ring']=='0']
            assert len(p)==2 and .5<p[0]<p[1]<1
            print('BF10 origin positions',s,p)
        trial=table(ev.parents[1]/'contraction/trials/humerus-a.csv')
        assert len(trial)==len(rows)
        assert sum(float(r['pair'])>0 for r in trial)==1817
        balance=table(ev/'balance.csv')
        assert [(q['rig'],int(q['profile'])) for q in balance]==[(s,i) for s in 'MF' for i in range(11)]
        for q in balance:
            for version in ['old_','new_']:
                ratio=(float(q[version+'super_ml'])+float(q[version+'deep_ml']))/(float(q[version+'short_ml'])+float(q[version+'long_ml']))
                assert abs(ratio-float(q[version+'bra_to_bic']))<1e-6
            if q['profile']=='0':print('BF11 OPEN',q['rig'],'brachialis/biceps',q['old_bra_to_bic'],q['new_bra_to_bic'])
        areas=table(ev/'section.csv')
        assert len(areas)==124
        for q in areas:
            if q['build'] in ('56c','57b') and int(q['percent'])==50:assert float(q['brachialis_mm2'])==0
        if allocation:inspect_allocation(rows)
        else:
            widening=table(ev/'widen.csv')
            shift=table(ev/'share.csv')
            assert len(widening)==len(shift)==924
            assert sum(r['rig']=='F' and float(r['gain'])==.05 and int(r['super_bic'])>0 for r in widening)==29
            assert sum(r['rig']=='M' and float(r['mm'])==6 and int(r['between'])>0 for r in shift)==9
            selected=[r for r in shift if float(r['mm'])==4]
            assert len(selected)==154 and all(not int(r[k]) for r in selected for k in ['bone','self','bic_pair','bra_pair','between'])
            print('BF11 comparison only, four-mm boundary shift not in game')
    else:print('BF9 OPEN humeral origin near and far samples mm',min(float(r[h+'near_mm']) for r in gaps for h in ['deep_','super_']),max(float(r[h+'far_mm']) for r in gaps for h in ['deep_','super_']))
    for tag in 'abc':
        trials=table(ev.parents[1]/'contraction/trials'/('heads-'+tag+'.csv'))
        assert len(trials)==len(rows)
        assert sum(int(float(r['pair'])>0) for r in trials)==(272 if tag=='c' else 0)
    print('PASS failure control, 272 overlaps in c')
    before=trace(ev.parent/('humerus56' if allocation else 'heads55' if dual else 'load54'))
    after=trace(ev)
    assert len(before)==len(after)==2740
    if allocation:
        factors={(r['rig'],r['profile']):r for r in table(ev/'isolate.csv') if r['lod']=='0'}
        changed=[]
    for r,b in zip(after,before):
        if dual:
            assert r['flexor']['proximal']==(r['stage'].split('-')[-1] not in ['move','carry','carrybase','release'])
            if allocation:assert r['keys']==b['keys']
            elif r['keys']!=b['keys']:assert r['stage'].endswith('-move') and r['keys'][-2:]==['3','K']
        else:assert r['keys']==b['keys']
        for k in ('n','stage','grip','piece','contact','config','layer','pose','span'):
            assert b[k]==r[k],(r['n'],k)
        for k in ('axis','factor','angle','weights','rendered','enabled','held','rest','peer','peer_drive'):
            if allocation and k in ('weights','rendered'):
                rig,profile,_=r['stage'].split('-')
                if k=='weights':
                    for record,tag in [(b,'old_factor'),(r,'new_factor')]:
                        a=record['flexor']
                        fat=max(0.,min(1.,float(factors.get((rig[0],profile),{}).get(tag,0.))))
                        strength=record['config']['models']['MF'.index(rig[0])].get('Biceps',0.)
                        gain=a['factor']*(1+.19*(.45 if strength<0 else 1)*strength)
                        skin=gain*(1-.14*fat)
                        desired=[skin,skin,0.,a['factor']*(1+.13*min(0.,strength)),gain*(1-.04*fat)]
                        assert max(abs(x-y) for x,y in zip(a['weights'],desired,strict=True))<1e-6,(record['stage'],tag,desired,a['weights'])
                    if b['flexor'][k]!=r['flexor'][k]:
                        assert profile in ('4','5')
                        changed.append(abs(b['flexor'][k][0]-r['flexor'][k][0]))
                else:
                    assert [j for j,x in b['flexor'][k]]==[j for j,x in r['flexor'][k]]
                    for record in [b,r]:
                        assert all(abs(x-record['flexor']['weights'][j])<1e-6 for j,x in record['flexor'][k])
                continue
            if allocation and k=='peer':continue # Stability within each new LOD is verified in audit.py.
            if allocation and k=='axis':
                old_axis,new_axis=b['flexor'][k],r['flexor'][k]
                assert old_axis[1:]==new_axis[1:]
                advance=[y-x for x,y in zip(old_axis[0],new_axis[0])]
                distance=math.dist(old_axis[0],new_axis[0])
                assert math.dist(advance,[t*distance for t in old_axis[3]])<.000001
                if 'rest' in r['flexor']:
                    assert abs(distance-.15*math.dist(*r['flexor']['rest'][:2]))<.000001
                continue
            assert b['flexor'].get(k)==r['flexor'].get(k),(r['n'],k)
        q=r['flexor']
        assert len(q['rest_mm'])==len(q['posed_mm'])==14 and min(q['posed_mm'])>0
        assert len(q['areas'])==2 and min(q['areas'])>0
    if allocation:print('BF13 recomputed change in skin weights',len(changed),max(changed))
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
                errors.append(abs(float(p[h+('_origin_area' if dual and r['flexor']['proximal'] else '_area_mm2')])-r['flexor']['areas'][k]))
                assert abs(float(p[h+'_ml'])-float(g[('run' if j==0 else 'ref')+'_'+h+'_ml']))<.0001
    print('Panel vs surface mm2, peak absolute error',max(errors))
    assert max(errors)<.01
    print('PASS 736 Win64 poses and 736 matched counterfactual surfaces')
