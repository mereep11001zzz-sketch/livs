#!/usr/bin/env python3
"""Audit actual R16 native profile evidence; no state mutation."""
import argparse,json,hashlib,shutil
from pathlib import Path
from summarize_budget import profile
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('contract',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 C=a.contract;E=C/'evidence';O=a.out;O.mkdir(parents=True,exist_ok=True)
 H=Path(__file__).parent/'src/r16_render.hpp';assert sha(H)==sha(C/'w142-r16/src/r16_render.hpp')
 profiles={};checks=[];groups={};clock_checks=[];raw=O/'actual-native-timing';raw.mkdir(exist_ok=True)
 for d in sorted(E.iterdir()):
  if not d.is_dir() or not (d/'timing.csv').is_file() or not (d/'render-stats.json').is_file():continue
  if d.name.startswith('initial'):continue
  n=d.name;m=profile(d);profiles[n]=m
  q=m['metadata'];validation=q.get('validation',False)
  import csv
  ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));traces=[json.loads(line) for line in (d/'trace.jsonl').read_text().splitlines()]
  origin=86400*185-1850;day=86400*185
  # Exact clock per tick and one visual entity: old int position is projection, not second body.
  for row in ledger:
   t=int(row['tick']);w=int(row['world_q'])
   assert w==origin+24*t and row['same_entity_player']=='1' and row['body2_id']==row['player_id'],(n,t)
   # C++ round halves away from zero.
   import math
   def rnd(x):return int(math.copysign(math.floor(abs(float(x))+.5),float(x)))
   assert int(row['player_x_mm'])==rnd(row['body2_x_mm']) and int(row['player_z_mm'])==rnd(row['body2_z_mm']),(n,t)
  for row in traces:
   t=int(row['tick']);cl=row['clock'];assert cl[1]==t and cl[2]==origin+24*t and cl[3]==origin and row['same_entity_player'] and row['physical_player_id']==row['bodies'][2]['id'],(n,t)
  clock_checks.append({'profile':n,'ledger_rows':len(ledger),'trace_rows':len(traces),'first_q':int(ledger[0]['world_q']),'last_q':int(ledger[-1]['world_q']),'midnight_crossed':int(ledger[0]['world_q'])<day<=int(ledger[-1]['world_q']),'pass':True})
  if validation:
   for key in ('color_diff','depth_diff','native_diff'):
    checks.append({'profile':n,'check':key,'value':q[key],'pass':q[key]==0})
  shutil.copy2(d/'timing.csv',raw/(n+'.csv'));shutil.copy2(d/'render-stats.json',raw/(n+'.json'))
  # Use registry and actual command/ledger trace to group equivalent scenarios.
  groups.setdefault(sha(d/'registry.tsv'),[]).append(d)
 matched=[]
 for ds in groups.values():
  candidates=[d for d in ds if (d/'trace.jsonl').is_file() and (d/'state.txt').is_file()]
  # A profile variants have same trace, but preserve distinct commands/resume.
  byTrace={}
  for d in candidates:byTrace.setdefault(sha(d/'trace.jsonl'),[]).append(d)
  for group in byTrace.values():
   r=group[0]
   for d in group[1:]:
    for f in ('state.txt','state.txt.sha256','physics10.bin','physics12.bin','physics13.bin','route.bin','task-stats.json','render-ledger.tsv','trace.jsonl','registry.tsv','geometry.json'):
     if (r/f).is_file() and (d/f).is_file():
      h=sha(r/f);matched.append({'reference':r.name,'profile':d.name,'file':f,'sha256':h,'pass':h==sha(d/f)})
  # Only compare boundary PPMs with same exact camera/detail; state hash group already matched.
  for group in byTrace.values():
   byView={}
   for d in group:
    m=profiles[d.name]['metadata'];byView.setdefault((m['camera'],m['detail']),[]).append(d)
   for same in byView.values():
    ref=same[0]
    for d in same[1:]:
     for f in ('render-first.ppm','render-last.ppm'):
      h=sha(ref/f);matched.append({'reference':ref.name,'profile':d.name,'file':f,'sha256':h,'pass':h==sha(d/f)})
 result={'header_sha256':sha(H),'validation':checks,'clock_identity_checks':clock_checks,'matched_native_outputs':matched,'profiles':profiles,'validation_frames':sum(x['metadata']['frames'] for x in profiles.values() if x['metadata'].get('validation')),'state_identity_groups':[[d.name for d in ds] for ds in groups.values()]}
 result['all_checks_pass']=all(x['pass'] for x in checks+matched)
 (O/'actual-native-summary.json').write_text(json.dumps(result,indent=2)+'\n')
 print(len(profiles),len(checks),len(matched),result['validation_frames'],result['all_checks_pass'])
 if not result['all_checks_pass']:raise SystemExit(1)
if __name__=='__main__':main()
