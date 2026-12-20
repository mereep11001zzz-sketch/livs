"""Repeat the archived knee and gait controls in an isolated folder.
Run from any directory. Source files and game profiles are never written.
"""
from pathlib import Path
import argparse,subprocess,hashlib,shutil,json,os,tempfile,sys
import concurrent.futures as cf

here=Path(__file__).resolve().parent
root=here.parent

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify(args):
 args.flex=args.flex or args.crease
 ev=root/'evidence'/('crease40' if args.crease else 'flex39' if args.flex else 'knee38')
 version='P2.40' if args.crease else 'P2.39' if args.flex else 'P2.38a'
 manifest=json.loads((root/'dist'/('LIVS-'+version+'-Win64.json')).read_bytes())
 for name,entry in manifest['baked'].items():
  assert digest(args.stage/name)==entry['sha256'],name
 with tempfile.TemporaryDirectory()as tmp:
  base=Path(tmp)
  stage=base/'app'
  shutil.copytree(root/'app',stage,ignore=shutil.ignore_patterns('*.bin','.godot','*.uid','*.import'))
  for name in manifest['baked']:shutil.copyfile(args.stage/name,stage/name)
  env=os.environ.copy()
  for k in ['LIVS_P2_SUITE','LIVS_P2_CAPTURE','KNEE_SEED']:env.pop(k,None)
  env['PYTHONDONTWRITEBYTECODE']='1'
  def run(cmd,**kw):
   result=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=dict(env,**kw))
   if result.returncode or b'ERROR:' in result.stdout:raise RuntimeError(result.stdout.decode('utf8','replace'))
   return result.stdout
  assert run([args.godot,'--version']).decode().strip()==manifest['godot']
  def job(label):
   out=base/(label+'.csv')
   source=base/label
   source.mkdir()
   script=here/'replay.py'
   godot=[args.godot,'--headless','--path',stage]
   params=[stage,source,out]
   if label in ['live','foot','strain','area']:
    n='knee' if label!='foot' else 'foot'
    if label=='area':script=root/'flex/measure.py'
    if label=='strain':script=here/'strain.py'
    if n=='foot':script=root/'toes/replay.py'
    params=[stage,ev/(n+'-run.jsonl'),ev/(n+'.npz'),out]
   elif label.startswith('stride-'):
    script=root/'toes/gait.py'
    run(godot+['-s',root/'gait/sample.gd'],LIVS_GAIT=str(source),LIVS_GAIT_EXTRA=label[7:])
   else:
    g='probe' if label=='pose' else 'bounds'
    probe=root/'flex/combined.gd' if label=='combined' else here/(g+'.gd')
    result=run(godot+['--fixed-fps','30','-s',probe,'--quit-after','150'],KNEE_PROBE=str(source),KNEE_SEED=manifest['source'] if label in ('extra','combined') else '')
    if label=='combined':
     assert b'Combined frames 768, sole vertices 667200, maximum error (m) 0.0' in result
   run([args.blender,'--factory-startup','-b','-Y','--python-exit-code','1','--python',script,'--',*params])
   assert out.read_bytes().replace(b'\r\n',b'\n')==(ev/out.name).read_bytes().replace(b'\r\n',b'\n'),label
   lines=['MATCH '+out.name+' '+digest(out)]
   if args.crease and label in ('pose','edge','extra','combined'):
    folds=base/(label+'-folds.csv')
    run([args.blender,'--factory-startup','-b','-Y','--python-exit-code','1','--python',root/'flex/folds.py','--',stage,source,folds])
    assert folds.read_text()==(ev/folds.name).read_text(),folds.name
    lines.append('MATCH '+folds.name+' '+digest(folds))
   return '\n'.join(lines)
  jobs=['live','foot','pose','edge','extra','strain']
  if args.flex:jobs+=['area','combined']
  if args.gait:jobs+=['stride-'+k for k in ['timing','base','variant','bounds','bend']]
  if args.crease:
   thumb=base/'thumb.csv'
   run([args.godot,'--headless','--path',stage,'-s',root/'thumb/probe.gd','--quit-after','100'],LIVS_THUMB=str(thumb))
   assert thumb.read_text()==(root/'thumb/baseline.csv').read_text()
   print('MATCH thumb/baseline.csv '+digest(thumb),flush=True)
  with cf.ThreadPoolExecutor(args.jobs)as pool:
   for result in pool.map(job,jobs):print(result,flush=True)
if __name__=='__main__':
 if not __debug__:raise RuntimeError("assertions required")
 p=argparse.ArgumentParser()
 p.add_argument('stage',type=Path)
 p.add_argument('--godot',required=True)
 p.add_argument('--blender',default='blender')
 p.add_argument('--jobs',type=int,default=1)
 p.add_argument('--crease',action='store_true',help='verify the P2.40 data and dihedral angles')
 p.add_argument('--flex',action='store_true',help='verify the P2.39 flexion data')
 p.add_argument('--gait',action='store_true')
 verify(p.parse_args())
