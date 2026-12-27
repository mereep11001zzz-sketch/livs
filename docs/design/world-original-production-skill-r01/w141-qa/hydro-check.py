from importlib.util import spec_from_file_location,module_from_spec
from fractions import Fraction
import random
D=ROOT/'w141-hydro';s=spec_from_file_location('qa141clock',D/'clock-contract.py');m=module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);j=read(D/'clock-validation.json')
for q in j['results']:
 mode=q['mode'];dt=q['step'];v=q['state'];n=v['calendar_seconds'];target=Fraction(n*mode,56);ck('clock independently reconstructed saved rational map '+str((mode,dt)),v['physical_steps']==target//dt and v['pending_physics_numerator']==int(target*56-v['physical_steps']*dt*56) and v['season_phase_numerator']==n%(56*86400) and v['calendar_day_phase_seconds']==n%86400)
 for b in q['season_boundaries']:
  day=b['calendar_day'];x=Fraction(day*mode,56);ck('clock independent boundary '+str((mode,dt,day)),b['physical_days']==float(x) and b['step_count']==(x*86400)//dt and b['pending_seconds']==float(x*86400%dt) and b['season_phase']==float(Fraction(day%56,56)))
for years in [56,365]:
 for dt in [1800,3600]:
  r=random.Random(874141+years+dt);c=m.Clock(0,0,years,dt);n=0;committed=0
  for i in range(70):
   delta=r.randrange(1,333333);n+=delta;due=(Fraction(n*years,56)//dt)-committed;ck('clock heldout exact due '+str((years,dt,i)),c.advance(delta)==due);k=r.randrange(due+1);c.commit(k);committed+=k
   if i%7==0:c=m.Clock.load(c.save(),years,dt)
  ck('clock heldout checkpoint exact '+str((years,dt)),c.calendar_seconds==n and c.physical_steps==committed and c.pending()==Fraction(n*years,56)//dt-committed)
# Contract says persisted state is integer clock; malformed inputs must not become fractional tick states.
for key,v in [('calendar_seconds',1.5),('physical_steps',False),('physical_year_days',56.0),('step_seconds',True)]:
 st={'schema':'LIVS-clock-141-v1','calendar_seconds':0,'physical_steps':0,'physical_year_days':56,'step_seconds':3600};st[key]=v
 try:c=m.Clock.load(json.dumps(st));bad=False
 except (ValueError,TypeError):bad=True
 ck('clock malformed persisted type '+key+' must reject',bad,{'value':v})
# Actual coupled numeric source closure and explicit stopped cases.
j=read(D/'coupled-results.json');ck('hydro exact freeze SHA',sha(D/'design-freeze.json')==j['freeze_sha256']);
for p,h in j['source_hashes'].items():ck('hydro recovered forcing/ref '+p,sha(ROOT/p)==h)
rr=rows(D/'coupled-seasonal.csv');groups=collections.defaultdict(list)
for q in rr:groups[q['name']].append(q)
for n,r in j['cases'].items():
 planned=int(r['physics_days']*86400/r['dt_s']);ck(n+' independently planned physical seconds',r['planned_steps']==planned and (not r['complete'] or r['steps']==planned))
 if not r['complete']:ck(n+' actual liquid-only case physical annual completion',False,r['failure'])
 g=groups[n];initial=np.array(r['initial_totals']);end=np.array(r['final_totals']);res=np.array(r['final_residual']);ck(n+' independent committed dry/water conservation',np.max(abs((end-initial)[:2]-res[:2]))<1e-7 and np.max(abs(res[:2])/np.maximum(abs(initial[:2]),1))<1e-10)
 ck(n+' reported energy residual finite bound (not independent raw radiation integration)',abs(res[2])/abs(initial[2])<1e-9 and r['max_saturation_excess_mm']<.001 and np.min(r['final_dry_mass_lower'])>0 and np.min(r['final_water_vapor_lower'])>=0 and np.min(r['final_surface_water_mm'])>=0)
 for k,a in enumerate(g):ck(n+' actual partial/complete seasonal time mapping '+str(k),abs(float(a['calendar_day'])-float(a['end_physics_day'])*56/r['physics_days'])<1e-8 and abs(float(a['dry_relative_residual']))<1e-10 and abs(float(a['water_relative_residual']))<1e-10 and abs(float(a['energy_relative_residual']))<1e-9)
 if r['complete']:ck(n+' independent annual P/E seasonal totals',len(g)==4 and abs(sum(float(x['ev_mm_mean']) for x in g)-r['total_E_mm'])<1e-7 and abs(sum(float(x['P_mm_mean']) for x in g)-r['total_P_mm'])<1e-7)
# Actual transport callable heldout arbitrary grid with reversed speed; analytical one-circuit exact return.
s=spec_from_file_location('qa141coupled',D/'coupled.py');c=module_from_spec(s);s.loader.exec_module(c)
err=[]
for N in [36,72]:
 q=1.1+.17*np.sin(2*np.pi*(np.arange(N)+.5)/N)+.06*np.cos(4*np.pi*(np.arange(N)+.5)/N);dx=2400000/N;vel=-2.7;steps=3*N;dt=2400000/abs(vel)/steps;v=q.copy()
 for k in range(steps):v=c.adv(v,vel,dt,dx,method='muscl')
 rms=float(np.sqrt(np.mean((v-q)**2)));err.append(rms);ck('hydro actual reversed wind independent one-circuit '+str(N),np.min(v)>0 and abs(v.sum()-q.sum())<1e-9 and np.array_equal(c.adv(np.ones(N),vel,dt,dx),np.ones(N)),{'rms':rms})
ck('hydro own reverse wind grid refinement improves',err[1]<err[0],err)
pending('hydro full independent radiation/upper layer raw reconstruction, real atmosphere and climate capacity','archive phase coupling only; synthetic ring fixed winds and liquid-only domain; report failed freeze and no real geography adoption')
# Current strict caller expected modes and independent actual numerical scheduling reuse.
for em,ed in [(56.0,3600),(56,3600.0),(True,3600)]:
 try:m.Clock.load(m.Clock(0,0,56,3600).save(),em,ed);bad=False
 except ValueError:bad=True
 ck('clock strict caller expected field type '+repr((em,ed)),bad)
rootj=read(ROOT/'w141-root/clock-coast-reuse-results.json');ck('clock actual coast reused exact source',sha(D/'clock-contract.py')==rootj['clock_sha256'] and sha(D/'coupled.py')==rootj['coast_sha256'])
# Independent own split request schedule; 4 modes, short actual physical coupled step + replay every chunk.
for row in rootj['rows']:
 mode=row['mode'];dt=row['step_seconds'];t=Fraction(176543*mode,56);ck('clock-to-coast root reuse report exact Fraction '+str((mode,dt)),row['actual_physics_steps']==row['expected_physical_steps']==t//dt and Fraction(row['phase_fractional_remainder_seconds'])==t%dt and row['all_model_fields_bit_equal'] and row['artificial_failed_attempt_clock_model_unchanged'])
 a=m.Clock(0,0,mode,dt);b=m.Clock(0,0,mode,dt);base=c.initialise();other=c.initialise();total=18119
 for _ in range(a.advance(total)):c.step(base,dt,mode*86400,5,-3);a.commit(1)
 for q in [13,3891,144,71,14000]:
  due=b.advance(q)
  for _ in range(due//2):c.step(other,dt,mode*86400,5,-3);b.commit(1)
  b=m.Clock.load(b.save(),mode,dt);other=c.load_bytes(c.state_bytes(other))
 for _ in range(b.pending()):c.step(other,dt,mode*86400,5,-3);b.commit(1)
 ck('clock actual coupled heldout one-shot/split exact '+str((mode,dt)),a.state()==b.state() and all(np.array_equal(base[k],other[k]) for k in base) and base['steps']==a.physical_steps==Fraction(total*mode,56)//dt)
