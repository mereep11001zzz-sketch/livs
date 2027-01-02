import pathlib,json,math
from audit_native import audit
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'contract/evidence'
def rows(d):return [json.loads(x) for x in (E/d/'trace.jsonl').read_text().splitlines()]
def main():
 tests=[];splits={}
 def ck(n,v):tests.append({'test':n,'pass':bool(v)})
 r={k:rows(k+'25') for k in ['main','diagonal','protect','withdraw','no-consent','hold-only','protect-no-command','blocked','weak']}
 for c,target in [('main',[.4,0]),('diagonal',[.3,.15]),('protect',[.4,0])]:
  a=r[c][-1];ck(c+' actual destination and unique outcome',math.dist(a['actual_state'][64:66],target)<=.02 and a['sessions'][-1]['group'][6]==250050 and a['sessions'][-1]['group'][11]>0 and a['sessions'][-1]['group'][12]>=30)
 for c in ['blocked','weak','no-consent']:
  ck(c+' no lift/move/receipt',all(x['cmd'][5]==x['cmd'][11]==0 and x['mode']==0 for x in r[c]) and abs(r[c][-1]['actual_state'][64])<1e-9 and r[c][-1]['sessions'][0]['group'][6]==0)
 ck('hold-only actual suspended but no carry credit',r['hold-only'][-1]['actual_state'][1]>.9 and r['hold-only'][-1]['sessions'][0]['group'][10:14]==[0,0,0,0])
 a=r['protect'];post=[x for x in a if x['advanced'] and x['action']=='H'];initial=next(x for x in a if x['advanced'] and x['tick']==1120);final=next(x for x in a if x['advanced'] and x['tick']==1600);stop=next(x for x in post if x['mode']==3)
 ck('bounded actual stopped drift',0<=stop['actual_state'][64]-initial['actual_state'][64]<.012)
 ck('all actual protective interval speeds safe',max(x['actual_state'][102] for x in post)<=.12 and max(x['impact_proxy_uJ'] for x in post)<=150000)
 ck('independent actual protective actor work nonpositive',all(x['actual_state'][96]<=1e-8 and x['actual_state'][97]<=1e-8 and x['actual_state'][93]==0 for x in post))
 ck('actual lower and settled and single resume',sum(x['mode']==2 for x in post)==8 and sum(x['mode']==3 for x in post)==143 and final['actual_state'][101]==1 and final['sessions'][0]['safety'][5]==4 and a[-1]['sessions'][0]['safety'][13]==1)
 ck('no qualifying progress from invalidation to lowered',initial['sessions'][0]['group'][10:14]==final['sessions'][0]['group'][10:14] or initial['sessions'][0]['group'][10:12]==final['sessions'][0]['group'][10:12])
 old=rows('second-protect25');oldH=[x for x in old if x['advanced'] and x['action']=='H']
 ck('old physical unsafe fall explicitly retained despite outcome',max(x['actual_state'][102] for x in oldH)>2 and old[-1]['sessions'][0]['group'][6]==250050 and max(x['actual_state'][102] for x in oldH if x['mode']==0)>2)
 for c in ['withdraw','protect-no-command']:
  end=r[c][-1]['sessions'][0];ck(c+' unsafe failure latched and no outcome',end['safety'][5]==5 and end['safety'][11]>0 and end['group'][6]==0)
 for n in ['moving-before-invalidation','route-invalidated','lowered','relifted']:
  q=E/'r25-checks';p=q/(n+'-prefix');s=q/(n+'-suffix');base=E/'protect25'
  ck(n+' exact joined trace',(p/'trace.jsonl').read_bytes()+(s/'trace.jsonl').read_bytes()==(base/'trace.jsonl').read_bytes())
  for f in ['safety.bin','sync.bin','grasp.bin','physical.bin','state.txt','state.txt.sha256']:ck(n+' exact final '+f,(s/f).read_bytes()==(base/f).read_bytes())
  x=audit(p,q/(n+'-pre.txt'));ck(n+' independent safety/physical prefix audit',not x['failures']);splits[n]={'checks':x['checks'],'safety_sha256':x['safety_sha256'],'failures':x['failures']}
 z={'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'prefix_independent_checks':sum(x['checks'] for x in splits.values()),'split_prefixes':splits};(H/'NATIVE-MATCHED.json').write_text(json.dumps(z,indent=2)+'\n');print(z['checks'],z['prefix_independent_checks'],z['failures']);return bool(z['failures'])
if __name__=='__main__':raise SystemExit(main())
