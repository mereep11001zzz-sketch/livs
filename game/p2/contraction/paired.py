"""Paired live captures, same grip sequence before and after rerouting the insertion."""
import csv,json
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parents[1]/'evidence'
prior,current=[root/n for n in ['belly53','insertion53']]
def frames(p):
    return [r for r in map(json.loads,(p/'flexor-run.jsonl').read_bytes().splitlines()) if r['event']=='frame']
def measures(p):
    return {int(q['n']):q for q in csv.DictReader((p/'geometry.csv').open())}
before,after=frames(prior),frames(current)
m0,m1=measures(prior),measures(current)
if not __debug__:raise RuntimeError('assertions required')
assert len(before)==len(after)==2740 and m0.keys()==m1.keys() and len(m1)==736
changed=defaultdict(list)
for i,(b,h) in enumerate(zip(before,after)):
    for key in ('n','stage','keys','grip','piece','contact','config','layer','pose','span'):
        assert b[key]==h[key],(i,key)
    for key in ('axis','factor','angle','weights','rendered','enabled','held','rest','peer','peer_drive'):
        assert b['flexor'].get(key)==h['flexor'].get(key),(i,key)
    for key in ('peak','depth'):
        changed[key].append(abs(b['flexor'][key]-h['flexor'][key]))
    if i in m0:
        for key in ('skin','bone','mantle','neighbor','skin_mantle','self','skin_self'):
            assert int(m1[i]['run_'+key])==0
hits=[n for n,r in m0.items() if int(r['run_bone'])]
assert hits==[669,1354]
for n in hits:
    print(n,after[n]['stage'],'bone pairs',m0[n]['run_bone'],'to',m1[n]['run_bone'],'ulna mm',m1[n]['ulna_mm'])
print('Maximum upper arm skin differences in mm',[(k,max(d)) for k,d in changed.items()])
print('PASS same 2740 frames of controls, profiles, bone motion, grip points and release. 736 matched geometry samples.')
