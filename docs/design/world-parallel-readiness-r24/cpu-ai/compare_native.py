import pathlib,json,math
from verify_frontier_r24 import jwrite
from audit_native import audit
H=pathlib.Path(__file__).resolve().parent;P=H.parent/'contract';E=P/'evidence'
def rows(c):return [json.loads(x) for x in (E/c/'trace.jsonl').read_text().splitlines()]
def phys(r,upto=None):return [x['actual_state'] for x in r if x['advanced'] and (upto is None or x['tick']<=upto)]
def group(r,i=-1):return r[-1]['sessions'][i]['group']
def main():
 tests=[];splits={};source_delta={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 cases=['main','hold-only','interrupt','withdraw','no-consent','wrong-authority','blocked','weak','new-session','diagonal']
 r={k:rows(k+'24') for k in cases}
 def compare_source(label,a,b,upto=None):
  aa,bb=phys(a,upto),phys(b,upto)
  dif=[i+1 for i,(x,y) in enumerate(zip(aa,bb)) if x!=y]
  source_delta[label]={'source_stream_equal':aa==bb,'different_physical_ticks':len(dif),'first_different_tick':dif[0] if dif else None,'last_different_tick':dif[-1] if dif else None,'lengths':[len(aa),len(bb)],'final_state_equal':aa[-1]==bb[-1]}
  ck(label+' different source approach documented, converged state exact',len(aa)==len(bb) and len(dif)==47 and dif[0]==113 and aa[-1]==bb[-1])
 for c,old in [('main','main'),('blocked','blocked'),('diagonal','diagonal'),('interrupt','interrupt-setdown')]:
  a,b=E/('initial-'+old+'24'),E/(c+'24')
  compare_source(c,rows(a.name),r[c])
  ck(c+' initial final physical snapshot exact',(a/'physical.bin').read_bytes()==(b/'physical.bin').read_bytes())
 for c,target in [('main',(400,0)),('diagonal',(300,150)),('interrupt',(400,0)),('new-session',(800,0))]:
  p=r[c][-1]['actual_state'];g=group(r[c]);ck(c+' actual destination and outcome',math.dist(p[64:66],[v/1000 for v in target])<=.020 and math.hypot(*p[66:68])<.002 and g[6]!=0 and g[11]>0 and g[12]>=30)
 for c in ['hold-only','blocked','no-consent']:
  a=r[c];ck(c+' no horizontal cap and no displacement/outcome',all(x['cmd'][14]==x['cmd'][15]==0 for x in a) and math.hypot(*a[-1]['actual_state'][64:66])<1e-6 and group(a)[6]==0)
  if c=='hold-only':ck('static lifted support cannot credit carry',a[-1]['actual_state'][1]>.9 and a[-1]['actual_state'][5]>0 and group(a)[11]==group(a)[12]==0)
  if c=='blocked':ck('blocked locally observed plan real support not carry',[(x['observed_route'],x['rc']) for x in a if x['action']=='P']==[(1,0)] and a[-1]['actual_state'][5]>0 and group(a)[10]==0)
 a=r['weak'];p=a[-1]['actual_state'];ck('weak physically moves despite body failure, no carry outcome',math.dist(p[64:66],[.4,0])<.02 and p[91]==0 and group(a)[6]==0 and group(a)[11]==0)
 ck('wrong authority negative then authorized same physical trajectory',any(x['result']=='denied_authority' for x in r['wrong-authority']) and phys(r['wrong-authority'])==phys(r['main']) and group(r['wrong-authority'])[6]==240050)
 # Initial interruption coasting, final explicit passive setdown (not controlled lowering), fresh observed route & physical drive.
 fail=rows('initial-interrupt24');good=r['interrupt'];ck('initial interrupted actual overshoot persists no outcome',fail[-1]['actual_state'][64]>.65 and group(fail)[6]==0)
 compare_source('initial/final pre-pause',fail,good,1120)
 ck('final explicit observed clear/unknown/clear revisions',[(x['observed_route'],x['rc']) for x in good if x['action']=='P']==[(0,0),(2,0),(0,0)])
 p0=next(x for x in good if x['advanced'] and x['tick']==1120);p1=next(x for x in good if x['advanced'] and x['tick']==1300)
 ck('unknown pause physically lower-plane support with measured drift, zero horizontal caps',p1['actual_state'][64]>p0['actual_state'][64] and p1['actual_state'][7]+p1['actual_state'][8]>139 and all(not x['cmd'][14] and not x['cmd'][15] for x in good if 1120<x['tick']<=1300 and x['advanced']))
 ck('no old credit during pause and new physical move outcome',p1['sessions'][0]['group'][10:12]==p0['sessions'][0]['group'][10:12] and group(good)[6]==240050)
 # Consent withdrawal stops both new support/carry, actual inertia/bench drift remains.
 a=r['withdraw'];p0=next(x for x in a if x['advanced'] and x['tick']==1120);p1=a[-1]
 ck('withdraw actual coast retained without new authority',all(not x['cmd'][5] and not x['cmd'][11] and not x['cmd'][14] and not x['cmd'][15] for x in a if x['advanced'] and x['tick']>1120) and p1['actual_state'][64]>p0['actual_state'][64] and group(a)[6]==0 and group(a)[10:12]==p0['sessions'][0]['group'][10:12])
 # Initial above-beam regrasp stalls; corrected retreat, release, new session start actual x400.
 old=rows('initial-new-session24');a=r['new-session'];ck('old regrasp failure preserved',group(old)[6]==0 and group(old,0)[6]==240050 and old[-1]['actual_state'][64]<.45)
 compare_source('initial/final first outcome',old,a,1800)
 ss=a[-1]['sessions'];ck('same object new measured physical baseline independent outcome',ss[0]['group'][6]==240050 and ss[1]['group'][6]==240060 and ss[1]['pose'][:2]==[400,0] and ss[1]['pose'][4:]==[800,0] and ss[0]['group'][15]==2)
 ck('old contact and contribution denied',any(x['action']=='X' and x['rc']<0 for x in a) and any(x['action']=='D' and x['receipt']==240041 and x['tick']==3600 and x['rc']<0 for x in a))
 for label,target in [('before-drive','main'),('midcarry','interrupt'),('paused','interrupt'),('same-object-reopen','new-session')]:
  t=E/'r24-checks';d=t/(label+'-prefix');j=t/(label+'-suffix');c=E/(target+'24')
  ck(label+' exact joined trace',(d/'trace.jsonl').read_bytes()+(j/'trace.jsonl').read_bytes()==(c/'trace.jsonl').read_bytes())
  for f in ['physical.bin','grasp.bin','sync.bin','state.txt','state.txt.sha256']:ck(label+' final '+f+' exact',(j/f).read_bytes()==(c/f).read_bytes())
  x=audit(d,t/(label+'-pre.txt'),H/'liblivs_route_r24.so');ck(label+' independently replay prefix',not x['failures']);splits[label]={'target':target,'checks':x['checks'],'prefix_sync_sha256':x['sync_sha256'],'prefix_grasp_sha256':x['grasp_sha256']}
 jwrite(H/'NATIVE-MATCHED.json',{'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'source_delta':source_delta,'split_prefixes':splits,'prefix_independent_checks':sum(x['checks'] for x in splits.values())});print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
