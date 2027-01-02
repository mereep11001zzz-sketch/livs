#!/usr/bin/env python3
"""R16 repeated native same-state bounded unique vs duplicate restore."""
import argparse,json,hashlib,subprocess,statistics
from pathlib import Path
from summarize_budget import profile
p=argparse.ArgumentParser();p.add_argument('contract',type=Path);p.add_argument('native',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
C=a.contract.resolve();B=a.native.resolve();O=a.out.resolve();O.mkdir(parents=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[];profiles={};E=C/'w142-r16';I=C/'input'
for mode,cam in [('fixed',0),('switch',1)]:
 for rep in range(3):
  for unique in ((1,0) if rep%2==0 else (0,1)):
   n=f'{mode}-{rep}-'+('unique' if unique else 'duplicate');d=O/n;ref=C/'evidence'/f'perf-auto-{mode}'
   cmd=[B,'--r16',E/'FX01-original.glb',I/'A-alt78.glb',I/'A-alt78-fixture.tsv',I/'A-main-r16.txt','-',d,0,1,1,cam,1,0,unique]
   with (O/(n+'.log')).open('w') as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,check=True)
   for k in ('trace.jsonl','render-ledger.tsv','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','task-stats.json','registry.tsv','geometry.json','render-first.ppm','render-last.ppm'):
    h=sha(ref/k);assert sha(d/k)==h,(n,k);checks.append({'profile':n,'file':k,'sha256':h})
   profiles[n]=profile(d);print(n,'exact',flush=True)
summary={}
for mode in ('fixed','switch'):
 for name in ('unique','duplicate'):
  rows=[profiles[f'{mode}-{i}-{name}'] for i in range(3)]
  summary[mode+'-'+name]={
   'cpu_total_mean_ms_median':statistics.median(q['cpu']['total_ms']['mean'] for q in rows),
   'cpu_render_mean_ms_median':statistics.median(q['cpu']['render_mean_ms_per_timed_frame'] for q in rows),
   'cpu_observation_mean_ms_median':statistics.median(q['cpu']['stages_ms']['occupancy']['mean'] for q in rows),
   'cpu_route_mean_ms_median':statistics.median(q['cpu']['stages_ms']['route']['mean'] for q in rows),
   'wall_p95_ms_each':[q['wall']['total_ms']['p95'] for q in rows],
   'wall_p95_ms_median':statistics.median(q['wall']['total_ms']['p95'] for q in rows)
  }
(O/'PAIRED-VERIFICATION.json').write_text(json.dumps({'native_sha256':sha(B),'profiles':profiles,'checks':checks,'summary':summary,'scope':'three alternating pairs per condition, shared host; no product FPS'},indent=2)+'\n')
