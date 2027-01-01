#!/usr/bin/env python3
"""Replay actual R10 committed scene and compare renderer evidence, entirely CPU."""
import argparse,hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for n in ('contract','physics','ai','jolt-lib','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();C=a.contract.resolve();P=a.physics.resolve();A=a.ai.resolve();J=a.jolt_lib.resolve();O=a.out.resolve()
 if O.exists():raise SystemExit('out exists')
 bases={'contract':C,'physics':P,'ai':A,'jolt':J.parent}
 lock=json.loads((R/'INPUT-LOCK.json').read_text());n=0
 for group,items in lock['groups'].items():
  for i in items:
   if sha(bases[group]/i['path'])!=i['sha256']:raise SystemExit(f"input mismatch {group}/{i['path']}")
   n+=1
 O.mkdir(parents=True);E=C/'w142-r10';M=C/'third-party/meshoptimizer'
 assert sha(E/'src/r10_render.hpp')==sha(R/'src/r10_render.hpp')
 def run(args):subprocess.run(list(map(str,args)),check=True)
 common=['g++','-std=c++17','-O3','-I'+str(E/'src'),'-I'+str(E/'prior/engine/src'),'-I'+str(M),'-I'+str(P),'-I'+str(A),'-I'+str(R/'src')]
 link=[E/'prior/engine/src/asset.cpp',E/'prior/engine/src/renderer.cpp',*[M/(x+'.cpp') for x in ('allocator','indexgenerator','indexanalyzer','vcacheoptimizer')],P/'build/liblivs_physics_bridge.a',J,A/'liblivs_ai.a','-lcrypto','-pthread']
 run([*common,E/'src/main.cpp',*link,'-o',O/'native'])
 run([*common,R/'src/policy_bench.cpp',*link,'-o',O/'policy'])
 run([*common,R/'src/policy_bench_v3.cpp',*link,'-o',O/'policy-v3'])
 compared=[]
 for case,layout,mode in [('A-alt78','A-alt78','1'),('A-fixed','A-alt78','0'),('B-full-test-room','B-full-test-room','1')]:
  out=O/case
  run([O/'native','--r10',E/'FX01-original.glb',C/'input'/(layout+'.glb'),C/'input'/(layout+'-fixture.tsv'),C/'input'/(layout+'-r10.txt'),'-',out,mode])
  for f in ('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics.bin','ai.bin','registry.tsv','geometry.json'):
   h=sha(C/'evidence'/case/f);assert sha(out/f)==h
   compared.append({'case':case,'file':f,'sha256':h,'match':True})
 for suffix in ('policy','policy-v3'):
  for layout in ('A-alt78','B-full-test-room'):
   out=O/(layout+'-'+suffix)
   run([O/suffix,E/'FX01-original.glb',C/'input'/(layout+'.glb'),C/'input'/(layout+'-fixture.tsv'),O/layout/'render-ledger.tsv',out])
   f=out/'checks.json';h=sha(R/'results'/(layout+'-'+suffix)/'checks.json');assert sha(f)==h
   compared.append({'case':layout+'-'+suffix,'file':'checks.json','sha256':h,'match':True})
 (O/'receipt.json').write_text(json.dumps({'input_count':n,'live_header_exact':True,'exact_checks':compared,'timing_not_hashed':True},indent=2)+'\n')
 print('exact output checks',len(compared))
if __name__=='__main__':main()
