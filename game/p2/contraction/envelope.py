"""BF12. Matched head and envelope controls. Blender BVH, distances in mm."""
import csv,sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachment import frames,component
from measure import arrays,tree,events
if not __debug__:raise RuntimeError('assertions required')

def self_hits(mesh,t):
    return sum(i<j and not set(t[i]).intersection(t[j]) for i,j in mesh.overlap(mesh))

def sample(v,mesh):
    return min(mesh.find_nearest(p)[3] for p in v.tolist())*1000.

def heads(src,w):
    w.writerow('rig profile frame biceps_pair long_self short_self long_bone short_bone'.split())
    for sex in 'MF':
        for k,i,b,bt,q,tri,_ in frames(src/(sex+'.sample')):
            bone=tree(b,bt)
            group=[]
            hits=[]
            wall=[]
            for lo in (0,240):
                t=component(tri,lo,lo+240)
                v=q[lo:lo+240]
                m=tree(v,t)
                hits.append(self_hits(m,t))
                group.append(m)
                wall.append(len(bone.overlap(tree(v,t[(t.min(1)>=16)&(t.max(1)<224)]))))
            w.writerow([sex,k,i,len(group[0].overlap(group[1])),*hits,*wall])

def distances(blocks,off):
    (_,t,v,d),_,(ids,f,m,md),(_,st,s,sd)=blocks
    m=m-off*md
    s=s-off*sd
    v=v-off*d
    assert s.shape==(15*64,3)
    shell=tree(s,st)
    skin=tree(v,t)
    a=m[(ids>=3320)&(ids<3800)].reshape(2,15,16,3)[:,5:12].reshape(-1,3)
    outer=np.arange(960).reshape(15,64)[3:14,34:47].ravel()
    inner=tree(s,st[(st%64<32).all(1)])
    peri=tree(s,st[(st%64>=32).all(1)])
    muscle=tree(m,f[(ids[f].min(1)>=3800)&(ids[f].max(1)<4040)])
    changed=np.zeros(len(v),bool)
    # Independent of active deltas, include the entire arm envelope near
    # each support vertex, even for the driver-off comparison.
    for p in s[outer].tolist():
        _,_,j,_=skin.find_nearest(p)
        changed[t[j]]=True
    local=t[changed[t].any(1)]
    return [self_hits(shell,st),self_hits(tree(v,local),local),
            *[round(q,6) for q in (sample(a,muscle),sample(a,inner),sample(a,skin),
              sample(s[outer],inner),sample(s[outer],skin),sample(s[outer-32],peri))]]

def layers(src,w):
    w.writerow('stage n hash mode support_self skin_local_self head_mm inner_mm skin_mm thickness_in_mm cover_mm thickness_out_mm'.split())
    for r in events(src):
        if 'flexor' not in r or not r['flexor'].get('hash'):continue
        digest=r['flexor']['hash']
        a=arrays(src/('%04d.flex'%r['n']),digest)
        for off in [0,1]:
            w.writerow([r['stage'],r['n'],digest,['run','off'][off],*distances(a,off)])

if __name__=='__main__':
    kind,src,dst=sys.argv[-3:]
    with Path(dst).open('w',newline='') as fp:
        {'heads':heads,'layers':layers}[kind](Path(src),csv.writer(fp))
