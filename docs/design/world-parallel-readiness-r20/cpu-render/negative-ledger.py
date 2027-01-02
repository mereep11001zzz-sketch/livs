#!/usr/bin/env python3
"""Reject malformed geometry identity/pose/time rather than silently render."""
from pathlib import Path
import csv,json,subprocess,sys
C=Path(sys.argv[1]); O=Path(sys.argv[2]); name=sys.argv[3]; exe=O/'bench'
p=C/'evidence'/name/'render-ledger.tsv'; lines=list(csv.DictReader(p.open(),delimiter='\t'));fields=list(lines[0]); layout=lines[0]['layout']
tests=[('Ren_alias_Aya','body5_id',lines[0]['body2_id'],0),('Ren_bad_flag','same_entity_peer','0',0),('A_swap_B','body3_id',lines[0]['body4_id'],0),('B_alias_A','body4_id',lines[0]['body3_id'],0),('B_zero_rotation','body4_qw','0',0),('B_nonfinite','body4_x_mm','nan',0),('clock_discontinuity','world_q',str(int(lines[1]['world_q'])+1),1)]
result=[]
for n,col,val,index in tests:
 altered=[dict(x) for x in lines];altered[index][col]=val
 f=O/(n+'.tsv')
 with f.open('w') as fp:w=csv.DictWriter(fp,fields,delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(altered)
 run=subprocess.run([str(exe),str(C/'w142-r20/FX01-original.glb'),str(C/'input'/(layout+'.glb')),str(C/'input'/(layout+'-fixture.tsv')),str(f),str(O/('failed-'+n)),'1'],capture_output=True,text=True)
 assert run.returncode!=0,(n,run.stdout,run.stderr)
 result.append({'control':n,'returncode':run.returncode,'stderr':run.stderr.strip()})
(O/'negative-ledger.json').write_text(json.dumps(result,indent=2)+'\n')
