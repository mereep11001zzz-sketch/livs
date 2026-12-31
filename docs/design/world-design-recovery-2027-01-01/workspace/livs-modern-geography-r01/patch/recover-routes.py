import pathlib,sys,numpy as np,subprocess,hashlib,json
from scipy import ndimage as ndi
p=pathlib.Path(sys.argv[1]);script=pathlib.Path(sys.argv[2]);names=sys.argv[3:];H,W,N=1500,3000,4500000
land=np.fromfile(p/'D-land.bin','u1').reshape(H,W).astype(bool);sea=np.fromfile(p/'D-sea.bin','u1').reshape(H,W).astype(bool);wet=~(land|sea)
labels,n=ndi.label(wet);parents=np.arange(n+1,dtype=np.int32)
def root(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for a,b in zip(labels[:,0],labels[:,-1]):
 if a and b:parents[root(a)]=root(b)
roots=np.array([root(i) for i in range(n+1)],np.int32)[labels];idx=np.flatnonzero(wet.ravel());mins=np.full(n+1,N,dtype=np.int32);np.minimum.at(mins,roots.ravel()[idx],idx)
lake=np.zeros(N,np.int32);lake[idx]=N+1+mins[roots.ravel()[idx]];lake.tofile(p/'D-lake.bin')
exe=p/'route';subprocess.run(['g++','-std=c++17','-O3',str(script),'-o',str(exe)],check=True)
for n in names:
 for k in ['land','sea','lake']:
  f=p/f'{n}-{k}.bin'
  if n!='D' and not f.exists():f.symlink_to(p/f'D-{k}.bin')
 pre=str(p/n);subprocess.run([str(exe),pre,pre],check=True)
 if (p/f'{n}-routing-review.json').exists():
  h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();q=json.load(open(p/f'{n}-routing-review.json'))['routing_hashes'];assert all(h(p/f'{n}-{k}.bin')==v for k,v in q.items()),n
  print('Exact recovered',n,flush=True)
