import json,time
from moving_column import simulate as old
from moving_column_fast import simulate as new
rows=[]
for fn,label in [(old,'original'),(new,'sparse_trace')]:
 fn('mixed_seeded',4,12,2.5,1,duration=2.5,cohorts=4)
 st=time.monotonic()
 # Enough time for trace particles to propagate; identical case and clock.
 r,*_=fn('mixed_seeded',20,48,2.5,1,duration=180.,cohorts=4)
 r['wall_seconds']=time.monotonic()-st;r['variant']=label;rows.append(r);print(label,r['wall_seconds'],r['ground_total'],r['ledger'][7],r['completed'],r['machine_trace_number'],flush=True)
json.dump(rows,open('performance-control.json','w'),indent=2)
