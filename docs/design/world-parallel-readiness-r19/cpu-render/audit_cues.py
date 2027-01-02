#!/usr/bin/env python3
"""Independent 2D proximity cue recomputation; not a line-of-sight proof or hidden-hold truth."""
import csv,json,sys,math
from collections import defaultdict,deque
from pathlib import Path
C=Path(sys.argv[1]);R=Path(__file__).parent;O=Path(sys.argv[2]);rows=[]
for spec in json.loads((R/'NATIVE-PROFILES.json').read_text()):
 d=C/'evidence'/spec['name'];cmd=C/'input'/spec['commands'];pending=defaultdict(deque)
 for line in cmd.read_text().splitlines():
  t=line.split()
  if len(t)>=9 and t[0]=='auth' and t[6]=='O':
   pending[(int(t[5]),int(t[7]))].append(int(t[8]))
 for line in (d/'trace.jsonl').read_text().splitlines():
  x=json.loads(line)
  if x['action']!='O':continue
  tick=x['tick'];actor=x['actor'];assert x['rc']==0 and pending[tick,actor]
  obj=pending[tick,actor].popleft();i=2 if actor==1 else 5;j=5 if actor==1 else 2;k=3 if obj==101 else 4
  poses=[b['pose'] for b in x['bodies']]
  def dist(i,j):return math.hypot(poses[i][0]-poses[j][0],poses[i][2]-poses[j][2])
  own=dist(i,k);other=dist(j,k);exp=[int(own<=1200),int(own<=1200 and other<=600)]
  assert x['cues']==exp and not x['advanced'],(spec['name'],tick,actor,obj,x['cues'],exp)
  rows.append(dict(profile=spec['name'],tick=tick,actor=actor,object=obj,own_mm=own,other_mm=other,cue=x['cues']))
O.write_text(json.dumps({'scope':'distance-only cue, not LOS or possession','checks':len(rows),'visible':sum(x['cue'][0] for x in rows),'visible_other_near':sum(x['cue'][1] for x in rows),'hidden':sum(not x['cue'][0] for x in rows),'rows':rows},indent=2)+'\n')
