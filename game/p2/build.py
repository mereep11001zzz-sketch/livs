"""Stage an isolated P2 Win64 build. Run from a clean checkout."""
from pathlib import Path
import argparse,subprocess,tempfile,hashlib,os,sys,shutil,json,zipfile
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--godot',required=True)
p.add_argument('--blender',default='blender')
p.add_argument('--out',required=True,type=Path)
a=p.parse_args()
def run(*cmd):
 r=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
 print(r.stdout)
 if r.returncode or any(s.startswith(('ERROR:','SCRIPT ERROR:','WARNING:')) for s in r.stdout.splitlines()):raise RuntimeError(cmd)
 return r.stdout.strip()
def info(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*args):return subprocess.check_output(['git','-C',root,*args],encoding='utf8').strip()
sha=git('rev-parse','HEAD')
if git('status','--porcelain','--','app','src','master','build.py','CREDITS.txt'):raise RuntimeError('commit the inputs first')
version=run(a.godot,'--version')
if version!='4.5.1.stable.official.f62fdbde1':raise ValueError(version)
build=(root/'app/lab.gd').read_text(encoding='utf8').split('const BUILD="')[1].split('"')[0]
out=a.out.resolve()
out.mkdir(exist_ok=False,parents=True)
with tempfile.TemporaryDirectory(dir=out) as tmp:
 tmp=Path(tmp)
 project=tmp/'project'
 shutil.copytree(root/'app',project,ignore=shutil.ignore_patterns('*.bin','.godot','*.uid','*.import'))
 for master,script in [('Adults','bake'),('Forearm','bake'),('Growth','bake')]:
  run(a.blender,'--factory-startup','-b','-Y',root/'master'/(master+'.blend'),'--python-exit-code','1','--python',root/'src'/(script+'.py'),'--',project)
 run(a.blender,'--factory-startup','-b','-Y','--python-exit-code','1','--python',root/'src/correct.py','--',project)
 run(a.blender,'--factory-startup','-b','-Y',root/'master/Hair.blend','--python-exit-code','1','--python',root/'src/hair_bake.py','--',project)
 run(a.blender,'--factory-startup','-b','-Y',root/'master/Oral.blend','--python-exit-code','1','--python',root/'src/oral_bake.py','--',project)
 b=[a.godot,'--headless','--path',project]
 os.environ.pop('LIVS_P2_CAPTURE',None)
 run(*b,'--import')
 win=out/'win64'
 win.mkdir()
 run(*b,'--export-release','Windows Desktop',win/'LIVS.exe')
 for name in ['COPYRIGHT-Godot.txt','LICENSE-Godot.txt']:shutil.copyfile(root.parent/'p0'/name,win/name)
 shutil.copyfile(root/'CREDITS.txt',win/'CREDITS.txt')
 files={f.name:info(f.read_bytes()) for f in sorted(win.iterdir())}
 assert files['LIVS.exe']['sha256']=='78ccc576e8f8bffd7ef6ad6f36ebd72a41e609a1052225a55b3407c96ea84065'
 assert (win/'LIVS.pck').read_bytes()[:4]==b'GDPC'
 zip_path=out/('LIVS-'+build+'-Win64.zip')
 with zipfile.ZipFile(zip_path,'w') as z:
  for name in files:
   entry=zipfile.ZipInfo(name,(2025,10,15,0,0,0));entry.create_system=0
   z.writestr(entry,(win/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
 with zipfile.ZipFile(zip_path) as z:
  assert not z.testzip() and {name:info(z.read(name)) for name in z.namelist()}==files
 record=dict(build=build,source=sha,godot=version,files=files,zip=info(zip_path.read_bytes()),
   masters={f.name:info(f.read_bytes()) for f in (root/'master').glob('*.blend')},baked={f.name:info(f.read_bytes()) for f in project.glob('*.bin')})
 zip_path.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n')
 print('P2_WIN64_READBACK',sha,record['zip'])
