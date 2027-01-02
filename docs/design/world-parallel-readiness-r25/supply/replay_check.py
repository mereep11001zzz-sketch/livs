from controls import *
S=Path(__file__).resolve().parent
m=model('irregular_outage');a,t=run(m,100,offline=False,hold=True,integral=True);b=next(q for q in load(S/'INTEGRAL-SELECTED-DYNAMICS.json') if q['case']==m['name'] and not q['offline'] and q['planner_tick']==100);assert a==b
a,t=run(m,100,offline=False,hold=True,integral=True,strict=True);b=next(q for q in load(S/'STRICT-DYNAMICS.json') if q['case']==m['name'] and q['planner_tick']==100);assert a==b
dump('SELECTED-REPLAY.json',dict(exact_files=8,exact_integral_trajectory=1,exact_strict_trajectory=1,total_exact=10,scope='selected 6 base paths, 10 analytic controls, 4 negatives, 1 integral hold and 1 strict trajectory; timing excluded',actual_qualified=False));print('10 exact selected replay checks')
