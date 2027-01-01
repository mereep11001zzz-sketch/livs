"""Recover R11 fixed archive and verify the exact inputs. PySDM installed
separately using requirements-lock; public external source archive optional."""
import pathlib,json,hashlib,subprocess,concurrent.futures,sys
root=pathlib.Path(__file__).resolve().parent;m=json.load(open(root/'REFERENCE-INPUTS.json'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def urlget(url,p):
 p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():subprocess.run(['curl','-fLsS','--retry','2','--max-time','120',url,'-o',str(p)],check=True)
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{m["R11_commit"]}/docs/design/world-physical-climate-qualification-r11/'
p=root/'prev'
for name in ['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','restore_archive.py']:urlget(base+name,p/name)
parts=json.load(open(p/'ARCHIVE-MANIFEST.json'))['parts']
with concurrent.futures.ThreadPoolExecutor(8) as e:list(e.map(lambda x:urlget(base+x['path'],p/x['path']),parts))
if not (p/'restored').exists():subprocess.run([sys.executable,str(p/'restore_archive.py')],check=True)
for x in m['R11_files']:
 q=p/'restored'/x['path'];assert q.stat().st_size==x['bytes'] and sha(q)==x['sha256']
x=m['external_archive'];urlget(x['url'],root/x['path']);assert sha(root/x['path'])==x['sha256']
# Installed Python source hashes are a package integrity receipt, not a vendor binary copy.
count=0
for x in m['package_source_hashes']:
 q=root/'deps'/x['path']
 if q.exists():assert sha(q)==x['sha256'],q;count+=1
print('R11 inputs exact',len(m['R11_files']),'external archive exact, PySDM package source hashes',count)
