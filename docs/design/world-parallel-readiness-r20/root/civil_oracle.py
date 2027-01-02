"""Exact independent calendar/q oracle. No world or physical state mutation.
Offsets and no-leap month representation are synthetic test civil rules, not an adopted country law."""
from fractions import Fraction as F
from pathlib import Path
import json, math
P=Path(__file__).resolve().parent
Q=185; TICK=24; DAY=86400*Q; YR=365*DAY; HOUR=3600*Q
MONTH=(31,28,31,30,31,30,31,31,30,31,30,31)
def instant(year,month,day,hour=0,minute=0,sec=0,zone=0):
 assert 1<=month<=12 and 1<=day<=MONTH[month-1] and 0<=hour<24 and 0<=minute<60 and 0<=sec<60
 return (year-2301)*YR+(sum(MONTH[:month-1])+day-1)*DAY+(hour-zone)*HOUR+(minute*60+sec)*Q
def local(q,zone):
 day,rem=divmod(q+zone*HOUR,DAY)
 yr,d=divmod(day,365);m=0
 while d>=MONTH[m]:d-=MONTH[m];m+=1
 h,rem=divmod(rem,HOUR);mi,rem=divmod(rem,60*Q)
 return [2301+yr,m+1,d+1,h,mi,str(F(rem,Q)),day%7]
def tick(q0,b):return -(-(b-q0)//TICK)
def permitted(q,open_q,close_q,reserved,policy,completion=False,grace_q=120*TICK):
 # This is the externally declared fixture policy. In-flight continuation only under a valid reservation.
 return open_q<=q<close_q or (completion and policy=='finish_existing' and reserved is not None and open_q<=reserved<close_q and reserved<=q<close_q+grace_q)
checks=[]
def ck(name,ok,detail=None):
 checks.append(dict(name=name,passed=bool(ok),detail=detail));assert ok,name
close=instant(2302,1,1,zone=2)
start=instant(2301,12,31,21,59,55)
ck('venue local midnight / standard 22:00 exactly',close==instant(2301,12,31,22))
ck('standard Dec31 21:59:55 five seconds before venue boundary',close-start==5*Q)
ck('viewer local previous date at venue boundary',local(close,-3)[:6]==[2301,12,31,19,0,'0'],local(close,-3))
ck('venue local next year at same absolute instant',local(close,2)[:6]==[2302,1,1,0,0,'0'],local(close,2))
ck('tick 38 pre /39 post exact',tick(start,close)==39 and start+38*TICK<close<start+39*TICK)
ck('5 world seconds real duration exact',F(5*Q,TICK*60)==F(185,288))
aligned=close-TICK*350
ck('actual contact boundary tick350 aligned',tick(aligned,close)==350 and aligned+350*TICK==close)
ck('aligned deadline no physical time shortcut',F(350,60)==F(35,6))
open_q=close-10*HOUR; reserve=aligned+282*TICK
ck('reservation occurs before boundary',open_q<=reserve<close)
for zone in [-11,-3,0,2,9,14]:
 ck('civil instant roundtrip offset '+str(zone),instant(*local(close,zone)[:5],int(F(local(close,zone)[5])),zone)==close)
 for t in [349,350,351,408]:
  q=aligned+t*TICK
  ck('viewer independent authority '+str(zone)+' tick '+str(t),permitted(q,open_q,close,reserve,'strict',True)==(t<350))
  ck('existing policy completion '+str(zone)+' tick '+str(t),permitted(q,open_q,close,reserve,'finish_existing',True))
  ck('new begin denied after close '+str(zone)+' tick '+str(t),permitted(q,open_q,close,None,'finish_existing',False)==(t<350))
ck('grace exclusive upper boundary',not permitted(close+120*TICK,open_q,close,reserve,'finish_existing',True))
ck('grace last quantum',permitted(close+120*TICK-1,open_q,close,reserve,'finish_existing',True))
ck('future reservation not valid',not permitted(close+24,open_q,close,close,'finish_existing',True))
ck('no reservation not valid',not permitted(close+24,open_q,close,None,'finish_existing',True))
ck('rational calendar unchanged 365 days',instant(2302,1,1)-instant(2301,1,1)==YR)
ck('local date may differ but duration unchanged',local(close,2)[0]!=local(close,-3)[0] and (close-reserve)==68*TICK)
# Exhaust all month/date boundaries and offsets, both before and after initial epoch.
for yr in [2300,2301,2302]:
 for m in range(1,13):
  for zone in [-12,-3,0,2,14]:
   q=instant(yr,m,1,zone=zone)
   ck('month-boundary '+str((yr,m,zone)),local(q,zone)[:6]==[yr,m,1,0,0,'0'] and local(q-1,zone)[:3]!=local(q,zone)[:3])
out=dict(scope='synthetic fixed-offset civil fixture, separate from actual native verification',checks_pass=len(checks),checks=checks,close_q=close,aligned_origin_q=aligned,nonaligned_origin_q=start,clock={'q_per_world_sec':Q,'q_per_physical_tick':TICK,'phys_hz':60},production_authorization=False)
(P/'CIVIL-ORACLE.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');print(len(checks),close,aligned,start)
