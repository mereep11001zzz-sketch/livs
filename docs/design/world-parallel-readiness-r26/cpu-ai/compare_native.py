import pathlib,json,math
from audit_native import audit
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'engine/evidence'
def rows(d):return [json.loads(x) for x in (E/d/'trace.jsonl').read_text().splitlines()]
def main():
 tests=[];splits={}
 def ck(n,v):tests.append({'test':n,'pass':bool(v)})
 cases=['main','diagonal','protect','early-recontact','withdraw','no-consent','hold-only','protect-no-command','blocked','weak','strict-onset'];r={k:rows(k+'26') for k in cases}
 for c,target in [('main',[.4,0]),('diagonal',[.3,.15]),('protect',[.4,0]),('early-recontact',[.4,0])]:
  q=r[c][-1];s=q['sessions'][-1]
  ck(c+' actual destination and distinct current credit',math.dist(q['actual_state'][64:66],target)<=.02 and s['group'][6]==260050 and s['contact_gate'][5]==4 and s['contact_gate'][16]==0 and s['group'][11]>0)
 for c in ['blocked','weak','no-consent']:
  ck(c+' no actual lift/move/result',all(x['cmd'][5]==x['cmd'][11]==0 and x['mode']==0 for x in r[c]) and abs(r[c][-1]['actual_state'][64])<1e-9 and r[c][-1]['sessions'][0]['group'][6]==0)
 ck('hold-only actual lift no carry credit',r['hold-only'][-1]['actual_state'][1]>.9 and r['hold-only'][-1]['sessions'][0]['group'][10:14]==[0,0,0,0])
 ck('strict onset measured exceeds configured .005m/s and latches before transport',any(max(x['actual_state'][108:110])>.005 and x['contact_sample']==-5 for x in r['strict-onset']) and r['strict-onset'][-1]['sessions'][0]['contact_gate'][5]==7 and r['strict-onset'][-1]['sessions'][0]['group'][6]==0)
 for c in ('protect','early-recontact'):
  a=r[c];p0=next(x for x in a if x['advanced'] and x['tick']==1120);p1=next(x for x in a if x['advanced'] and x['tick']==1600);h=[x for x in a if x['advanced'] and x['action']=='H'];res=[x for x in a if x['advanced'] and x['tick']>1600 and x['mode']==1]
  ck(c+' complete protective interval measured speed and energy',max(x['actual_state'][102] for x in h)<=.12 and max(x['actual_state'][128] for x in h)<=175 and max(x['impact_proxy_uJ'] for x in h)<=150000 and all(x['actual_state'][93]==0 and x['actual_state'][96]<=1e-8 and x['actual_state'][97]<=1e-8 for x in h))
  ck(c+' actual bench handover with no carry credit',p1['sessions'][0]['contact_gate'][5]==6 and p1['actual_state'][101]==1 and p0['sessions'][0]['group'][10:12]==p1['sessions'][0]['group'][10:12])
  new=[x for x in a if x['advanced'] and x['tick']>1600 and any(x['actual_state'][110:112])]
  ck(c+' new genuine hand onset while prior lower support flag persists',bool(new) and new[0]['actual_state'][101]==1 and all(x>y for x,y in zip(a[-1]['sessions'][0]['contact_gate'][10:12],p1['sessions'][0]['contact_gate'][10:12])))
  first=res[0];prev=next(x for x in a if x['advanced'] and x['tick']==first['tick']-1)
  ck(c+' current full load and actual vertical settle before restart',prev['sessions'][0]['contact_gate'][7]>=30 and prev['support_ready'] and prev['actual_state'][1]>.90 and abs(prev['actual_state'][3])<.001 and abs(prev['actual_state'][4])<.005 and a[-1]['sessions'][0]['contact_gate'][18]==1)
  ck(c+' fresh 30-tick transfer uninterrupted',all(x['support_ready'] and x['sessions'][0]['contact_gate'][7]>0 for x in a if x['advanced'] and first['tick']-30<=x['tick']<first['tick']))
 for c in ('main','diagonal','protect','early-recontact','hold-only'):
  a=r[c];last=[0.,0.];ok=True
  for x in a:
   if not x['advanced']:continue
   caps=[x['cmd'][5],x['cmd'][11]]
   if x['mode'] in (0,1) and x['action']!='H':
    ok &= all(caps[i]<=last[i]+1.0000001 for i in (0,1));last=caps
   elif x['action']=='H':last=[0.,0.]
  ck(c+' observed ordinary load ramp at most 1N/tick',ok)
 for c in ['withdraw','protect-no-command']:
  q=r[c][-1]['sessions'][0];ck(c+' physical unsafe latch no result',q['safety'][5]==5 and q['contact_gate'][5]==7 and q['group'][6]==0)
 old=rows('initial-protect26');ck('initial real release/drop failure preserved',max(x['actual_state'][102] for x in old if x['advanced'] and x['action']=='H')>.12 and old[-1]['sessions'][0]['contact_gate'][5]==7)
 old=rows('second-protect26');ck('intermediate safe lower but erased onset cannot carry',max(x['actual_state'][102] for x in old if x['advanced'] and x['action']=='H')<=.12 and old[-1]['sessions'][0]['group'][6]==0 and old[-1]['sessions'][0]['contact_gate'][5]!=4)
 old=rows('third-early-recontact26');ck('third premature vertical relift drive failure preserved',old[-1]['sessions'][0]['safety'][5]==5 and old[-1]['sessions'][0]['group'][6]==0)
 q=E/'r26-checks'
 for p in sorted(q.glob('*-prefix')):
  name=p.name[:-7];suffix=q/(name+'-suffix');cmd=q/(name+'-pre.txt');base=E/('early-recontact26' if name.startswith('early') else 'protect26')
  ck(name+' exact joined trace',(p/'trace.jsonl').read_bytes()+(suffix/'trace.jsonl').read_bytes()==(base/'trace.jsonl').read_bytes())
  for f in ['contact.bin','safety.bin','sync.bin','grasp.bin','physical.bin','state.txt','state.txt.sha256']:ck(name+' exact final '+f,(suffix/f).read_bytes()==(base/f).read_bytes())
  x=audit(p,cmd);ck(name+' independent actual stage/physical prefix audit',not x['failures']);splits[name]={'checks':x['checks'],'contact_sha256':x['contact_sha256'],'safety_sha256':x['safety_sha256'],'failures':x['failures']}
 z={'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'prefix_independent_checks':sum(x['checks'] for x in splits.values()),'split_prefixes':splits};(H/'NATIVE-MATCHED.json').write_text(json.dumps(z,indent=2)+'\n');print(z['checks'],z['prefix_independent_checks'],z['failures']);return bool(z['failures'])
if __name__=='__main__':raise SystemExit(main())
