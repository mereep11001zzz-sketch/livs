#!/usr/bin/env python3
from pathlib import Path
import csv,sys,json,subprocess
P=Path(sys.argv[1]);O=Path(sys.argv[2]);exe=Path(sys.argv[3]);O.mkdir(exist_ok=True)
rows=list(csv.DictReader(P.open(),delimiter='\t'));fields=list(rows[0]);tests=[('nonfinite_z','z_m','nan',0),('invalid_support_x','x_left_m','1.2',0),('negative_capacity','cap_left_N','-1',0),('negative_reaction','avg_left_N','-1',1),('invalid_fraction','fraction_left','1.5',1),('clock_jump','world_q',str(int(rows[1]['world_q'])+1),1),('physical_tick_mismatch','physical_tick','99',1),('support_order','x_left_m','1',1)]
result=[]
for name,col,val,index in tests:
 a=[dict(x)for x in rows];a[index][col]=val;p=O/(name+'.tsv')
 with p.open('w') as f:w=csv.DictWriter(f,fields,delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(a)
 run=subprocess.run([str(exe),str(p),str(O/(name+'-out'))],capture_output=True,text=True)
 assert run.returncode!=0,name;result.append({'control':name,'rc':run.returncode,'stderr':run.stderr.strip()})
(O/'negative-ledger.json').write_text(json.dumps(result,indent=2)+'\n')
