#!/usr/bin/env python3
"""Independent actual R17 year-close restore and pure rerender with viewer offset."""
import argparse,hashlib,json,subprocess,csv
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('contract',type=Path);p.add_argument('native',type=Path);p.add_argument('out',type=Path);p.add_argument('independent_final',type=Path);a=p.parse_args()
C=a.contract.resolve();B=a.native.resolve();O=a.out.resolve();O.mkdir(exist_ok=True);F=a.independent_final.resolve();E=C/'w142-r17';I=C/'input';A=C/'evidence/r17-audit';checks=[];pins=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(name,state='-',viewer=-180,cadence=0):
 cmd=A/(name+'.cmd');d=O/name;ref=A/name
 args=[B,'--r17',E/'FX01-original.glb',I/'A-alt78.glb',I/'A-alt78-fixture.tsv',cmd,state,d,0,cadence,1,0,1,0,2,0,viewer,1]
 with (O/(name+'.log')).open('w') as f:subprocess.run(list(map(str,args)),check=True,stdout=f,stderr=subprocess.STDOUT)
 pins.append({'path':str(cmd.relative_to(C)),'sha256':sha(cmd)})
 for k in ('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','task-stats.json','registry.tsv','geometry.json'):
  h=sha(ref/k);assert sha(d/k)==h,(name,k);checks.append({'profile':name,'file':k,'sha256':h})
 print(name,'exact',flush=True);return d
for t in (349,350,351):
 n=f'A-finish-cut{t}';first=run(n+'-first');last=run(n+'-resume',first/'state.txt')
 h=sha(first/'render-last.ppm');assert sha(last/'render-first.ppm')==h
 checks.append({'profile':n,'file':'restart-boundary-render','sha256':h})
d=run('rerender-final-viewer-venue',F/'state.txt',viewer=120,cadence=2)
for k in ('state.txt','physics10.bin','physics12.bin','route.bin','render-last.ppm'):
 h=sha(F/k);assert sha(d/k)==h;checks.append({'profile':'rerender-vs-independent-final','file':k,'sha256':h})
L=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));orig=list(csv.DictReader((F/'render-ledger.tsv').open(),delimiter='\t'))[-1]
assert len(L)==1 and not (d/'trace.jsonl').read_bytes() and L[0]['world_q']==orig['world_q'] and L[0]['tick']==orig['tick'] and L[0]['viewer_offset_minutes']=='120' and L[0]['viewer_civil']==L[0]['venue_civil']
(O/'CUT-VERIFICATION.json').write_text(json.dumps({'binary_sha256':sha(B),'checks':checks,'commands':pins,'rerender_world_q':L[0]['world_q'],'rerender_tick':L[0]['tick'],'rerender_viewer_civil':L[0]['viewer_civil'],'rerender_no_advance':True},indent=2)+'\n')
