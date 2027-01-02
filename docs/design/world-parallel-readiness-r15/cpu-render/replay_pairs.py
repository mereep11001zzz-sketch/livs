#!/usr/bin/env python3
"""Repeated actual native pair comparisons; alternate order, retain all timings."""
import argparse,json,hashlib,subprocess,statistics,sys
from pathlib import Path
from summarize_budget import profile
p=argparse.ArgumentParser();p.add_argument('contract',type=Path);p.add_argument('native',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
C=a.contract.resolve();B=a.native.resolve();O=a.out.resolve();O.mkdir(parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[];profiles={};E=C/'w142-r15';I=C/'input'
def run(n,commands,ref,mode,obs,cam=0,renderer=1,cadence=1):
 d=O/n;cmd=[B,'--r15',E/'FX01-original.glb',I/'A-alt78.glb',I/'A-alt78-fixture.tsv',I/commands,'-',d,0,cadence,1,cam,renderer,mode,obs]
 with (O/(n+'.log')).open('w') as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,check=True)
 for k in ('trace.jsonl','render-ledger.tsv','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','task-stats.json','registry.tsv','geometry.json'):
  h=sha(ref/k);assert sha(d/k)==h,(n,k);checks.append({'profile':n,'file':k,'sha256':h})
 for k in ('render-first.ppm','render-last.ppm'):
  h=sha(ref/k);assert sha(d/k)==h,(n,k);checks.append({'profile':n,'file':k,'sha256':h})
 profiles[n]=profile(d);print(n,'exact',flush=True)
ref=C/'evidence/A-main'
for rep in range(3):
 order=(1,0) if rep%2==0 else (0,1)
 for obs in order:run(f'obs-{rep}-'+('new' if obs else 'old'),'A-main-r15.txt',ref,0,obs)
for rep in range(3):
 order=(1,2) if rep%2==0 else (2,1)
 for renderer in order:
  run(f'continuous-{rep}-'+('auto' if renderer==1 else 'direct'),'A-main-r15.txt',C/'evidence'/('perf-auto-continuous' if renderer==1 else 'perf-direct-continuous'),0,1,cam=2,renderer=renderer)
run('continuous-two','A-main-r15.txt',C/'evidence/validate-continuous-two',0,1,cam=2,cadence=2)
run('static-auto','A-static-r15.txt',C/'evidence/A-static',1,1)
run('static-full','A-static-r15.txt',C/'evidence/A-static',1,1,renderer=0)
summary={}
for group in ('obs','continuous'):
 for name in (('new','old') if group=='obs' else ('auto','direct')):
  rows=[profiles[f'{group}-{i}-{name}'] for i in range(3)]
  summary[group+'-'+name]={
   'cpu_total_mean_ms_median':statistics.median(q['cpu']['total_ms']['mean'] for q in rows),
   'cpu_render_mean_ms_median':statistics.median(q['cpu']['render_mean_ms_per_timed_frame'] for q in rows),
   'cpu_observation_mean_ms_median':statistics.median(q['cpu']['stages_ms']['occupancy']['mean'] for q in rows),
   'cpu_route_mean_ms_median':statistics.median(q['cpu']['stages_ms']['route']['mean'] for q in rows),
   'wall_p95_ms_each':[q['wall']['total_ms']['p95'] for q in rows],
   'wall_p95_ms_median':statistics.median(q['wall']['total_ms']['p95'] for q in rows)
  }
(O/'PAIRED-VERIFICATION.json').write_text(json.dumps({'native_sha256':sha(B),'profiles':profiles,'checks':checks,'summary':summary,'scope':'three alternating pairs per condition, shared host; no product FPS'},indent=2)+'\n')
