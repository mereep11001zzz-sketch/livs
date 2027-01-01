#!/usr/bin/env python3
"""Fresh independent build & actual R11 native replay, matched profile outputs."""
import argparse,hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--profiles',type=Path,default=R/'PROFILES.json')
 a=p.parse_args();C=a.contract.resolve();O=a.out.resolve();spec=json.loads(a.profiles.read_text())
 if O.exists():raise SystemExit('out exists')
 lock=json.loads((R/'NATIVE-INPUT-LOCK.json').read_text())
 for x in lock['files']:
  if sha(C/x['path'])!=x['sha256']:raise SystemExit('input changed: '+x['path'])
 O.mkdir(parents=True);E=C/'w142-r11';M=C/'third-party/meshoptimizer';P=C/'third-party/r11-jolt';A=C/'third-party/r11-route';OLD=C/'third-party/r10-ai';J=C/'third-party/jolt'
 assert sha(E/'src/r11_render.hpp')==sha(R/'src/r11_render_candidate.hpp')
 def run(cmd,log=None):
  if log:
   with log.open('w') as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f)
  else:subprocess.run(list(map(str,cmd)),check=True)
 run(['g++','-std=c++17','-O3','-I'+str(E/'src'),'-I'+str(E/'prior/engine/src'),'-I'+str(M),'-I'+str(P),'-I'+str(A),'-I'+str(OLD),E/'src/main.cpp',E/'prior/engine/src/asset.cpp',E/'prior/engine/src/renderer.cpp',*[M/(x+'.cpp') for x in ('allocator','indexgenerator','indexanalyzer','vcacheoptimizer')],P/'liblivs_physics_bridge.a',A/'liblivs_route.a',OLD/'liblivs_ai.a',J/'libJolt.a','-lcrypto','-pthread','-o',O/'native'])
 matches=[];stats={}
 files=('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics10.bin','physics11.bin','route.bin','registry.tsv','geometry.json')
 for mode,specs in [('native_replay',spec['native_replay']),('additional_validation',spec['additional_validation'])]:
  for q in specs:
   n=q['name'];layout=q['layout'];output=O/n;ref=C/'evidence'/q.get('reference',n)
   run([O/'native','--r11',E/'FX01-original.glb',C/'input'/(layout+'.glb'),C/'input'/(layout+'-fixture.tsv'),C/'input'/(layout+'-r11.txt'),'-',output,*q['args']],O/(n+'.log'))
   m=json.loads((output/'render-stats.json').read_text());stats[n]=m
   if q['args'][0]:
    assert m['validation'] and m['color_diff']==m['depth_diff']==m['native_diff']==0
   for f in files:
    if mode=='additional_validation' and f=='render-stats.json':continue
    h=sha(ref/f);assert sha(output/f)==h,(n,f)
    matches.append({'case':n,'reference':str(ref.relative_to(C)),'file':f,'sha256':h,'match':True})
   print(n,'exact outputs',len(files)-(mode=='additional_validation'),flush=True)
 (O/'REPLAY-VERIFICATION.json').write_text(json.dumps({'input_hashes_verified':len(lock['files']),'header_exact':True,'comparisons':matches,'stats':stats,'timing_excluded_from_hash_match':True},indent=2)+'\n')
 print('exact output matches',len(matches))
if __name__=='__main__':main()
