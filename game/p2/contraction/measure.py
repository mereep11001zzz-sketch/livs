"""BF3. Test changed arm triangles in world space, including a matched no-drive counterfactual."""
import csv,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

def arrays(path,digest):
    sha=hashlib.sha256()
    def read(fmt,n):
        blob=f.read(int.from_bytes(f.read(4),'little'))
        sha.update(blob)
        return np.frombuffer(blob,'<'+fmt).reshape(-1,n)
    out=[]
    with path.open('rb') as f:
        for k in range(4):
            ids=read('i',1)[:,0]
            tri=read('i',3)
            v=read('f',3)
            d=read('f',3)
            assert len(ids)==len(v)==len(d) and np.isfinite(v).all()
            if k:
                # Godot emits vertices in first-triangle order. Recover the
                # material ring sequence before taking longitudinal samples.
                order=np.argsort(ids)
                ids,v,d=ids[order],v[order],d[order]
                assert np.all(np.diff(ids)>0)
                index=np.full(ids.max()+1,-1,'i')
                index[ids]=np.arange(len(ids))
                tri=index[tri]
                assert tri.min()>=0
            else:assert np.array_equal(ids,np.arange(len(ids)))
            out.append((ids,tri,v,d))
        assert not f.read(1) and sha.hexdigest()==digest
    return out

def tree(v,t):
    return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)

def compare(r,src):
    q=r['flexor']
    sections=arrays(src/('%04d.flex'%r['n']),q['hash'])
    ids,mt,m,md=sections[2]
    # The first three flexors occupy three distinct closed components.
    start=ids.min()+240
    sel=(ids>=start)&(ids<start+720)
    mask=sel[mt].all(1)
    assert sel.sum()==720 and mask.sum()==476*3
    split='--heads' in sys.argv
    core=sel.copy()
    if split:
        tail=ids>=ids[-1]-191
        assert tail.sum()==192 and not md[tail][-16:].any()
        sel|=tail
        mask=sel[mt].all(1)
        assert mask.sum()==476*3+380
    assert not md[~sel].any()
    motion=md[core].reshape(3,15,16,3)
    assert not motion[:2,[0,1,12,13,14]].any()
    assert not motion[2,[0,1,14]].any()
    assert not sections[1][3].any()
    head=[r['n'],r['stage'],q['hash'],round(q['factor'],6),round(q['angle'],6)]
    p0,side,front,axis=np.array(q['axis'])
    def section_maximum(v,tri):
        coord=(v-p0)@axis
        faces=tri[(coord[tri].min(1)<=0)&(coord[tri].max(1)>0)]
        top=-1.
        for i,j in [(0,1),(1,2),(2,0)]:
            a,b=faces[:,i],faces[:,j]
            keep=(coord[a]<=0)&(coord[b]>0)|(coord[a]>0)&(coord[b]<=0)
            a,b=a[keep],b[keep]
            if not len(a):continue
            x=v[a]+(v[b]-v[a])*(coord[a]/(coord[a]-coord[b]))[:,None]
            z=(x-p0)@side
            y=(x-p0)@front
            top=max(top,np.max(y[(np.abs(z)<.092)&(y<.096)],initial=-1.))
        return top*1000.
    observed=[]
    for i in [0,2,3]:
        _,t,v,d=sections[i]
        if i==2:t=t[mask]
        observed.append(round(np.linalg.norm(d,axis=1).max()*1000.,5))
        observed.append(round(section_maximum(v,t)-section_maximum(v-d,t),5))
    bone_ids,bt,bv,_=sections[1]
    bone=tree(bv,bt[bt.max(1)<208])
    if len(bone_ids)>208:
        assert len(bone_ids)==544
        ulna=tree(bv,bt[(bt.min(1)>=208)&(bt.max(1)<368)])
        radius=tree(bv,bt[bt.min(1)>=368])
        deep=tree(m,mt[mask & (ids[mt].min(1)>=start+480)])
        tip=m[(ids>=start+704)&(ids<start+720)]
        assert len(tip)==16
        observed.extend([len(deep.overlap(part)) for part in (bone,ulna,radius)])
        observed.append(round(min(ulna.find_nearest(p)[3] for p in tip.tolist())*1000,6))
    other=tree(m,mt[~mask])
    for w in [1.,0.]:
        b=sections[0][2]-w*sections[0][3]
        flesh=tree(b,sections[0][1])
        s=sections[3][2]-w*sections[3][3]
        support=tree(s,sections[3][1])
        v=m-w*md
        movers=tree(v,mt[mask])
        t=mt[mask]
        k=[len(x.overlap(movers)) for x in (flesh,bone,support,other)]
        if '--origins' in sys.argv:
            # The actual caps share the humerus. Only omit their contact
            # faces and the 0.1% terminal strip in the humerus test.
            sealed=v.copy()
            wall=np.ones(len(t),bool)
            for j in [np.where(core)[0][480],np.where(tail)[0][0]]:
                sealed[j:j+16]+=.001*(sealed[j+16:j+32]-sealed[j:j+16])
                wall&=~((t.min(1)>=j)&(t.max(1)<j+16))
            k[1]=len(bone.overlap(tree(sealed,t[wall])))
        k.append(len(flesh.overlap(support)))
        k.append(sum(1 for i,j in movers.overlap(movers) if i<j and not set(t[i]).intersection(t[j])))
        pi=sections[0][1]
        k.append(sum(1 for i,j in flesh.overlap(flesh) if i<j and not set(pi[i]).intersection(pi[j]) and (sections[0][3][pi[i]].any() or sections[0][3][pi[j]].any())))
        observed+=k
        for n in range(4 if split else 3):
            fil=v[tail].reshape(12,16,3) if n==3 else v[core].reshape(3,15,16,3)[n]
            h=fil.mean(1)
            section=t[tail[t].all(1)] if n==3 else t[(t[:,0]>=np.where(sel)[0][n*240])&(t[:,0]<np.where(sel)[0][n*240]+240)]
            assert len(section)==(380 if n==3 else 476)
            x=v[section].astype('d')-h[6]
            volume=abs((x[:,0]*np.cross(x[:,1],x[:,2])).sum())*1e6/6
            observed.extend(round(float(z),5) for z in (volume,np.linalg.norm(h[8]-h[4])*1000.,np.linalg.norm(h[11]-h[9])*1000.))
    return head+observed

def events(src):
    if '--stream' not in sys.argv:
        yield from map(json.loads,(src/'run.jsonl').read_bytes().splitlines())
        return
    deadline=time.monotonic()+540
    while not (src/'run.jsonl').exists():
        if time.monotonic()>deadline:raise TimeoutError(src)
        time.sleep(1)
    with (src/'run.jsonl').open('rb') as stream:
        while True:
            offset=stream.tell()
            raw=stream.readline()
            if raw.endswith(b'\n'):
                r=json.loads(raw)
                yield r
                if r['event']=='escape':break
            else:
                stream.seek(offset)
                if time.monotonic()>deadline:raise TimeoutError('incomplete run')
                time.sleep(.3)

if __name__=='__main__':
    src,out=map(Path,sys.argv[-2:])
    suffix='skin bone mantle neighbor skin_mantle self skin_self long_ml long_mid long_dist short_ml short_mid short_dist deep_ml deep_mid deep_dist'.split()
    if '--heads' in sys.argv:suffix=suffix[:-3]+'super_ml super_mid super_dist deep_ml deep_mid deep_dist'.split()
    with out.open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('n stage sha256 factor angle skin_peak skin_front muscle_peak muscle_front support_peak support_front'.split()+((('cap_inclusive_humerus cap_inclusive_ulna both_radius super_nearest_mm' if '--origins' in sys.argv else 'both_humerus cap_inclusive_ulna both_radius super_nearest_mm') if '--heads' in sys.argv else 'deep_humerus deep_ulna deep_radius ulna_mm').split() if '--insertion' in sys.argv else [])+[phase+'_'+n for phase in ('ref','run') for n in suffix])
        for r in events(src):
            if 'hash' not in r.get('flexor',{}):continue
            row=compare(r,src)
            assert len(row)==(6 if '--heads' in sys.argv else 0)+(47 if '--insertion' in sys.argv else 43)
            w.writerow(row)
            if r['n']%10==0:f.flush()
    print('MEASURED',out.name)
