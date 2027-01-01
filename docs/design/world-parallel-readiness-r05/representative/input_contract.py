import json,hashlib,pathlib,copy,math
D=pathlib.Path(__file__).resolve().parent; P=D.parents[1]/'parallel-r04'
R=json.load(open(P/'representative/ANTHROPOMETRY-RESULTS.json'))
# Measurands, not direct transformations of external anthropometry into internal skeletal centers.
defs=[
 ('hip_knee_ankle_xyz','m','bilateral joint centres with calibration and anatomical marker mapping','bone-centre reference'),
 ('shoulder_elbow_wrist_xyz','m','bilateral joint centres + marker offsets','bone-centre reference'),
 ('finger_joint_centre_xyz','m','all gripping digits, phalangeal centre/axes','hand reference'),
 ('soft_tissue_surface','m','registered thigh/seat, forearm, torso, feet and hands surface','3D scan'),
 ('soft_tissue_compression','N/m','local loading with displacement and uncertainty','contact curve'),
 ('segment_mass','kg','each limb and torso, no double count','segment mass'),
 ('segment_COM_xyz','m','local anatomical frame for each segment','mass distribution'),
 ('segment_inertia_tensor','kg*m2','symmetric positive definite tensor in same frame','inertia estimate'),
 ('joint_ROM','rad','angle bounds by segment-axis and pose','joint range'),
 ('joint_torque_limit','N*m','angle/speed dependent torque envelope and uncertainty','torque reference'),
 ('foot_support_curve','N','left/right synchronized vertical and shear forces, COP','force platform'),
 ('seat_support_curve','N','seat normal/shear/time and contact area','instrumented seat'),
 ('friction_coefficient','1','measured static/dynamic for foot/floor or finger/utensil pairing','material/contact pair'),
 ('utensil_mass_COM','kg,m','mass and centre relative to grip geometry','object reference'),
 ('utensil_grip_surface','m','actual grasp contact locations and surface normals','3D scan'),
 ('digit_normal_force','N','synchronized normal/shear and slip','grip instrumentation'),
 ('motion_timestamp','s','shared monotonic time with calibration, dropped frames and uncertainty','pose/force synchronization'),
 ('furniture_tolerance','m','measured loaded/unloaded seat and floor dimensional envelope','fixture calibration')]
rows=[{'id':i,'unit':u,'measurement_definition':d,'required_source':s,'state':'MISSING','observations':None,'source_id':None,'coordinate_frame':None,'uncertainty_abs':None,'measured_LIVS_subject':False} for i,u,d,s in defs]
# A single exact proxy geometry or NHANES row cannot satisfy any internal input.
relation=[{'source':'NHANES 2021-2023 BMXARML','unit':'cm','meaning':'External upper arm landmark measurement','admissible_for':'population-described external size only','prohibited_conversion':'joint-centre length; elbow axis; grip'},
{'source':'NHANES 2021-2023 BMXLEG','unit':'cm','meaning':'External upper leg seated landmark measurement','admissible_for':'population-described external size only','prohibited_conversion':'hip-centre to knee-centre; segment COM; inertia'},
{'source':'NHANES 2021-2023 BMXARMC','unit':'cm','meaning':'Upper arm circumference','admissible_for':'population-described external size only','prohibited_conversion':'soft-tissue radius/stiffness; muscle force'},
{'source':'NHANES 2021-2023 BMXHT/BMXWT','unit':'cm/kg','meaning':'standing height and total mass','admissible_for':'height/mass external bands and population description','prohibited_conversion':'segment mass/COM; joint centre; support force'}]
def gate(r):
 if r.get('state')!='MEASURED' or not r.get('measured_LIVS_subject'):return 'UNQUALIFIED'
 if any(r.get(k) is None for k in ['observations','source_id','coordinate_frame','uncertainty_abs']):return 'INCOMPLETE'
 u=r['uncertainty_abs']
 if not isinstance(u,(int,float)) or not math.isfinite(u) or u<0:return 'INVALID'
 return 'CANDIDATE_INPUT_ONLY' # source/content/actual physical test separate
checks=[]
for row in rows:
 for name,q,expect in [('missing',row,'UNQUALIFIED'),('external-only',row|{'state':'MEASURED','observations':{'sample':1},'source_id':'NHANES'},'UNQUALIFIED'),('missing_uncertainty',row|{'state':'MEASURED','measured_LIVS_subject':True,'observations':{},'source_id':'fixture','coordinate_frame':'local'},'INCOMPLETE'),('artificial_candidate',row|{'state':'MEASURED','measured_LIVS_subject':True,'observations':{},'source_id':'fixture','coordinate_frame':'local','uncertainty_abs':.001},'CANDIDATE_INPUT_ONLY'),('negative_uncertainty',row|{'state':'MEASURED','measured_LIVS_subject':True,'observations':{},'source_id':'fixture','coordinate_frame':'local','uncertainty_abs':-1},'INVALID')]:
  actual=gate(q);checks.append({'id':row['id'],'case':name,'observed':actual,'expected':expect,'pass':actual==expect})
out={'scope':'measurement-input checklist, no LIVS measured subjects. Synthetic validation checks only.', 'nhanes_matching_rows':R['matched_body_rows'],'nhanes_groups':R['all_groups'],'external_to_internal_mapping':relation,'measurements':rows,'checks':checks,'measured_LIVS_input_count':0,'production_authorization':False}
(D/'MEASUREMENT-CONTRACT.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
