"""Matched initial/final and native physical controls, independent analysis of trace fields."""
import pathlib,json,math
from verify_frontier_r20 import jwrite
H=pathlib.Path(__file__).resolve().parent;P=H.parent/'contract/evidence'
def rows(c):return [json.loads(x) for x in (P/c/'trace.jsonl').read_text().splitlines()]
def obj(r):return r['bodies'][3]['pose']
def pos(r,i):return r['bodies'][i]['pose'][:3]
def dist(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
def main():
 tests=[]
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 for c in ['A-coop','A-coop-one','A-coop-no-consent','A-handoff','A-handoff-nodrive','A-cross-control','B-other']:
  for f in ['trace.jsonl','slot.bin','coop.bin','physics19.bin']:
   ck(c+' initial same as canonical '+f,(P/('initial-'+c)/f).read_bytes()==(P/(c+'20')/f).read_bytes())
 coop={}
 for c in ['A-coop','A-coop-one','A-coop-no-consent']:
  r=rows(c+'20');b=next(x for x in r if x['tick']==100 and x['action']=='M');e=next(x for x in r if x['tick']==240 and x['action']=='E')
  coop[c]={'object_displacement_mm':dist(obj(b),obj(e)),'credits':[sum(x['credit'][i] for x in r) for i in [0,1]],'outcome':r[-1]['coop'][9],'members':r[-1]['members']}
 ck('two actor real shared outcome',coop['A-coop']['credits']==[127,127] and coop['A-coop']['outcome']==200050)
 ck('one actor actually moves same object yet no shared outcome',coop['A-coop-one']['credits']==[127,0] and coop['A-coop-one']['outcome']==0 and coop['A-coop-one']['object_displacement_mm']>=100)
 ck('missing consent both drive blocked',coop['A-coop-no-consent']['credits']==[0,0] and coop['A-coop-no-consent']['object_displacement_mm']<1 and coop['A-coop-no-consent']['outcome']==0)
 a,b=rows('A-handoff20'),rows('A-handoff-nodrive20')
 pa=[x for x in a if x['advanced'] and x['tick']<=521];pb=[x for x in b if x['advanced'] and x['tick']<=521]
 ck('handoff positive and zero-drive control physical prefix exact same length',len(pa)==len(pb)==521)
 ck('handoff same physical prefix before first new drive',[x['bodies'] for x in pa]==[x['bodies'] for x in pb])
 cross={}
 for c in ['initial-A-auto-cross','A-auto-cross20','A-cross-control20']:
  r=rows(c);cross[c]={'gap_mm':min(x['actual_gap_mm'] for x in r),'peer_contact_ticks':sum(bool(x['pair_contacts'][0] or x['pair_contacts'][1]) for x in r),'final_poses':[pos(r[-1],i) for i in (2,5)],'last_auto_mode':next((x['autonomous_mode'] for x in r[::-1] if x['action']=='J'),None)}
 ck('initial fixed horizon stalled',cross['initial-A-auto-cross']['last_auto_mode']==1)
 ck('new local route opposite ends, no collision',cross['A-auto-cross20']['last_auto_mode']==2 and cross['A-auto-cross20']['final_poses'][0][0]>950 and cross['A-auto-cross20']['final_poses'][1][0]<-950 and cross['A-auto-cross20']['peer_contact_ticks']==0)
 ck('uncontrolled matched goal crossing collides',cross['A-cross-control20']['peer_contact_ticks']>0)
 jwrite(H/'NATIVE-MATCHED.json',{'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'cooperative':coop,'crossing':cross})
 print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
