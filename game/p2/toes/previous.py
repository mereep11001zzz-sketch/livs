"""P2.36 Win64. Compare heel clearance and forefoot height before toe-off."""
import json,csv,sys
from pathlib import Path
def baseline(root,out):
 events=list(map(json.loads,(root/'foot-run.jsonl').read_bytes().splitlines()))
 frames={e['n']:e for e in events if e['event']=='frame'}
 with out.open('w',newline='')as f:
  rows=csv.writer(f)
  rows.writerow(['frame','sex','side','lod','phase','support','heel','forefoot'])
  for r in csv.DictReader((root/'live.csv').open()):
   n=int(r['frame'])
   step=frames[n]['step']
   if not r['stage'].endswith('-walk') or step['state']!=2:continue
   if (step['side']==1)!=(r['side']=='L'):continue
   rows.writerow([n,r['sex'],r['side'],r['lod'],round(step['phase'],4),r['support'],r['heel'],r['ball']])
if __name__=='__main__':baseline(*map(Path,sys.argv[-2:]))
