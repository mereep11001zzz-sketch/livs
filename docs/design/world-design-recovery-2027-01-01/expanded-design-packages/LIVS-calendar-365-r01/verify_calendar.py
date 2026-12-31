from fractions import Fraction
from pathlib import Path
import json,csv
MONTHS=(31,28,31,30,31,30,31,31,30,31,30,31)
WEEKDAYS='月火水木金土日'
P=[0]
for n in MONTHS:P.append(P[-1]+n)
assert P[-1]==365
def day(y,m,d):
    if not (1<=m<=12 and 1<=d<=MONTHS[m-1]):raise ValueError('invalid date')
    return y*365+P[m-1]+d-1
def date(n):
    y,i=divmod(n,365)
    for m in range(1,13):
        if i<P[m]:return y,m,i-P[m-1]+1
def display_year(y):
    n=y+2301
    return ('RE',n) if n>=1 else ('PRE',1-n)
def relative(era,n):
    if n<1 or era not in ('RE','PRE'):raise ValueError('invalid era')
    return (n if era=='RE' else 1-n)-2301
def local(s,z):
    n,t=divmod(s+z*60,86400)
    return date(n),WEEKDAYS[n%7],t
def nth_weekday(y,m,w,n):
    first=day(y,m,1)
    d=1+(w-first%7)%7+(n-1)*7
    return d if d<=MONTHS[m-1] else None
def week_year(n):
    y=date(n)[0]
    def start(y):
        jan4=day(y,1,4)
        return jan4-jan4%7
    if n<start(y):y-=1
    elif n>=start(y+1):y+=1
    return y,(n-start(y))//7+1
count=0
for y in range(-8000,81):
    assert relative(*display_year(y))==y
    for m,n in enumerate(MONTHS,1):
        for d in range(1,n+1):
            nd=day(y,m,d);assert date(nd)==(y,m,d);count+=1
assert display_year(-2301)==('PRE',1) and display_year(-2300)==('RE',1)
assert date(day(-2301,12,31)+1)==(-2300,1,1)
assert date(365)==(1,1,1) and day(0,12,31)%7==0 and day(1,1,1)%7==1
for y in range(-12,13):
    for m in range(1,13):
        for d in range(1,MONTHS[m-1]+1):assert day(y,m,d)%7==day(y+7,m,d)%7
invalid=0
for m,d in [(2,29),(4,31),(0,1),(1,0),(13,1)]:
    try:day(0,m,d)
    except ValueError:invalid+=1
assert invalid==5
zcount=0
for s in [-31536001,-86401,-86400,-1,0,1,86399,86400,31535999,31536000]:
    for z in [-720,-300,0,330,345,540,840]:
        dt,w,t=local(s,z);assert day(*dt)*86400+t-z*60==s;zcount+=1
assert local(0,-300)==((-1,12,31),'日',19*3600)
assert local(0,540)==((0,1,1),'月',9*3600)
assert nth_weekday(0,5,6,2)==13
assert nth_weekday(0,2,0,5) is None
assert week_year(364)==(1,1)
assert week_year(365)==(1,1)
assert Fraction(2592000)*Fraction(73,6)==31536000
assert Fraction(1440)*Fraction(73,6)%1440==240
# reference calendar data, rate and date conversion only
out=Path(__file__).parent
with (out/'months-2301.tsv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['month','world_days','first_weekday','end_weekday','real_hours_at_30d_year','north_season','south_season'])
    for m,n in enumerate(MONTHS,1):
        ns='冬' if m in (12,1,2) else '春' if m in (3,4,5) else '夏' if m in (6,7,8) else '秋'
        ss={'春':'秋','夏':'冬','秋':'春','冬':'夏'}[ns]
        w.writerow([m,n,WEEKDAYS[day(0,m,1)%7],WEEKDAYS[day(0,m,n)%7],round(720*n/365,6),ns,ss])
audit={'date_roundtrip_cases':count,'era_year_roundtrip_cases':8081,'zone_roundtrip_cases':zcount,'invalid_dates_rejected':invalid,'week_cycle_checks':25*365,'nth_weekday_examples':2,'week_year_examples':2,'exact_30d_clock':True,'actual_simulation_verified':False,'production_authorization':False}
(out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(audit)
