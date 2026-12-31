# Arithmetic reference only: one world clock, rational world seconds/real second.
from fractions import Fraction as F
from pathlib import Path
import json,csv,random
P=Path(__file__).resolve().parent
rng=random.Random(20261231);records=[]
for D in [F(43200,365),F(120),F(152),F(165),F(185),F(216),F(222)]:
 rate=F(1440)/D
 total=F(D*60);assert total*rate==86400
 # canonical tick + remainder, integer nanosecond interface here shown in fractional exact seconds.
 for trial in range(30):
  seq=[(rng.randrange(1,100000),bool(rng.randrange(2))) for i in range(80)]
  t=F(0);ref=F(0);state=None
  for i,(ms,active) in enumerate(seq):
   if active:t+=F(ms,1000)*rate
   ref+=F(ms,1000)*rate if active else 0
   if i==40:
    whole=t.numerator//t.denominator;rem=t-whole
    state=json.loads(json.dumps({'whole':whole,'num':rem.numerator,'den':rem.denominator,'clock_num':rate.numerator,'clock_den':rate.denominator}))
    t=state['whole']+F(state['num'],state['den'])
   assert t==ref
  assert t==sum(F(ms,1000)*rate for ms,on in seq if on)
 records.append(dict(day_min=float(D),clock_numerator=rate.numerator,clock_denominator=rate.denominator,one_day_exact=True,split_pause_save_trials=30))
# Global-only rate change at a versioned boundary in a hypothetical separate world:
# no rewriting past timestamps, no per-player independent clock.
old=F(288,37);new=F(240,37);t=100*old;old_event=t;future=t+100*new
assert old_event==100*old and future-old_event==100*new
(P/'clock-results.json').write_text(json.dumps({'results':records,'clock_boundary_control':True,'actual_engine_tests':0},indent=2))
print(records)
