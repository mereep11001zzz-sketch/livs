#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,sys,os
C=Path(sys.argv[1]).resolve();R=Path(__file__).parent;P=[C/'build26.sh']
for d in ('w142-r26/src','w142-r26/prior/engine/src','third-party/meshoptimizer','third-party/r26-route','third-party/r26-support','third-party/r25-route','third-party/r25-support','third-party/r24-route','third-party/r24-support','third-party/r23-route','third-party/r23-support','third-party/r22-route','third-party/r22-support','third-party/r21-route','third-party/r21-support','third-party/r20-route','third-party/r19-route','third-party/r19-jolt','third-party/r18-route','third-party/r17-route','third-party/r16-route','third-party/r15-route','third-party/r14-route','third-party/r13-route','third-party/r12-route','third-party/r11-route','third-party/r10-ai','third-party/jolt'):
 P.extend(p for p in (C/d).rglob('*') if p.is_file())
for x in json.load(open(R/'NATIVE-PROFILES.json')):
 P.extend([C/'input'/x['fixture'],C/'input'/x['commands']]);d=C/'evidence'/x['name']
 for f in ('state.txt','state.txt.sha256','physical.bin','sync.bin','grasp.bin','safety.bin','contact.bin','fixture.txt','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','render-stats.json','task-stats.json'):P.append(d/f)
 P.extend(d.glob('plan-*.json'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
(R/'NATIVE-INPUT-LOCK.json').write_text(json.dumps({'scope':'R26 native inputs and deterministic reference outputs','files':[{'path':os.path.relpath(p,C),'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(set(P))]},indent=2)+'\n')
print(len(set(P)))
