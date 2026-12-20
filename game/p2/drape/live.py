"""Win64 triangle check for P2.45. Run in Blender against the isolated drape output."""
from pathlib import Path
import hashlib, json, csv, sys, time
import numpy as np
from mathutils.bvhtree import BVHTree

def read(f,t='f',n=3):
 size=int.from_bytes(f.read(4),'little')
 return np.frombuffer(f.read(size),'<'+t).reshape(-1,n)
def mesh(f):
 tri=read(f,'i')
 return read(f),tri.tolist()
def groom(path):
 with path.open('rb') as f:
  v,tri=mesh(f)
  deltas=[read(f)-v for _ in range(int.from_bytes(f.read(4),'little'))]
  p,cap=mesh(f)
  assert not f.read(1)
 return v,tri,deltas,p,cap


def tree(v,t):
    return BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)

def measure(src,tag,profile,frames,w):
    v,tri,delta,liner,cap = groom(src/(tag+'2.hair'))
    count = 416 if tag[1]=='1' else 720
    seg = 16 if tag[1]=='1' else 24
    assert len(tri)==2*seg*count and len(delta)==7
    idx = np.array(tri).reshape(count,-1,3)
    # The ordering alternates between halves of a quad and advances two vertices.
    assert all(len(set(a).intersection(b))==2 for line in idx.tolist() for a,b in zip(line,line[1:]))
    with (src/(tag+'_'+str(profile)+'.skin')).open('rb') as stream:
        faces=read(stream,'i').tolist()
        for step in range(72):
            m=read(stream,n=1).ravel()
            b=read(stream)
            n=(int(tag[1])*8+profile)*72+step
            r=frames[n]
            model=r['models'][int(tag[0]=='F')]
            assert r['n']==n and r['local_frame']==int(m[0])==step
            assert r['stage']==f'fall-{tag[1]}-{profile}' and model['sex']==tag[0]
            logged=np.asarray(model['ribbon'],dtype=np.float32)
            if '--reconstructed' in sys.argv:
                # JSON and a re-evaluated sinusoid can differ at the zero crossing.
                assert np.allclose(m,logged,atol=1e-7,rtol=0.)
            else:
                assert np.array_equal(m,logged)
            digest=hashlib.sha256(b.tobytes()).hexdigest()
            assert digest==model['skin_sha256']
            a=v.copy()
            for x,d in zip(m[17:],delta):
                if x:a+=x*d
            basis=m[5:14].reshape(3,3)
            p=a@basis+m[14:17]
            c=liner@basis+m[14:17]
            surface=tree(b,faces)
            pairs=surface.overlap(tree(p,tri))
            binding=sum(1 for _,j in pairs if j%(2*seg)<2)
            lining=len(surface.overlap(tree(c,cap)))
            roots=p.reshape(count,-1,2,3)[:,0].mean(axis=1)
            gap=max(surface.find_nearest(q)[3] for q in roots.tolist())*1000
            x=p[idx].astype(np.float64)
            norm=np.cross(x[:,:,1]-x[:,:,0],x[:,:,2]-x[:,:,0])
            mag=np.linalg.norm(norm,axis=2,keepdims=True)
            assert mag.min()>0
            norm/=mag
            dot=(norm[:,1:]*norm[:,:-1]).sum(axis=2)
            j,k=np.unravel_index(dot.argmin(),dot.shape)
            angle=np.degrees(np.arccos(np.clip(dot[j,k],-1,1)))
            w.writerow([tag,profile,step,n,round(float(m[1]),6),round(r['pose']['82'],5),
                round(float(m[-1]),6),round(gap,6),binding,len(pairs)-binding,lining,
                int((dot<0).sum()),round(float(angle),5),j,k,digest])
        assert not stream.read(1)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    src,dst=map(Path,args[:2])
    if not __debug__:raise RuntimeError('enable assertions')
    with dst.open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('rig,profile,step,video_frame,yaw,raise,fit,root_mm,binding_pairs,shaft_pairs,lining_pairs,folds,max_deg,strip,triangle,skin_sha256'.split(','))
        for lod in (0,1):
            for profile in range(8):
                if '--stream' in args:
                    next_block=lod*8+profile+1
                    sentinel=src/('M%d_%d.skin'%divmod(next_block,8) if next_block<16 else 'result.json')
                    for _ in range(480):
                        if sentinel.exists():break
                        time.sleep(1)
                    assert sentinel.exists(),sentinel
                lines=(Path(args[args.index('--reconstructed')+1]) if '--reconstructed' in args else src/'run.jsonl').read_bytes().splitlines()
                events=[r for r in map(json.loads,lines[:(lod*8+profile+1)*72+2]) if r['event']=='frame']
                for sex in 'MF':measure(src,sex+str(lod),profile,events,w)
                f.flush()
                print('measured',lod,profile,flush=True)
