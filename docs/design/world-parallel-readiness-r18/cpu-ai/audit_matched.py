import pathlib,json,math
from verify_frontier_r18 import jwrite,sha
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence'
def read(n):return [json.loads(l) for l in (D/n/'trace.jsonl').read_text().splitlines()]
main=read('A-main');inc=read('A-incidental');bad=read('A-blocked-staging');tests=[]
def ck(n,v):tests.append({'test':n,'pass':bool(v)})
def at(rows,t):return next(r for r in rows if r['tick']==t)
def tsk(r,i):return next(x for x in r['tasks'] if x['id']==i)
def box(r,j):return r['bodies'][j]['pose']
ck('incidental-only exact main prefix through release418',main[:len(inc)]==inc and inc[-1]['tick']==418)
ck('blocked staging input retained same measured physics before release',all(box(at(main,t),j)==box(at(bad,t),j) for t in range(1,419) for j in [2,3,4]))
d0=math.hypot(box(inc[-1],4)[0]-box(inc[0],4)[0],box(inc[-1],4)[2]-box(inc[0],4)[2])
ab=sum(bool(r['pair_contacts'][4] or r['pair_contacts'][5]) for r in inc if r['hold']==18001)
lb=sum(bool(r['pair_contacts'][2] or r['pair_contacts'][3]) for r in inc if r['hold']==18001)
ck('actual incidental B moved via A-B contact without Liv-B contact',d0>=100 and ab>0 and lb==0)
ck('incidental B booking exists but zero bound start/time/receipt',tsk(inc[-1],18003)['binding'][8]==1 and tsk(inc[-1],18003)['binding'][3:7]==[0,0,0,0] and tsk(inc[-1],18003)['window'][6]==0)
ck('both adjacent bookings during A hold',tsk(at(main,352),18002)['binding'][8]==tsk(at(main,352),18003)['binding'][8]==1 and at(main,352)['hold']==18001)
for t in [353,354,416,417]:ck('successor/B physical begin blocked before release '+str(t),at(main,t)['result']=='denied_existing_hold' and at(main,t)['hold']==18001)
ck('A actual receipt not physical release',at(main,415)['hold']==18001 and tsk(at(main,415),18001)['effect'][3]==1 and at(main,418)['hold']==0)
ck('A successor uses new measured baseline',tsk(at(main,499),18002)['binding'][3]==5002 and tsk(at(main,499),18002)['baseline_pose']==box(at(main,498),3) and tsk(at(main,505),18002)['window'][6]==0 and tsk(at(main,505),18002)['effect'][3]==0)
ck('B begins new post-incidental pose',tsk(at(main,1008),18003)['binding'][3]==5003 and tsk(at(main,1008),18003)['baseline_pose']==box(at(main,1007),4) and tsk(at(main,1008),18003)['window'][6]==0 and abs(box(at(main,1007),4)[0]-box(inc[-1],4)[0])<.01)
ck('B own action uses distinct receipt and direct contact',tsk(at(main,1129),18003)['effect'][4]==180033 and tsk(at(main,1129),18003)['target_contact_steps']>0 and tsk(at(main,1129),18003)['window'][6]==2880)
st=[r for r in main if r['action']=='stale_bound']
ck('six old receipt/release requests fail without exposing successor hold',len(st)==6 and all(r['api_rc']<0 and r['hold'] in (18002,18003) and r['scheduler_before']==r['scheduler_after'] for r in st))
ck('blocked staging retained negative, no false completion',tsk(bad[-1],18002)['effect'][3]==tsk(bad[-1],18003)['effect'][3]==0)
ck('all three releases exact, no overlapping hold',all(sum(t['binding'][4] for t in r['tasks'])<=1 for r in main) and main[-1]['hold']==0)
result={'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'incidental_B_displacement_mm':d0,'A_B_pair_contact_ticks':ab,'Liv_B_direct_contact_ticks_while_A':lb,'main_sha256':sha((D/'A-main/trace.jsonl').read_bytes()),'incidental_sha256':sha((D/'A-incidental/trace.jsonl').read_bytes())}
jwrite(H/'MATCHED-OBJECT-PROOF.json',result);print(result);assert not result['failures']
