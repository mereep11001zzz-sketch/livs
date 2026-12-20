"""BF6. From final positions, before/after with the same animation input."""
from pathlib import Path
import sys,csv,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extended import frames
from measure import arrays
if not __debug__:raise RuntimeError('assertions required')

def samples(x,t,rest):
    x=x.astype('d').reshape(15,16,3)
    h=x.mean(1)
    length=np.linalg.norm(np.diff(h,axis=0),axis=1)
    surface=np.linalg.norm(np.diff(x,axis=0),axis=2)
    assert len(t)==476
    a=x.reshape(-1,3)[t]-h[6]
    volume=abs((a[:,0]*np.cross(a[:,1],a[:,2])).sum()/6.)
    if not rest:rest.extend((length,surface,volume))
    ratio=length/rest[0]-1
    skin=surface/rest[1]-1
    last=length[12:].sum()/rest[0][12:].sum()-1
    return [*ratio,last,skin.min(),skin.max(),volume/rest[2]-1]

def grid(left,right,out):
    with out.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['rig','profile','frame']+[v+'_'+n for v in ('old','new') for n in [*map(str,range(14)),'end','edge_min','edge_max','volume']])
        for s in 'MF':
            for a,b in zip(frames(left/(s+'.sample')),frames(right/(s+'.sample')),strict=True):
                k,i,bone,t,x,f,r=a
                assert (k,i)==b[:2]
                for j in [2,3,5,6]:assert np.array_equal(a[j],b[j])
                assert np.array_equal(x[:480],b[4][:480]) and np.array_equal(x[704:],b[4][704:])
                if i==0:
                    ref=[]
                    assert np.array_equal(x,b[4])
                tri=f[f.min(1)>=480]-480
                row=samples(x[480:],tri,ref)+samples(b[4][480:],tri,ref)
                w.writerow([s,k,i,*['%.7f'%v for v in row]])

def game(src,out):
    with out.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['n','stage','hash']+['mm'+str(i) for i in range(14)])
        for row in map(json.loads,(src/'run.jsonl').read_bytes().splitlines()):
            info=row.get('flexor',{})
            if 'hash' not in info:continue
            _,_,(ids,t,v,d),_=arrays(src/('%04d.flex'%row['n']),info['hash'])
            start=ids.min()+720
            p=v[(ids>=start)&(ids<start+240)].reshape(15,16,3)
            mm=np.linalg.norm(np.diff(p.astype('d').mean(1),axis=0),axis=1)*1000.
            if 'posed_mm' in info:assert np.max(np.abs(mm-info['posed_mm']))<.002
            w.writerow([row['n'],row['stage'],info['hash'],*['%.6f'%n for n in mm]])
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='grid':grid(*map(Path,args[1:]))
    elif args[0]=='game':game(*map(Path,args[1:]))
    else:raise ValueError(args)
