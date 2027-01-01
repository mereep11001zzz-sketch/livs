#!/usr/bin/env python3
"""Independent replay of the R09 adaptive rank/depth cache; no GPU/network."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for n in ('contract-r08','contract-r09','physics','jolt-lib','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args(); c8=a.contract_r08.resolve();c9=a.contract_r09.resolve();P=a.physics.resolve();jolt=a.jolt_lib.resolve();O=a.out.resolve()
 if O.exists():raise SystemExit('out must not exist')
 lock=json.loads((R/'INPUT-LOCK.json').read_text()); bases={'contract-r08':c8,'contract-r09':c9,'physics':P,'jolt-lib':jolt.parent}
 for group,items in lock['groups'].items():
  for i in items:
   f=bases[group]/i['path']
   if sha(f)!=i['sha256']:raise SystemExit(f'input mismatch {group}/{i["path"]}')
 O.mkdir(parents=True);E=c9/'w142-r09';M=c9/'third-party/meshoptimizer'
 def run(xs):subprocess.run(list(map(str,xs)),check=True)
 run([sys.executable,R/'prepare_views.py',c8,c9,O/'inputs'])
 for f in sorted((R/'inputs').glob('*.tsv')):assert sha(f)==sha(O/'inputs'/f.name)
 run(['g++','-std=c++17','-O3','-DLIVS_R09_NATIVE','-I'+str(E/'src'),'-I'+str(E/'prior/engine/src'),'-I'+str(M),'-I'+str(P),R/'src/dynamic_render.cpp',E/'prior/engine/src/asset.cpp',E/'prior/engine/src/renderer.cpp',*[M/(x+'.cpp') for x in ('allocator','indexgenerator','indexanalyzer','vcacheoptimizer')],P/'build/liblivs_physics_bridge.a',jolt,'-lcrypto','-pthread','-o',O/'native-render'])
 matches=[]
 for tag in ('r08','r09','heldout-render-only'):
  C=c8 if tag=='r08' else c9
  for L in ('A-alt78','B-full-test-room'):
   n=L+'-'+tag+('' if tag=='heldout-render-only' else '-adaptive')
   target=O/n; prior=R/'results'/n
   run([O/'native-render',E/'FX01-original.glb',C/'input'/(L+'.glb'),C/'input'/(L+'-fixture.tsv'),O/'inputs'/(L+'-'+tag+'.tsv'),target,'1','1'])
   for f in ('checks.json','frames.csv','first-baseline.ppm','first-candidate.ppm','last-baseline.ppm','last-candidate.ppm'):
    h=sha(prior/f);assert sha(target/f)==h
    matches.append({'run':n,'path':f,'sha256':h,'match':True})
   if tag!='heldout-render-only':
    for when in ('first','last'):
     h=sha(C/'evidence'/L/('render-'+when+'.ppm'));assert sha(target/(when+'-candidate.ppm'))==h
     matches.append({'run':n,'path':'native-'+when+'.ppm','sha256':h,'match':True})
 (O/'REPLAY-VERIFICATION.json').write_text(json.dumps({'input_lock_verified':sum(len(a) for a in lock['groups'].values()),'prepared_views_match':len(list((R/'inputs').glob('*.tsv'))),'exact_matches':matches,'timing_excluded':True},indent=2)+'\n')
 print('exact comparisons:',len(matches))
if __name__=='__main__':main()
