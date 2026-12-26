import json, math, csv, hashlib, subprocess
from pathlib import Path
P=Path(__file__).resolve().parent; W=P.parent
BASE='cdf73059c0fbf1bc4726bc79205ace9c0397a695'
src={'fixtures':'w131-assets/fixtures.json','district':'w131-district/district-input.json'}
manifest=[]
for k,f in src.items():
 p=W/f
 if not p.exists():p=W.parent/'world-district-country-conditions-r01'/f
 b=p.read_bytes()
 blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 gitpath='docs/design/world-district-country-conditions-r01/'+f
 expected=subprocess.check_output(['git','-C',str(W/'livs-geo-cache'),'rev-parse',BASE+':'+gitpath],text=True).strip()
 assert expected==blob
 manifest.append({'name':k,'source_commit':BASE,'source_path':gitpath,'git_blob':blob,'sha256':hashlib.sha256(b).hexdigest()})
 src[k]=json.loads(b)
F={x['id']:x for x in src['fixtures']['fixtures']}
# Independent synthetic adult envelopes. No measured person, no claims of percentiles or feasible morphology.
keys=['id','height','mass','shoulder_width','hip_width','popliteal','buttock_knee_length','thigh_thickness','shoulder_h','arm_reach','hand_aperture','foot_length','foot_width','carry_limit_kg','step_lift_limit_m']
values=[
 ['P1700',1.70,65,.40,.37,.43,.55,.13,1.39,.63,.085,.245,.095,8,.20],
 ['P1800',1.80,78,.46,.40,.47,.61,.16,1.48,.70,.095,.27,.105,12,.24],
 ['H1500',1.50,49,.36,.35,.36,.48,.12,1.20,.51,.060,.22,.085,5,.12],
 ['H1950',1.95,115,.54,.48,.53,.69,.20,1.60,.74,.110,.31,.12,15,.24],
 ['Hwide',1.72,135,.64,.61,.45,.59,.24,1.40,.60,.075,.265,.13,8,.16],
 ['Hshortreach',1.80,78,.43,.39,.46,.60,.16,1.48,.49,.060,.27,.10,6,.18]]
profiles=[dict(zip(keys,v)) for v in values]
tests=[]; results=[]
def ck(name,b): tests.append({'test':name,'passed':bool(b)});assert b,name
def add(p,case,measure,limit,ok,alt):
 results.append({'body':p['id'],'case':case,'measure':round(measure,6),'limit':round(limit,6),'condition_pass':bool(ok),'alternative_if_failed':alt})
# fixture axes local x width,y depth,z vertical; seat support defined by top
chair=F['FX02']; seat=chair['capacity']['seat_height_m']; top=next(x for x in chair['parts'] if x['id']=='top'); seat_w,seat_depth=top['size'][:2]
desk=F['FX03']; underside=next(x for x in desk['parts'] if x['id']=='top')['origin'][2]
desk_clear_w=desk['dimensions_m'][0]-2*next(x for x in desk['parts'] if x['id']=='leg0')['size'][0]
door=F['FX01']['capacity']; bottle=F['FX13']; bottle_d=bottle['dimensions_m'][0]
ramp=next(x['garden']['ramp'] for x in src['district']['buildings'] if x['id']=='D-NATURE')
# explicit fixture test assumptions not ergonomic standards
margin=.025; shoe=.015; g=9.81
for p in profiles:
 # sagittal seated approximation: feet flat if seat-height within +/- 50 mm of shoe-adjusted popliteal height; separately depth and thigh clearance.
 width_req=p['hip_width']+2*margin
 seated_delta=seat-(p['popliteal']+shoe)
 depth_margin=p['buttock_knee_length']-seat_depth
 add(p,'FX02 hip clearance',width_req,seat_w,width_req<=seat_w,'wider chair')
 add(p,'FX02 seat height mismatch abs',abs(seated_delta),.05,abs(seated_delta)<=.05,'footrest or height-adjusted chair')
 add(p,'FX02 front thigh margin',depth_margin,.03,depth_margin>=.03,'shorter seat or suitable back support; upper depth approximation')
 add(p,'FX02 nominal static mass',p['mass'],chair['capacity']['mass_limit_kg'],p['mass']<=chair['capacity']['mass_limit_kg'],'higher nominal-capacity seat; real strength unknown')
 knees_z=seat+p['thigh_thickness']+.02
 add(p,'FX03 under-table thigh height',knees_z,underside,knees_z<=underside,'raised or thinner-top table')
 add(p,'FX03 gap between legs',width_req,desk_clear_w,width_req<=desk_clear_w,'wider gap or alternate seating')
 # static CoM support in plan: fixture mass center using nominal part volumes + hypothetical centered seated load
 mx=sum(x['nominal_mass_kg']*(x['origin'][0]+x['size'][0]/2) for x in chair['parts']);my=sum(x['nominal_mass_kg']*(x['origin'][1]+x['size'][1]/2) for x in chair['parts']); m=chair['nominal_mass_kg']
 for tag,(cx,cy) in [('centered',(.26,.25)),('rear_edge',(.26,.62))]:
  x=(mx+p['mass']*cx)/(m+p['mass']); y=(my+p['mass']*cy)/(m+p['mass'])
  signed=min(x,.52-x,y,.5-y)
  add(p,'FX02 '+tag+' static support margin',signed,0,signed>=0,'shift center or use supported chair; no dynamic balance conclusion')
 # clear door only unlocked and fully open; hypothetical wearing/clothing total 60mm width, overhead shoe+head margin 35mm
 for tag,w in [('body',p['shoulder_width']+.06),('carry_side',p['shoulder_width']+.06+F['FX15']['dimensions_m'][0])]:
  add(p,'FX01 '+tag+' width',w,door['clear_width_m'],w<=door['clear_width_m'],'turn or change carry orientation, use wider route')
 add(p,'FX01 head clearance',p['height']+.035,door['clear_height_m'],p['height']+.035<=door['clear_height_m'],'duck or choose taller opening')
 # 3D reach ball from shoulder (body remains still), shelf handle at front/back and workbench
 for tag,target in [('FX04 high/front',(0,.30,1.45)),('FX04 high/back',(0,.725,1.45)),('FX06 near',(0,.30,.90)),('FX06 far',(0,1.00,.90)),('FX04 lateral',(.32,.30,1.45))]:
  distance=math.dist((0,0,p['shoulder_h']),target)
  add(p,tag+' reach',distance,p['arm_reach'],distance<=p['arm_reach'],'move closer or choose assistance; joint limits not proven')
 add(p,'FX13 grasp aperture',bottle_d+.005,p['hand_aperture'],bottle_d+.005<=p['hand_aperture'],'two-handed alternative or smaller diameter')
 mass=F['FX15']['nominal_mass_kg']+F['FX15']['capacity']['payload_kg']
 add(p,'FX15 full box simple carry',mass,p['carry_limit_kg'],mass<=p['carry_limit_kg'],'split load or cart; grip interface unresolved')
 # landing polygon margins on an artificial 0.28 x 0.30 step, centered foot; vertical lift includes clearance candidate
 add(p,'STEP foot length reserve',p['foot_length']+.02,.28,p['foot_length']+.02<=.28,'larger tread or alternate path')
 add(p,'STEP foot width reserve',p['foot_width']+.02,.30,p['foot_width']+.02<=.30,'wider step')
 add(p,'STEP .16m rise + .03 clearance',.19,p['step_lift_limit_m'],.19<=p['step_lift_limit_m'],'ramp, handrail or assistance')
 angle=math.atan(ramp['slope'])
 for mu in [.02,.10]:
  needed=p['mass']*g*math.sin(angle); available=mu*p['mass']*g*math.cos(angle)
  add(p,'RAMP static mu='+str(mu),needed,available,needed<=available,'less slope/alternate; actual gait, friction and wetness untested')
# structural assertions independently expected boundary outcomes
def outcome(id,case): return next(r['condition_pass'] for r in results if r['body']==id and r['case']==case)
ck('fixed seat .45',abs(seat-.45)<1e-9);ck('fixed underside .7',abs(underside-.7)<1e-9)
ck('wide chair correctly rejected',not outcome('Hwide','FX02 hip clearance'))
ck('small foot placement rejected',not outcome('H1500','FX02 seat height mismatch abs'))
ck('heavy nominal capacity rejected',not outcome('Hwide','FX02 nominal static mass'))
ck('centered support positive',all(outcome(p['id'],'FX02 centered static support margin') for p in profiles))
ck('rear outside support negative',all(not outcome(p['id'],'FX02 rear_edge static support margin') for p in profiles))
ck('normal doorway width positive',outcome('P1800','FX01 body width'))
ck('side carry rejected wide',not outcome('Hwide','FX01 carry_side width'))
ck('same stature and weight different reach',outcome('P1800','FX06 near reach') and not outcome('Hshortreach','FX06 near reach'))
ck('short aperture negative',not outcome('H1500','FX13 grasp aperture'))
ck('long tread foot rejected',not outcome('H1950','STEP foot length reserve'))
ck('low friction negative',all(not outcome(p['id'],'RAMP static mu=0.02') for p in profiles))
ck('high friction positive',all(outcome(p['id'],'RAMP static mu=0.1') for p in profiles))
ck('ramp 0.04 matches source',ramp['rise']==.4 and ramp['slope']==.04)
ck('plan no runtime status',all('design' in x['status'] for x in F.values()))
for name,data in [('profiles.csv',profiles),('contact-results.csv',results)]:
 with open(P/name,'w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=data[0].keys());wr.writeheader();wr.writerows(data)
(P/'source-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(P/'validation.json').write_text(json.dumps({'scope':'analytical synthetic conditions only','checks':tests,'passed':sum(x['passed'] for x in tests),'cases':len(results),'positive_conditions':sum(r['condition_pass'] for r in results),'negative_conditions':sum(not r['condition_pass'] for r in results),'actual_game_pass':False,'actual_body_physics_pass':False},indent=2)+'\n')
print(len(results),sum(r['condition_pass'] for r in results),len(tests))
# W132 draft alternative dining geometry, explicitly separate from W131 validated source.
# Compare formula against final district file in separate integrate.py after freeze.
dining={'status':'district132 communicated candidate; confirm frozen JSON in integrate.py','table_bbox_EX01_xz':[28.90,114.35,30.30,115.15],'table_underside_m':.71,'chairs':[{'side':'west','bbox':[28.35,114.49,28.90,115.01],'outward':[-1,0]},{'side':'east','bbox':[30.30,114.49,30.85,115.01],'outward':[1,0]},{'side':'north','bbox':[29.34,115.15,29.86,115.70],'outward':[0,1]}],'pull_m':.35}
(P/'dining-candidate.json').write_text(json.dumps(dining,indent=2)+'\n')
# Force requirements only, independent hypothetical static 2-hand balanced carry, no body capacity claim
force=[]
for fraction in [0,.5,1.0]:
 mass=F['FX15']['nominal_mass_kg']+fraction*F['FX15']['capacity']['payload_kg']
 for reach in [.15,.30,.45]:
  force.append({'fill_fraction':fraction,'gross_kg':round(mass,6),'weight_N':round(mass*9.81,6),
                'per_hand_vertical_N_if_even':round(mass*9.81/2,6),'lever_m_assumed':reach,
                'per_hand_moment_Nm_if_even':round(mass*9.81/2*reach,6),
                'actual_force_capacity':None,'actual_grip_capacity':None})
with open(P/'carry-force-requirements.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=force[0].keys()); w.writeheader();w.writerows(force)
