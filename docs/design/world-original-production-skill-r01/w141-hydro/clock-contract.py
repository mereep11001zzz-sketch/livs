"""Deterministic integer calendar and physical clock, no floating timestep scheduling."""
from dataclasses import dataclass,asdict
from fractions import Fraction
import json,hashlib,random
from pathlib import Path
P=Path('w141-hydro');DAY=86400;YEAR=56*DAY
@dataclass
class Clock:
 calendar_seconds:int
 physical_steps:int
 physical_year_days:int
 step_seconds:int
 def __post_init__(self):
  if any(type(v) is not int for v in (self.calendar_seconds,self.physical_steps,self.physical_year_days,self.step_seconds)):raise ValueError('clock fields must be integers, not float or bool')
  if self.physical_year_days not in (56,365) or self.step_seconds not in (1800,3600) or self.calendar_seconds<0 or self.physical_steps<0:raise ValueError('invalid clock contract/state')
  if self.physical_steps>self.calendar_seconds*self.physical_year_days//(56*self.step_seconds):raise ValueError('committed steps ahead of calendar')
 def advance(self,calendar_delta):
  if type(calendar_delta) is not int or calendar_delta<0:raise ValueError('calendar delta must be nonnegative integer seconds')
  self.calendar_seconds+=calendar_delta
  # exact physical seconds = calendar_seconds * year_days /56
  total=self.calendar_seconds*self.physical_year_days
  target=total//(56*self.step_seconds)
  n=target-self.physical_steps;assert n>=0
  return n
 def pending(self):return self.calendar_seconds*self.physical_year_days//(56*self.step_seconds)-self.physical_steps
 def commit(self,n):
  if type(n) is not int or not 0<=n<=self.pending():raise ValueError('cannot commit unrequested climate steps')
  self.physical_steps+=n
 def state(self):
  n=self.calendar_seconds*self.physical_year_days;phase=self.calendar_seconds%YEAR
  return {**asdict(self),'physical_seconds_numerator':n,'physical_seconds_denominator':56,'pending_physics_numerator':n-self.physical_steps*self.step_seconds*56,'pending_integrator_steps':self.pending(),'fractional_remainder_numerator':n%(56*self.step_seconds),'committed_climate_seconds':self.physical_steps*self.step_seconds,'committed_climate_phase_numerator':(self.physical_steps*self.step_seconds)%(self.physical_year_days*DAY),'committed_climate_phase_denominator':self.physical_year_days*DAY,'season_phase_numerator':phase,'season_phase_denominator':YEAR,'calendar_day_phase_seconds':self.calendar_seconds%DAY}
 def save(self):return json.dumps({'schema':'LIVS-clock-141-v1',**asdict(self)},sort_keys=True,separators=(',',':'))
 @classmethod
 def load(cls,s,expected_mode=None,expected_dt=None):
  def strict_pairs(pairs):
   d={}
   for k,v in pairs:
    if k in d:raise ValueError('duplicate clock field')
    d[k]=v
   return d
  q=json.loads(s,object_pairs_hook=strict_pairs)
  if not isinstance(q,dict) or set(q)!={'schema','calendar_seconds','physical_steps','physical_year_days','step_seconds'}:raise ValueError('clock fields/schema mismatch')
  schema=q.pop('schema',None)
  if schema!='LIVS-clock-141-v1':raise ValueError('clock schema mismatch')
  x=cls(**q)
  if expected_mode is not None and (type(expected_mode) is not int or x.physical_year_days!=expected_mode):raise ValueError('clock mode migration required or noninteger expected mode')
  if expected_dt is not None and (type(expected_dt) is not int or x.step_seconds!=expected_dt):raise ValueError('step migration required or noninteger expected step')
  return x
def run():
 results=[];negative=[];backlog_example=Clock(0,0,365,3600);due=backlog_example.advance(14*DAY);backlog_example.commit(due//2);frozen_backlog=Clock.load(backlog_example.save()).state();assert frozen_backlog==backlog_example.state() and frozen_backlog['pending_integrator_steps']>0
 tests=[('negative_delta',lambda:Clock(0,0,56,3600).advance(-1)),('overcommit',lambda:Clock(0,0,56,3600).commit(1)),('mode_mismatch',lambda:Clock.load(Clock(0,0,56,3600).save(),365)),('step_mismatch',lambda:Clock.load(Clock(0,0,56,3600).save(),56,1800)),('bad_schema',lambda:Clock.load('{}')),('committed_ahead',lambda:Clock(0,1,56,3600)),('float_calendar',lambda:Clock(.5,0,56,3600)),('bool_steps',lambda:Clock(0,False,56,3600)),('float_persisted_mode',lambda:Clock.load(Clock(0,0,56,3600).save().replace('56','56.0'))),('float_expected_mode',lambda:Clock.load(Clock(0,0,56,3600).save(),56.0)),('float_expected_dt',lambda:Clock.load(Clock(0,0,56,3600).save(),56,3600.0)),('bool_expected_mode',lambda:Clock.load(Clock(0,0,56,3600).save(),True)),('duplicate_persisted_field',lambda:Clock.load(Clock(0,0,56,3600).save().replace('"calendar_seconds":0','"calendar_seconds":0,"calendar_seconds":0')))]
 for key,fn in tests:
  try:fn();raise AssertionError(key)
  except ValueError:negative.append(key)
 for mode in [56,365]:
  for dt in [3600,1800]:
   r=random.Random(141);target=100*YEAR+17*DAY+12345
   c=Clock(0,0,mode,dt);d=Clock(0,0,mode,dt);d.commit(d.advance(target))
   remaining=target;total=0;saves=0
   while remaining:
    step=min(remaining,r.randint(1,5*DAY));due=c.advance(step);remaining-=step
    # arbitrary partial work, including backlog surviving checkpoint/reload
    done=r.randint(0,due);c.commit(done);total+=done
    if r.randrange(4)==0:c=Clock.load(c.save());saves+=1
   due=c.pending();c.commit(due);total+=due
   assert c.state()==d.state() and total==d.physical_steps
   # 4 season boundaries exact via rational map; scheduler residual <dt always.
   boundaries=[]
   for s in range(5):
    q=Clock(0,0,mode,dt);q.commit(q.advance(s*14*DAY));st=q.state()
    boundaries.append(dict(calendar_day=s*14,physical_days=float(Fraction(st['physical_seconds_numerator'],56*DAY)),step_count=q.physical_steps,pending_seconds=float(Fraction(st['pending_physics_numerator'],56)),season_phase=float(Fraction(st['season_phase_numerator'],YEAR))))
   # Compare incorrect integer rounded conversion of calendar seconds to physical seconds.
   naive=target*round(mode/56)
   exact=Fraction(target*mode,56)
   err=float(naive-exact)
   results.append(dict(mode=mode,step=dt,replay_save_load_count=saves,total_physical_steps=total,state=c.state(),season_boundaries=boundaries,naive_round_rate_error_days=err/DAY,state_sha256=hashlib.sha256(c.save().encode()).hexdigest()))
 (P/'clock-validation.json').write_text(json.dumps(dict(contract='deterministic integer clock, calendar seconds separate from physical forcing year, phase from calendar not physical day/night',results=results,negative_rejected=negative,backlog_example=frozen_backlog,server_notes='authoritative world/calendar tick; climate commits only after successful integration and persisted state; backlog stored, never silently skipped; forcing evaluated at committed climate time, calendar display may lead while lagged; multiplayer sleep does not advance calendar; optional solo skip only advances calendar request and processes backlog; no claim real-time performance'),indent=2))
if __name__=='__main__':run()
