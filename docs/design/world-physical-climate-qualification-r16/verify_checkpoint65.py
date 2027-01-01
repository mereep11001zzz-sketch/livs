import pathlib,json,subprocess,concurrent.futures,sys
root=pathlib.Path('checkpoint65');dest=pathlib.Path('checkpoint65-remote');dest.mkdir(exist_ok=True)
base='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+sys.argv[1]+'/docs/design/world-physical-climate-qualification-r16/checkpoint65/'
m=json.load(open(root/'CHECKPOINT-MANIFEST.json'));names=[r['path'] for r in m['parts']]+['CHECKPOINT-MANIFEST.json','restore.py','README.md']
def f(n):
 p=dest/n;subprocess.run(['curl','-fLsS','--retry','2','--max-time','90',base+n,'-o',str(p)],check=True)
 assert p.read_bytes()==(root/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e:
 for n in e.map(f,names):print('exact',n,flush=True)
subprocess.run([sys.executable,str(dest/'restore.py')],check=True)
print('checkpoint matched',len(names),len(m['files']))
