"""Build a separate CPU-only local workspace from pinned packages and official Blender distribution."""
import argparse,hashlib,json,pathlib,subprocess,sys,venv
P=pathlib.Path(__file__).resolve().parent
def h(f):
 a=hashlib.sha256()
 with f.open('rb') as v:
  for b in iter(lambda:v.read(4*1024*1024),b''):a.update(b)
 return a.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--destination',required=True);p.add_argument('--blender-only',action='store_true');a=p.parse_args()
 d=pathlib.Path(a.destination).resolve();d.mkdir(parents=True,exist_ok=False)
 lock=json.loads((P/'BLENDER-LOCK.json').read_text());fn=d/pathlib.Path(lock['official_url']).name
 subprocess.run(['curl','-fLsS','--retry','2','--max-time','300',lock['official_url'],'-o',str(fn)],check=True)
 assert fn.stat().st_size==lock['bytes'] and h(fn)==lock['sha256']
 subprocess.run(['tar','xf',str(fn),'-C',str(d)],check=True)
 binary=d/'blender-5.3.1-linux-x64'/'blender';subprocess.run([str(binary),'--version'],check=True)
 if not a.blender_only:
  if sys.version_info[:2]!=(3,12):raise RuntimeError('CPU package lock tested with Python 3.12; use that version')
  venv.EnvBuilder(with_pip=True).create(d/'venv')
  py=d/'venv'/'bin'/'python'
  subprocess.run([str(py),'-m','pip','install','--no-cache-dir','-r',str(P/'requirements-cpu-repro.txt')],check=True)
  subprocess.run([str(py),str(P/'cpu_probe.py')],check=True)
 print('CPU environment prepared; GPU not provisioned and no external compute.')
if __name__=='__main__':main()
