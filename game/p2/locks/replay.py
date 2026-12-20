"""Reconstruct the Win64 hair test in an isolated copy with the same baked inputs."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

p=argparse.ArgumentParser()
p.add_argument('godot')
p.add_argument('baked',type=Path)
p.add_argument('output',type=Path)
p.add_argument('--record',type=Path,help='Win64 groom run.jsonl, defaults to the submitted trace')
p.add_argument('--blender',default='blender')
p.add_argument('--coverage',action='store_true',help='use the P2.31 screen recording')
p.add_argument('--fibers',action='store_true',help='use the P2.43 screen recording')
p.add_argument('--strips',action='store_true',help='use the P2.44 screen recording')
p.add_argument('--drape',action='store_true',help='use the P2.45 Windows recording')
p.add_argument('--cranial',action='store_true',help='P2.50f Win64 hair traces and attachments')
p.add_argument('--temple',action='store_true',help='P2.51d temporal locks')
p.add_argument('--lower',action='store_true',help='P2.52d shoulder lengths')
args=p.parse_args()
if args.lower:args.temple=True
if args.temple:args.cranial=True
drape=args.drape or args.cranial
strips=drape or args.strips
fibers=strips or args.fibers
version='P2.52d' if args.lower else 'P2.51d' if args.temple else 'P2.50f' if args.cranial else 'P2.45' if drape else 'P2.44' if strips else 'P2.43' if fibers else 'P2.31' if args.coverage else 'P2.30'
folder_id='lower52' if args.lower else 'temple51' if args.temple else 'cranial50' if args.cranial else 'drape45' if drape else 'strip44' if strips else 'fibers43' if fibers else 'coverage31' if args.coverage else 'locks30'
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/f'dist/LIVS-{version}-Win64.json').read_bytes())
log=(args.record or (root/f'evidence/{folder_id}/groom-run.jsonl')).resolve()
assert log.is_file()
exe=args.godot
assert subprocess.check_output([exe,'--version']).strip().startswith(b'4.5.1.stable.official.f62fdbde1')
out=args.output.resolve()
out.mkdir(parents=True,exist_ok=False)
app=out/'app'
shutil.copytree(root/'app',app,ignore=shutil.ignore_patterns('.godot','*.bin','*.uid','*.import'))
for name,item in manifest['baked'].items():
 data=(args.baked/name).read_bytes()
 assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256'],name
 (app/name).write_bytes(data)
src=root/'groom'
subprocess.run([sys.executable,src/'instrument.py',app],check=True)
env={k:v for k,v in os.environ.items() if not k.startswith('LIVS_')}
for label in ('base','chest','replay'):
 folder=out/label
 folder.mkdir()
 replay=label=='replay'
 env.update(LIVS_GROOM_OUT=str(folder),LIVS_CHEST_STRESS=str(int(label=='chest')),LIVS_REPLAY=str(log) if replay else '')
 cmd=[exe,'--headless','--path',app,'-s',src/'capture.gd','--quit-after','80']
 result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,check=True)
 (out/(label+'.log')).write_bytes(result.stdout)
 assert b'ERROR' not in result.stdout and result.stdout.count(b'captured')==4
 table=out/(label+'.csv')
 subprocess.run([args.blender,'--factory-startup','-b','-Y','--python-exit-code','1','--python',src/'intersect.py','--']+(['--replay'] if replay else [])+[folder,table],check=True)
 expected=[root/('drape/base.csv' if drape else 'strips/base.csv' if strips else 'filaments/base.csv' if fibers else 'locks/e-0.csv'),root/('drape/chest.csv' if drape else 'strips/chest.csv' if strips else 'filaments/chest.csv' if fibers else 'locks/e-1.csv'),root/f'evidence/{folder_id}/replay.csv'][('base','chest','replay').index(label)]
 if args.cranial:expected=root/'evidence'/folder_id/table.name
 rows=list(csv.DictReader(table.open()))
 assert len(rows)==(2592 if replay else 432)
 print(label,len(rows),'collision cases',sum(int(r['shaft_pairs'])+int(r['lining_pairs'])>0 for r in rows))
 if expected.is_file() and not args.record:
  assert list(csv.DictReader(expected.open()))==rows
  print('matches',expected.name)
 if strips:
  folds=out/(label+'-folds.csv')
  with folds.open("wb") as fp:
   subprocess.run([sys.executable,root/'strips/poses.py',folder],stdout=fp,check=True)
  data=list(csv.DictReader(folds.open()))
  assert len(data)==len(rows)
  print(label,'max degrees',max(float(v['max_deg']) for v in data),'folded cases',sum(int(v['folds_over_90'])>0 for v in data))
  if not args.record:
   assert list(csv.DictReader((root/'evidence'/folder_id/folds.name).open()))==data
   print('matches',folds.name)
