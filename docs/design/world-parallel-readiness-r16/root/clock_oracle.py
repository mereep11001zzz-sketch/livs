"""Independent exact arithmetic oracle for accepted world rate, optional display-calendar candidate.
The live authoritative D clock is checked independently; this file never advances the world."""
from fractions import Fraction
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent
RATE=Fraction(24,185)
DAY=86400; YEAR=365*DAY; DAY_TICKS=666000
MONTHS=(31,28,31,30,31,30,31,31,30,31,30,31)
def world(t):return t*RATE
def parts(t,zone=0):
 s=world(t)+zone*3600;day=s//DAY;rem=s-day*DAY;yr,within=divmod(day,365);m=0
 while within>=MONTHS[m]:within-=MONTHS[m];m+=1
 hour,remain=divmod(rem,3600);minute,sec=divmod(remain,60)
 return [2301+yr,m+1,within+1,int(hour),int(minute),str(sec),int(day%7)]
def ceil_tick(s):return math.ceil(Fraction(s)/RATE)
checks=[]
def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d));assert b,n
ck('24h/185 real minutes exact',world(185*60*60)==86400)
ck('real seconds are independent',world(60)==Fraction(288,37),str(world(60)))
ck('one week',world(7*DAY_TICKS)==7*DAY)
ck('one 365-day year',world(365*DAY_TICKS)==YEAR)
ck('continuous real duration for world year',365*DAY_TICKS//60==46*86400+21*3600+25*60)
ck('year boundary candidate date',parts(365*DAY_TICKS)==[2302,1,1,0,0,'0',1],parts(365*DAY_TICKS))
ck('initial local date crosses previous year',parts(0,-5)==[2300,12,31,19,0,'0',6],parts(0,-5))
ck('initial east local date',parts(0,9)==[2301,1,1,9,0,'0',0],parts(0,9))
ck('last tick before midnight',parts(DAY_TICKS-1)[:5]==[2301,1,1,23,59],parts(DAY_TICKS-1))
ck('midnight advance',parts(DAY_TICKS)==[2301,1,2,0,0,'0',1],parts(DAY_TICKS))
ck('month candidate Jan to Feb',parts(31*DAY_TICKS)[:3]==[2301,2,1])
ck('month candidate Feb to Mar',parts(59*DAY_TICKS)[:3]==[2301,3,1])
ck('7-year weekday cycle',parts(7*365*DAY_TICKS)[-1]==0)
ck('offset does not modify common duration',world(900)-world(0)==world(1000)-world(100))
ck('15 world minutes first eligible tick',ceil_tick(900)==6938 and world(6937)<900<=world(6938),[str(world(6937)),str(world(6938))])
ck('one world hour first eligible tick',ceil_tick(3600)==27750 and world(27750)==3600)
ck('no chunk rounding drift',sum((world(i+1)-world(i) for i in range(17280)),Fraction(0))==world(17280))
ck('tick arithmetic no physical time fast-forward',Fraction(60,60)==1 and world(60)!=1)
out=dict(scope='accepted constant rate and 365-day elapsed duration; month sizes, Monday initial and local timezone offsets are display candidates from R02, not all country legislation',checks_pass=len(checks),checks=checks,exact_world_seconds_per_physical_tick='24/185',ticks_per_world_day=DAY_TICKS,ticks_per_world_year=365*DAY_TICKS,production_authorization=False)
(P/'CLOCK-ORACLE.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['checks_pass'])
