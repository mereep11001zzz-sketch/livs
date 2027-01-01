import json,math,pathlib
p=pathlib.Path(__file__).resolve().parent
def read(n):return json.loads((p/n).read_text())
def lines(n):return [json.loads(l) for l in (p/n).read_text().splitlines()]
rows=[]
def gate(name,ok,actual,criteria):rows.append(dict(name=name,status='PASS' if ok else 'FAIL',actual=actual,criteria=criteria))
g=read('geometry-holdout.json')
for typ in ['loglinear','pchip']:
 z=[x for x in g if x['method']==typ];e=max(max(x['mass_rel'],x['area_rel']) for x in z);gate('geometry holdout '+typ,e<=.03,e,'R12 local moment tolerance 3% reused, not observation validation')
s=read('speed-results.json');e=max(x['rel'] for x in s);gate('HW10 actual calculator',e<=.001,e,'0.1% numerical cross implementation tolerance (calculator uses rounded pi and output)')
d=read('density-results.json');e=max(x['abs_density_difference'] for x in d);gate('P3 extracted compiled cloud rime density',e<1e-8,e,'absolute 1e-8 kg/m3')
e=max(x['bulk_abs_error'] for x in d);gate('P3 extracted bulk rime density',e<1e-8,e,'absolute 1e-8 kg/m3 within valid domain only')
for file,keys in [('event-controls.json',['mass_error','volume_error','heat_error']),('aggregation-controls.json',['aggregation_mass_error','aggregation_rime_error','aggregation_volume_error','thermal_error']),('fragment-results.json',['mass_error','rime_error','vol_error'])]:
 a=read(file)
 for k in keys:
  r=max(x[k] for x in a);gate(file+' '+k,r<1e-10,r,'R12 ledger tolerance 1e-10')
a=read('fragment-results.json');e=max(x['work']-x['available'] for x in a);gate('candidate fragment energy cap',e<=1e-18,e,'synthetic positive energy budget, not calibrated work')
gate('candidate zero impact',all(x['emitted']==0 for x in a if not x['v']),sum(x['emitted'] for x in a if not x['v']),'zero')
for k in ['expected','emitted']:
 gate('positive collision '+k,any(x[k]>0 for x in a if x['v']>0),max(x[k] for x in a),'positive control')
e=read('edge-comparison.json')
gate('R12 48-bin false overflow',False,next(x['r12_overflow_fraction'] for x in e if x['B']==48 and x['increment_ratio']==.005),'known analytic in-domain negative control, expected zero')
r=max(abs(x['cohort_overflow_ratio']-x['exact_overflow_ratio']) for x in e);gate('cohort edge classification',r<1e-12,r,'physical limit unchanged, mass ratio tolerance 1e-12')
r=max(max(x['cohort_mass_error'],x['cohort_number_error']) for x in e);gate('cohort edge conservation',r<1e-10,r,'mass/count relative to upper mass and one particle')
trace=lines('trace-results.jsonl');base=read('R12-bounded-results.json');match=[next(b for b in base if b['case']==x['case'] and b['n']==80 and b['B']==48) for x in trace]
gate('R12 instrumentation same stopping time',all(x['time_s']==y['time_s'] and x['overflow_kg']==y['overflow_kg'] for x,y in zip(trace,match)),[x['time_s'] for x in trace],'exact same failure preserved')
parent=lines('parent-trace-results.jsonl')
gate('parent trace same stopping time',all(x['time_s']==y['time_s'] and x['overflow_kg']==y['overflow_kg'] for x,y in zip(parent,trace)),[x['time_s'] for x in parent],'exact same failure preserved')
gate('actual R12 cold snow support',all(x['completed'] for x in trace),sum(x['completed'] for x in trace),'all 3 1800s complete; unchanged failure')
b=read('measured-breakup-results.json');r=max(x['r12_max_products']/x['count'] for x in b)
gate('R12 number of products cannot span observed fragments',False,r,'upper bound 3 products vs measured 143–569; not identical net count')
for k in ['relative_error_measuredD','relative_error_nominalD']:
 r=sum(x[k] for x in b)/len(b);gate('published lab fit reproduction '+k,r<=.2,r,'exploratory 20% mean absolute relative discrepancy, not independent validation')
r=sum(abs(x['projected_area_sensitivity']/x['count']-1) for x in b)/len(b);gate('projected area interpretation sensitivity',r<=.2,r,'20% exploratory, not selecting the best after seeing results')
a=[y for x in b for y in x['sensitivity']];gate('unconstrained lab FSD mass/work sensitivity',all(y['within_mass'] and y['within_total_energy'] for y in a),sum(y['within_mass'] and y['within_total_energy'] for y in a),'all 72 sensitivity states should be feasible to adopt unmodified; not measured W or density')
h=read('rime-history-results.json');e=max(x['error'] for x in h);gate('mixed rime growth histories vs compiled P3',e<1e-8,e,'bulk density via additive rime volume')
o=read('dry-optical-geometry.json');gate('dry optical geometry positive',all(x['extinction_per_kg']>0 and x['effective_radius']>0 for x in o),len(o),'8 habits 4 max dimensions; dry only')
fd=read('fragment-distribution-control.json');a,b=fd;gate('fragment count identical but survivor and area resolved',abs(a['mass']-b['mass'])<1e-12 and a['net_new']==b['net_new']==12 and a['largest']>.99 and b['largest']<.08 and b['area_ratio']/a['area_ratio']>2, [a['largest'],b['largest'],a['area_ratio'],b['area_ratio']],'synthetic negative control retains distinct mass spectrum; not real optical flux')
gate('rimed geometry physically observed',False,'no rimed shape/area observations joined to state','held-out rimed-particle geometry required')
gate('coupled column and all-sky radiation',False,'local controls only; no new R13 full-column solve','full R10/R12 input replay and optical budget required')
gate('global climate qualification',False,'R06 latest annual runs remain failed','365d atmosphere/ocean/ice/energy & South Nagi gates remain')
out=dict(passed=sum(x['status']=='PASS' for x in rows),failed=sum(x['status']=='FAIL' for x in rows),gates=rows,production_authorization=False)
(p/'audit-results.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['passed'],out['failed'])
