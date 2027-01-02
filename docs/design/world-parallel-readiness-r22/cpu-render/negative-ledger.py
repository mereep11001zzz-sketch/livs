import pathlib,sys,tempfile,subprocess,json,csv,os
bench,contract,out=map(pathlib.Path,sys.argv[1:])
source=contract/'evidence/heldout-blocked22/render-ledger.tsv'
fixture=contract/'evidence/heldout-blocked22/fixture.txt'
data=list(csv.reader(source.open(),delimiter='\t'))
mods=[('height_nan','state1','nan'),('COM_outside','state34','2'),('negative_cap','cmd5','-1'),('negative_reaction','state5','-1'),('fraction_outside','state13','2'),('clock_discontinuity','world_q','999'),('physical_tick_mismatch','state0','-1'),('reversed_support','state36','1'),('hand_nan','state18','nan')]
result=[]
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp)
 for name,field,value in mods:
  rows=[r.copy() for r in data[:3]];rows[-1][rows[0].index(field)]=value
  p=t/(name+'.tsv')
  with p.open('w') as f:csv.writer(f,delimiter='\t',lineterminator='\n').writerows(rows)
  r=subprocess.run([str(bench),str(p),str(t/'out'),str(fixture)],capture_output=True,text=True,env={**os.environ,'R22_NO_PPM':'1'})
  result.append({'case':name,'rejected':r.returncode!=0,'rc':r.returncode,'stderr':r.stderr.strip()})
 p=t/'reversed-rect.txt';p.write_text('R 200 200 -200 -200\n')
 r=subprocess.run([str(bench),str(source),str(t/'out'),str(p)],capture_output=True,text=True,env={**os.environ,'R22_NO_PPM':'1'})
 result.append({'case':'reversed_obstacle','rejected':r.returncode!=0,'rc':r.returncode,'stderr':r.stderr.strip()})
out.write_text(json.dumps(result,indent=2)+'\n')
assert all(r['rejected'] for r in result),result
