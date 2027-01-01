"""Recover exact R10 and external independently distributed references."""
import pathlib,json,hashlib,subprocess,concurrent.futures,tarfile,sys
root=pathlib.Path(__file__).resolve().parent
m=json.load(open(root/'REFERENCE-INPUTS.json'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def urlget(url,p):
 p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():subprocess.run(['curl','-fLsS','--retry','2','--max-time','120',url,'-o',str(p)],check=True)
def check(x):
 p=root/x['path'];assert p.stat().st_size==x['bytes'] and sha(p)==x['sha256'],p
def external(x):
 urlget(x['url'],root/x['path']);check(x)
with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(external,m['external']))
if not (root/'reference/grips').exists():
 (root/'reference/grips').mkdir()
 subprocess.run(['tar','-xzf',str(root/'reference/grips.tar.gz'),'-C',str(root/'reference/grips'),'--strip-components=1'],check=True)
for x in m['grips_members']:check(x)
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{m["R10_commit"]}/docs/design/world-physical-climate-qualification-r10/'
p=root/'prev'
for name in ['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json','restore_archive.py']:urlget(base+name,p/name)
parts=json.load(open(p/'ARCHIVE-MANIFEST.json'))['parts']
with concurrent.futures.ThreadPoolExecutor(8) as e:list(e.map(lambda x:urlget(base+x['path'],p/x['path']),parts))
if not (p/'restored').exists():subprocess.run([sys.executable,str(p/'restore_archive.py')],check=True)
for x in m['R10_inputs']:
 q=p/'restored'/x['path'];assert q.stat().st_size==x['bytes'] and sha(q)==x['sha256']
print('Reference inputs exact',len(m['external']),len(m['grips_members']),len(m['R10_inputs']))
