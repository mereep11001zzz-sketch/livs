import pathlib,sys,tempfile,subprocess,json,csv,os
bench,contract,out=map(pathlib.Path,sys.argv[1:])
source=contract/'evidence/protect26/render-ledger.tsv'
fixture=contract/'evidence/protect26/fixture.txt'
data=list(csv.reader(source.open(),delimiter='\t'))
mods=[('height_nan','state1','nan'),('COM_outside','state34','2'),('negative_cap','cmd5','-1'),('negative_reaction','state5','-1'),('fraction_outside','state13','2'),('clock_discontinuity','world_q','999'),('physical_tick_mismatch','state0','-1'),("reversed_support","state36","2"),('hand_nan','state18','nan'),('invalid_length','state40','0'),('invalid_half_width','state41','-1'),('negative_weight','state42','-1'),('negative_leg','state45','-1'),('negative_bumper','state46','-1'),('negative_hand_force','state47','-1'),('shoulder_z_nan','state52','nan'),('negative_shoulder_height','state43','-3'),('beam_x_nan','state64','nan'),('beam_z_nan','state65','nan'),('beam_x_outside','state64','200'),('hand_force_nan','state68','nan'),('ground_force_nan','state74','nan'),('environment_force_nan','state76','nan'),('invalid_mode','state92','4'),('fractional_mode','state92','1.5'),('active_fraction','state93','1.1'),('contact_fraction','state100','-1'),('protect_fraction','state104','1.5'),('negative_onset_speed','state108','-1'),('fractional_onset_count','state110','1.5'),('negative_hand_impulse','state112','-1'),('nonfinite_hand_work','state114','nan'),('negative_dissipation','state116','-1'),('negative_compression','state118','-1'),('negative_peak','state120','-1'),('negative_bench_impulse','state122','-1'),('closing_nan','state126','nan'),('negative_total_bench_peak','state128','-1'),('negative_bench_onset','state129','-1'),('fractional_bench_count','state131','1.5'),('negative_bench_end_sum','state135','-1')]
result=[]
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp)
 for name,field,value in mods:
  rows=[r.copy() for r in data[:3]];rows[-1][rows[0].index(field)]=value
  p=t/(name+'.tsv')
  with p.open('w') as f:csv.writer(f,delimiter='\t',lineterminator='\n').writerows(rows)
  r=subprocess.run([str(bench),str(p),str(t/'out'),str(fixture)],capture_output=True,text=True,env={**os.environ,'R26_NO_PPM':'1'})
  result.append({'case':name,'rejected':r.returncode!=0,'rc':r.returncode,'stderr':r.stderr.strip()})
 p=t/'reversed-rect.txt';p.write_text('R 200 200 -200 -200\n')
 r=subprocess.run([str(bench),str(source),str(t/'out'),str(p)],capture_output=True,text=True,env={**os.environ,'R26_NO_PPM':'1'})
 result.append({'case':'reversed_obstacle','rejected':r.returncode!=0,'rc':r.returncode,'stderr':r.stderr.strip()})
out.write_text(json.dumps(result,indent=2)+'\n')
assert all(r['rejected'] for r in result),result
