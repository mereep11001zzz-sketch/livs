"""Frozen preregistration evaluation. Distinguish mathematical tests from anatomical/visual gates."""
import pathlib,json,numpy as np,hashlib
P=pathlib.Path(__file__).resolve().parent
reg=json.load(open(P/'registration.json'));assert hashlib.sha256((P/'registration.json').read_bytes()).hexdigest()==(P/'registration.sha256').read_text().split()[0]
out={}
for m in ['A','B','A2','C','D']:
 p=P/f'{m}-results.json'
 if not p.exists():continue
 r=json.load(open(p));s=r['surface_metrics'];sup=r['support'];d=np.load(P/f'candidate-{m}.npz')
 vals={}
 for k,actual,target in [('hip_width',r['sections']['hip']['width_mm'],reg['dimensions']['hip_width_mm']),('hip_depth',r['sections']['hip']['depth_mm'],reg['dimensions']['hip_depth_mm']),('waist_width',r['sections']['waist']['width_mm'],reg['dimensions']['waist_width_mm']),('waist_girth',r['sections']['waist']['perimeter_mm'],reg['dimensions']['waist_girth_mm']),('thigh_width',r['sections']['thigh']['width_mm'],reg['dimensions']['thigh_width_mm']),('thigh_depth',r['sections']['thigh']['depth_mm'],reg['dimensions']['thigh_depth_mm']),('thigh_girth',r['sections']['thigh']['perimeter_mm'],reg['dimensions']['thigh_girth_mm'])]:
  tol=max(8.,target*.05);vals[k]={'actual_mm':actual,'target_A_marginal_mm':target,'tolerance_hypothesis_mm':tol,'within_A_diagnostic_tolerance':abs(actual-target)<=tol if m!='B' else None}
 nbad=sum(x['non2_edges']>0 for x in sup['material'].values());ncomp=sum(x['connected_components_6']!=1 for x in sup['material'].values())
 out[m]={'checks':{'skin_closed':s['non2_edges']==0,'skin_near_degenerate_zero':s['near_degenerate_faces']==0,'skin_angles_over40_zero':s['noncap_over40']==0,'raw_bone_overlap_zero':sup['raw_bone_bone_overlap_cells']==0,'raw_bone_outside_zero':sum(x.get('outside_skin_voxels',0) for k,x in sup['raw'].items() if k.startswith(('PELVIS','FEMUR')))==0,'material_partition_cell_missing_outside_zero':sup['assigned_missing_cells']==0 and sup['assigned_outside_cells']==0,'material_each_closed':nbad==0,'material_each_connected':ncomp==0,'smooth_grid_volume_match':r['smooth_grid_volume_relative_error']<=.002,'rigid_transform_invariance':abs(r['rigid_transform_check']['volume_difference_ml'])<1e-6},'measurement_diagnostic':vals,'material_nonmanifold_classes':nbad,'material_nonconnected_classes':ncomp,'raw_outside_by_component':{k:x.get('outside_skin_voxels',0) for k,x in sup['raw'].items()},'fat_residual_grid_L':sup['material']['FAT_SKIN']['grid_volume_L'],'visual':'FAIL on independent review where performed; no anatomical or pose pass'}
# actual sampled branch topology in sections. Compare candidate-specific planned crotch; not real anatomy.
for file in ['section-results.json','section-extra-results.json','section-D-results.json']:
 if not (P/file).exists():continue
 for m,sec in json.load(open(P/file)).items():
  if m not in out:continue
  target=json.load(open(P/f'{m}-results.json'))['profile']['crotch']
  expected={h:(2 if float(h)<target else 1) for h in sec}
  bad={h:x['components'] for h,x in sec.items() if x['components']!=expected[h]}
  out[m]['checks']['sampled_branch_2_to_1']=not bad;out[m]['branch_exceptions']=bad
(P/'gate-results.json').write_text(json.dumps(out,indent=2)+'\n')
print({m:{k:v for k,v in x['checks'].items()} for m,x in out.items()})
