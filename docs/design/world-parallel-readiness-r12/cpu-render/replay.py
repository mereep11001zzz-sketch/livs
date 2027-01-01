#!/usr/bin/env python3
"""Fresh independent build & actual R12 native replay, matched profile outputs."""
import argparse,hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--profiles',type=Path,default=R/'PROFILES.json');p.add_argument('--existing-independent-binary',type=Path)
 a=p.parse_args();C=a.contract.resolve();O=a.out.resolve();spec=json.loads(a.profiles.read_text())
 if O.exists():raise SystemExit('out exists')
 lock=json.loads((R/'NATIVE-INPUT-LOCK.json').read_text())
 for x in lock['files']:
  if sha(C/x['path'])!=x['sha256']:raise SystemExit('input changed: '+x['path'])
 O.mkdir(parents=True);E=C/'w142-r12';M=C/'third-party/meshoptimizer';P=C/'third-party/r12-jolt';A=C/'third-party/r12-route';A11=C/'third-party/r11-route';OLD=C/'third-party/r10-ai';J=C/'third-party/jolt'
 assert sha(E/'src/r12_render.hpp')==sha(R/'src/r12_render.hpp')
 def run(cmd,log=None):
  if log:
   with log.open('w') as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f)
  else:subprocess.run(list(map(str,cmd)),check=True)
 if a.existing_independent_binary:
  import shutil;shutil.copy2(a.existing_independent_binary.resolve(),O/'native')
 else:
  run(['g++','-std=c++17','-O3','-I'+str(E/'src'),'-I'+str(E/'prior/engine/src'),'-I'+str(M),'-I'+str(P),'-I'+str(A),'-I'+str(A11),'-I'+str(OLD),E/'src/main.cpp',E/'prior/engine/src/asset.cpp',E/'prior/engine/src/renderer.cpp',*[M/(x+'.cpp') for x in ('allocator','indexgenerator','indexanalyzer','vcacheoptimizer')],P/'liblivs_physics_bridge.a',A/'liblivs_route_r12.a',A11/'liblivs_route.a',OLD/'liblivs_ai.a',J/'libJolt.a','-lcrypto','-pthread','-o',O/'native'])
 matches=[];stats={}
 files=('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','registry.tsv','geometry.json')
 for mode,specs in [('native_replay',spec['native_replay']),('additional_profiles',spec['additional_profiles'])]:
  for q in specs:
   n=q['name'];layout=q['layout'];output=O/n;ref=C/'evidence'/q.get('reference',n)
   run([O/'native','--r12',E/'FX01-original.glb',C/'input'/(layout+'.glb'),C/'input'/(layout+'-fixture.tsv'),C/'input'/(layout+'-r12.txt'),'-',output,*q['args']],O/(n+'.log'))
   m=json.loads((output/'render-stats.json').read_text());stats[n]=m
   if q['args'][0]:
    assert m['validation'] and m['color_diff']==m['depth_diff']==m['native_diff']==0
   for f in files:
    if mode=='additional_profiles' and f=='render-stats.json':continue
    h=sha(ref/f);assert sha(output/f)==h,(n,f)
    matches.append({'case':n,'reference':str(ref.relative_to(C)),'file':f,'sha256':h,'match':True})
   print(n,'exact outputs',len(files)-(mode=='additional_profiles'),flush=True)
 (O/'REPLAY-VERIFICATION.json').write_text(json.dumps({'input_hashes_verified':len(lock['files']),'header_exact':True,'native_binary_sha256':sha(O/'native'),'existing_independent_binary':bool(a.existing_independent_binary),'comparisons':matches,'stats':stats,'timing_excluded_from_hash_match':True},indent=2)+'\n')
 print('exact output matches',len(matches))
if __name__=='__main__':main()
