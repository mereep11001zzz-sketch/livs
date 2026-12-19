"""Re-test every recorded bone triangle against the other two surfaces."""
import sys,json,csv,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scan import joint
def calculate(folder):
 d=dict(np.load(folder/'joints.npz'))
 yield ['frame','stage','angle_deg','view']+[p+k for p in ['HR','HU','UR'] for k in ['_pairs','_signed','_nearest']]
 for row in map(json.loads,(folder/'joint-run.jsonl').read_bytes().splitlines()):
  if row['event']!='frame':continue
  name=row['stage']
  v=d['positions'][row['n']].astype(float)*1000
  t=d[name[0]+'faces']
  ranges=d[name[0]+'ranges']
  groups=[(start,end,t[(start<=t[:,0])&(t[:,0]<end)]-start) for start,end in ranges]
  yield [row['n'],name,round(row['elbow_deg'],4),int(row['bones_view']),*joint(v,groups)]
if __name__=='__main__':
 folder=Path(__file__).resolve().parents[1]/'evidence/joint25'
 dst=Path(sys.argv[-1])
 with dst.open('w',newline='') as f:csv.writer(f).writerows(calculate(folder))
