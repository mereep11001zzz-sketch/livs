#!/usr/bin/env python3
"""Independent repeat: recovered R07 and OSS lock directories, no network/GPU."""
import argparse, hashlib, json, pathlib, subprocess, csv, statistics, platform, shutil
P = pathlib.Path
ROOT=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):subprocess.run(list(map(str,args)),check=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--contract',type=P,required=True)
 p.add_argument('--meshoptimizer',type=P,required=True);p.add_argument('--out',type=P,required=True)
 a=p.parse_args(); C=a.contract.resolve();M=a.meshoptimizer.resolve();O=a.out.resolve()
 if O.exists():raise SystemExit("output must not exist")
 lock=json.loads((ROOT/'INPUT-LOCK.json').read_text())
 for group, base in [('contract',C),('meshoptimizer',M)]:
  for item in lock[group]:
   if sha(base/item['path'])!=item['sha256']:raise SystemExit(f"input mismatch {group}/{item['path']}")
 O.mkdir(parents=True)
 comp=shutil.which('g++')
 c=C/'w142-candidate'
 build=[comp,'-std=c++17','-O3','-Wno-unused-result','-I'+str(c/'src'),'-I'+str(c/'prior/engine/src'),'-I'+str(M/'src'),ROOT/'src/cpu_render.cpp',c/'prior/engine/src/asset.cpp',c/'prior/engine/src/renderer.cpp',M/'src/allocator.cpp',M/'src/vfetchoptimizer.cpp',M/'src/indexanalyzer.cpp','-lcrypto','-o',O/'cpu_render']
 subprocess.run(list(map(str,build)),check=True)
 all_metrics=[]
 for layout in ['A-alt78','B-full-test-room']:
  ev=C/'evidence'/f'{layout}-walk'
  path=O/f'{layout}-walk.tsv'
  rows=[json.loads(i)['player'] for i in (ev/'trace.jsonl').read_text().splitlines()]
  path.write_text(''.join(f'{x}\t{z}\n' for x,z in rows))
  assert path.read_bytes()==(ROOT/'inputs'/path.name).read_bytes()
  d=O/layout
  run([O/'cpu_render',C/'input'/f'{layout}.glb',C/'input'/f'{layout}-fixture.tsv',path,d])
  metrics=json.loads((d/'metrics.json').read_text())
  assert metrics['pixel_diff']==metrics['depth_diff']==metrics['reference_depth_path_pixel_diff']==metrics['zoom_diff']==0
  assert metrics['stale_zoom_rejected'] and metrics['stale_identity_rejected']==3 and metrics['changed_material_pixels']>0
  receipt={}
  for when in ['first','last']:
   native=d/f'{when}-native.ppm';candidate=d/f'{when}-cached.ppm';prior=ev/f'render-{when}.ppm'
   assert sha(native)==sha(candidate)==sha(prior)
   receipt[when]=sha(native)
  timing=list(csv.DictReader((d/'benchmark.csv').open()))
  perf={}
  for v in ['native','cache']:
   subset=[r for r in timing if r['variant']==v]
   assert len(subset)==7
   perf[v]={k:statistics.median(float(r[k]) for r in subset) for k in ['cpu_ms_per_frame','wall_ms_per_frame']}
  all_metrics.append({'layout':layout,'invariants':{k:v for k,v in metrics.items() if k not in ['remap_ms','cache_setup_ms']},
     'setup_timing_ms':{k:metrics[k] for k in ['remap_ms','cache_setup_ms']},'timing_median':perf,
     'cpu_speedup':perf['native']['cpu_ms_per_frame']/perf['cache']['cpu_ms_per_frame'],
     'frames_csv_sha256':sha(d/'frames.csv'),'prior_ppm_match':receipt})
 (O/'summary.json').write_text(json.dumps({'candidate':'static geometry color/depth cache + triangle-stable vertex fetch remap',
  'platform':platform.platform(),'compiler':subprocess.check_output([comp,'--version'],text=True).splitlines()[0],
  'external_compute':False,'gpu_used':False,'results':all_metrics},indent=2)+'\n')
 print(O/'summary.json')
if __name__=='__main__':main()
