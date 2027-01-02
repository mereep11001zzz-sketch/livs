#!/usr/bin/env python3
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);q=[]
for line in p.read_text().splitlines():
 d=json.loads(line);r=d.get('route')
 if r and r['decision'] and r['grid_hash']:
  q.append([r['decision_tick'],*r['heading'],r['known'],r['unknown'],r['occluded'],*r['eye'],r['grid_hash']])
out.write_text(''.join('\t'.join(map(str,x))+'\n' for x in q))
print(len(q))
