"""Compare native policies with same input/geometry through closing; display-only cross-check."""
import pathlib,json
from verify_frontier_r17 import sha,jwrite
from audit_native import independent_civil
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence'
def read(n):return [json.loads(x) for x in (D/n/'trace.jsonl').read_text().splitlines()]
fin=read('A-finish');strict=read('A-strict');rev=read('A-revoke');late=read('A-late-start');future=read('A-future');viewer=read('validate-viewer-venue')
tests=[]
def ck(n,x):tests.append({'test':n,'pass':bool(x)})
fields=['tick','clock','player','bodies','cmd_vx','cmd_vz','effect_credit','force_steps','contact_steps','route','venue_civil','viewer_civil']
pre=lambda rows:[tuple(r[k] for k in fields) for r in rows if r['tick']<=350 and r['result']!='late_begin_denied_existing_only']
# after close a late begin may be denied without advancing time; filter nonphysical duplicates to compare one record per authoritative tick.
def ticks(rows):
 return {r['tick']:r for r in rows if r['scheduler_before']}
def matched(a,b,limit):
 aa,bb=ticks(a),ticks(b)
 return all(t in bb and all(aa[t][k]==bb[t][k] for k in fields) for t in aa if t<=limit)
ck('strict vs finish exact physical/route/time through tick350',matched(fin,strict,350))
ck('revoke vs finish exact physical/route/time through tick350',matched(fin,rev,350))
f=ticks(fin);s=ticks(strict);v=ticks(rev)
ck('at tick350 same execution amount but strict releases and finish holds',f[350]['window'][6]==s[350]['window'][6]==1488 and f[350]['window'][4]==1 and s[350]['window'][4]==0)
ck('postclose only finish policy continues authorized physical effect',f[351]['cmd_vz']==1000 and s[351]['cmd_vz']==0)
ck('revoke in grace releases reservation and new revision not admitted',v[351]['window'][4]==0 and v[351]['effect'][1]==0 and v[352]['effect'][1]==0 and v[352]['effect'][2]==4)
ck('late-start has no physical admission or receipt',late[-1]['occurrence'][7]==0 and late[-1]['effect'][3]==0 and late[-1]['window'][6]==0)
first_dec=min(r['route']['decision_tick'] for r in future if r.get('route') and r['route']['decision'])
ck('future first route exactly tick39',first_dec==39)
ck('viewer only changes display fields',len(fin)==len(viewer) and all({k:v for k,v in a.items() if k not in ('viewer_civil','viewer_offset_minutes')}=={k:v for k,v in b.items() if k not in ('viewer_civil','viewer_offset_minutes')} for a,b in zip(fin,viewer)))
ck('viewer display independent at every row',all(r['viewer_civil']==independent_civil(r['clock'][2],120) and r['viewer_offset_minutes']==120 for r in viewer))
for file in ['route.bin','physics10.bin','physics12.bin']:
 ck('viewer offset leaves '+file+' exact',(D/'A-finish'/file).read_bytes()==(D/'validate-viewer-venue'/file).read_bytes())
r={'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'matched_physical_prefix_ticks':350,'first_future_decision_tick':first_dec,'viewer_trace_sha256':sha((D/'validate-viewer-venue/trace.jsonl').read_bytes()),'viewer_route_sha256':sha((D/'validate-viewer-venue/route.bin').read_bytes())}
jwrite(H/'MATCHED-POLICY-DISPLAY.json',r);print(r);assert not r['failures']
