#!/usr/bin/env python3
"""WORLD68 candidate chronology conversion; not game runtime or approved official calendar."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;S=P.parent/'world-history-r01/history-review.json';H=json.loads(S.read_text())
EPOCH=-2300;D=86400;MONTH=14;YEAR=56;WEEK=7
def label_from_index(i):
    return ('RE',i+1) if i>=0 else ('PRE',-i)
def index_from_label(era,y):
    assert era in ('RE','PRE') and type(y)==int and y>=1
    return y-1 if era=='RE' else -y
def from_absolute(seconds,offset_seconds=0,epoch_day=0):
    assert type(seconds)==int and type(offset_seconds)==int and type(epoch_day)==int
    elapsed,sec=divmod(seconds+offset_seconds,D);elapsed-=epoch_day
    i,day=divmod(elapsed,YEAR);era,y=label_from_index(i)
    m,d=divmod(day,MONTH)
    return dict(era=era,year=y,month=m+1,day=d+1,weekday_index=elapsed%WEEK+1,seconds_of_day=sec)
def to_absolute(era,y,m,d,seconds_of_day=0,offset_seconds=0,epoch_day=0):
    assert type(m)==int and 1<=m<=4 and type(d)==int and 1<=d<=14
    assert type(seconds_of_day)==int and 0<=seconds_of_day<D
    assert type(offset_seconds)==int and type(epoch_day)==int
    return (index_from_label(era,y)*YEAR+(m-1)*MONTH+d-1+epoch_day)*D+seconds_of_day-offset_seconds
def relative_year(t):
    era,y=label_from_index(t-EPOCH);return dict(era=era,year=y)
events=[]
for e in H['events']+H['exchange_events']:
    t=e['time_relative_world_year'];c=relative_year(t)
    assert index_from_label(c['era'],c['year'])+EPOCH==t
    # Source is year precision only. Never invent event month or day.
    events.append(dict(event_id=e['event_id'],relative_year=t,calendar_year=c,month=None,day=None,precision='year',status=e['status']))
assert H['calendar_days_per_world_year']==YEAR and len(events)==82
origins=[e for e in H['exchange_events'] if e['event_id']=='EX06'];assert len(origins)==1 and origins[0]['time_relative_world_year']==EPOCH
assert origins[0]['regions']==['CV01','CV07']
first=relative_year(H['candidate_first_urban_year']);modern=relative_year(0);standard=relative_year(-80)
assert first==dict(era='PRE',year=4900) and modern==dict(era='RE',year=2301)
# independent lunar phase test using half-days (59 half-days = 29.5 days).
# Zero here is an artificial fixture, NOT a chosen actual new moon or tide phase.
def moon_fixture(day,phase0=0):return (day*2+phase0)%59
# Reference local offsets: invented only, not official time zones.
def testcase(name,absolute,offset=0,epoch_day=0):
    l=from_absolute(absolute,offset,epoch_day)
    back=to_absolute(l['era'],l['year'],l['month'],l['day'],l['seconds_of_day'],offset,epoch_day)
    assert back==absolute
    return dict(name=name,absolute_seconds=absolute,offset_seconds=offset,calendar_epoch_day_offset=epoch_day,local=l,round_trip=back)
fixtures=[
 testcase('紀元直前の1秒',-1),testcase('紀元の1秒目',0),testcase('翌月の初日',MONTH*D),
 testcase('翌年直前',YEAR*D-1),testcase('翌年初日',YEAR*D),
 testcase('現代年の1日目例',(0-EPOCH)*YEAR*D),
 testcase('西側の年越し前',YEAR*D-1800,-6*3600),testcase('東側の年越し後',YEAR*D-1800,6*3600),
 testcase('30分単位の時差例',YEAR*D-1800,5*3600+1800),
 testcase('地方暦A・異なる起点',YEAR*D+12345,0,28),
 testcase('地方暦B・異なる起点',YEAR*D+12345,0,-17)]
assert fixtures[0]['local']['era']=='PRE' and fixtures[0]['local']['year']==1 and fixtures[0]['local']['month']==4 and fixtures[0]['local']['day']==14
assert fixtures[1]['local']['era']=='RE' and fixtures[1]['local']['year']==1
assert fixtures[6]['local']['year']==1 and fixtures[7]['local']['year']==2
# All days across 3 years before and after epoch plus synthetic large dates.
n=0
for i in [-100000,-4900,-1,0,1,2300,100000]:
    for day in range(YEAR):
        for s in (0,D-1):
            a=(i*YEAR+day)*D+s;l=from_absolute(a)
            assert to_absolute(l['era'],l['year'],l['month'],l['day'],l['seconds_of_day'])==a
            assert from_absolute(a+YEAR*D)['weekday_index']==l['weekday_index'];n+=1
negative=[]
for name,x in [('年0',('RE',0,1,1)),('負の表示年',('PRE',-1,1,1)),('月5',('RE',1,5,1)),('日15',('RE',1,1,15)),('不明暦元',('UNK',1,1,1)),('24時を超える秒',('RE',1,1,1,D))]:
    try:to_absolute(*x)
    except AssertionError:negative.append(name)
    else:raise AssertionError(name)
moon=[dict(world_year_offset=k,phase_halfdays=moon_fixture(k*YEAR),cycle_halfdays=59) for k in range(5)]
assert moon[0]['phase_halfdays']!=moon[1]['phase_halfdays']
report=dict(status='calendar proposal; direction approved only, name epoch adoption date and displayed modern year provisional',source_commit='abe2711e0e6b9dd37e150d12f1022bb092665e08',source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),candidate_calendar_id='CAL-COMMON-R01',candidate_name_ja='環暦',candidate_name_en='Ring Era',era='RE',before_era='PRE',epoch_relative_year=EPOCH,epoch_origin_hypothesis='CV01・CV07間の中継交易網における季節観測・日付交換の共同基準（EX06の候補時点; 歴史上の成立未検証）',international_adoption_candidate_relative_year=-80,international_adoption_candidate_year=standard,modern_candidate_year=modern,earliest_urban_candidate_year=first,days_per_year=YEAR,months_per_year=4,days_per_month=MONTH,days_per_week=WEEK,canonical_day_seconds=D,clock_speed=12,month_day_names=None,epoch_day_precision='reference first day only; historical event precise date unknown',historical_year_conversions=events,calendar_compatibility_fixtures=fixtures,round_trip_days_and_edge_seconds=n,invalid_input_rejections=negative,moon_phase_fixture=moon,actual_moon_phase_epoch=None,actual_time_zones=None,actual_local_calendars=None)
(P/'calendar-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('modern',modern,'earliest',first,'international candidate',standard,'historical year conversions',len(events),'roundtrip',n,'fixtures',len(fixtures),'negative',len(negative),'moon',moon)
