"""Test lid-to-lid proximity and a geometric fold candidate on actual YZ sections.

At a nonintersecting section, continuous polyline distance is attained by a
vertex/segment pair. A cropped section distance is not a 3-D contact proof.
"""
from pathlib import Path
import argparse,csv
import numpy as np
from eye_sections import (unpack,edge_at,intersects,segments,opening,readj,digest,table,json_save,STATIONS)
from lid_motion import DEFAULT


def branch(loops,z,upper):
    rim=edge_at(loops,z,upper)
    if rim is None:
        raise ValueError('No unique projected transition')
    y,k,j=rim
    p=loops[k]
    q=p[(j+np.arange(len(p)))%len(p)]
    # Start at the actual turning point. Take the side nearer the observer first.
    direction=1 if q[1,0]>q[-1,0] else -1
    q=q[(direction*np.arange(len(p)))%len(p)]
    assert q[0,0]==y and q[0,1]==z
    return q


def arc(q):
    return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]


def half(q,dist):
    s=arc(q)
    i=np.searchsorted(s,dist)
    if i>=len(q) or i==0:
        raise ValueError('Short arc')
    end=q[i-1]+(q[i]-q[i-1])*((dist-s[i-1])/(s[i]-s[i-1]))
    return np.vstack((q[:i],end))


def crop(q,dist):
    rev=q[(-np.arange(len(q)))%len(q)]
    return np.vstack((half(rev,dist)[:0:-1],half(q,dist)))


def oneway(a,b):
    start=b[:-1]
    line=b[1:]-start
    delta=a[:,None,:]-start[None,:,:]
    u=(np.sum(delta*line[None,:,:],2)/np.maximum((line*line).sum(1),1.e-24)).clip(0.,1.)
    q=start[None,:,:]+line[None,:,:]*u[:,:,None]
    d=np.linalg.norm(q-a[:,None,:],axis=2)
    i,j=np.unravel_index(d.argmin(),d.shape)
    return d[i,j],a[i],q[i,j]


def closest(a,b):
    u,p,q=oneway(a,b)
    v,r,s=oneway(b,a)
    return (u,p,q) if u<=v else (v,s,r)


def fold(loops,z):
    q=branch(loops,z,True)
    dist=arc(q)
    # A first anterior maximum followed by the next hollow is an operational
    # geometric feature, even when the observer cannot follow a crease there.
    i=np.flatnonzero(np.diff(np.sign(np.diff(q[:,0]))))[:2]+1
    if len(i)<2 or q[i[0],0]<=q[0,0] or q[i[1],0]>=q[i[0],0]:
        return None
    peak,j=i
    p=q[:j+1]
    facing=segments(loops)
    mid=.5*(p[:-1]+p[1:])
    front=np.array([intersects(facing,h) for h in mid[:,1]])
    hidden=front>mid[:,0]+1.e-7
    assert np.isfinite(front).all()
    return dict(rim_y_mm=q[0,0],rim_z_mm=q[0,1],crest_y_mm=q[peak,0],
        crest_z_mm=q[peak,1],valley_y_mm=q[j,0],valley_z_mm=q[j,1],
        projected_delta_z_mm=q[j,1]-z,surface_arc_mm=dist[j],
        chord_mm=np.linalg.norm(q[j]-q[0]),hidden_midpoints=int(hidden.sum()),
        test_midpoints=len(mid),retreats_in_z=int((np.diff(p[:,1])<0.).sum()),
        observation='geometry_only',observed_crease_width_mm='')


def test():
    a=np.array([[0.,1.],[2.,1.],[3.,1.]])
    b=np.array([[.5,3.],[1.,1.25]])
    d,p,q=closest(a,b)
    assert d==.25 and (p==[1.,1.]).all() and (q==[1.,1.25]).all()
    assert np.array_equal(half(a,1.),np.array([[0.,1.],[1.,1.]]))
    assert arc(crop(np.array([[0.,0.],[0.,4.],[4.,4.],[4.,0.]]),2.))[-1]==4.


def process(root,pid):
    folds=[];gaps=[];checks={}
    for rev in ['r07','r08']:
        path=root/(pid+'-'+rev+'.npz')
        checks[path.name]=digest(path)
        with np.load(path,allow_pickle=False) as f:
            for side in ('R','L'):
                for station,_ in STATIONS:
                    key=side+'_'+station
                    a=unpack(f,key+'_Body');b=unpack(f,key+'_Eye')
                    lo,hi=opening(a,b)[0]
                    report=fold(a,hi)
                    assert report and report['surface_arc_mm']>=report['chord_mm']>=abs(report['projected_delta_z_mm'])
                    folds.append(dict(person=pid,revision=rev,side=side,station=station,**report))
    for method in ('test','rim'):
        parts=root/method/pid
        data=readj(parts/'results.json')
        assert all(digest(parts/path)==value for path,value in data['files'].items())
        checks[method+'/'+pid+'/results.json']=digest(parts/'results.json')
        info=readj(parts/'check.json')
        assert info['study_sha256']==data['study_sha256']
        with np.load(parts/'sections.npz',allow_pickle=False) as f, np.load(root/(pid+'-r08.npz'),allow_pickle=False) as base:
            for name,tr in info['cases'].items():
                if tr['audit']['problem_pairs']:
                    continue
                for side in ('R','L'):
                    for station,_ in STATIONS:
                        key=side+'_'+station
                        skin=unpack(f,name+'_'+key)
                        eye=unpack(base,key+'_Eye')
                        if name=='rest':
                            assert np.array_equal(f[name+'_'+key],base[key+'_Body'],equal_nan=True)
                        a=opening(skin,eye)
                        assert len(a)==1
                        low,high=a[0]
                        upper=branch(skin,high,True)
                        lower=branch(skin,low,False)
                        last=np.inf
                        for reach in (1.5,3.,5.):
                            distance,p,q=closest(crop(upper,reach),crop(lower,reach))
                            assert distance<=last+1.e-9 and distance>0.
                            last=distance
                            gaps.append(dict(person=pid,method=method,case=name,side=side,station=station,
                                  reach_each_way_mm=reach,projected_gap_z_mm=high-low,
                                  section_gap_mm=distance,upper_y_mm=p[0],upper_z_mm=p[1],lower_y_mm=q[0],lower_z_mm=q[1]))
    print(pid,len(folds),len(gaps),sum(g['hidden_midpoints']>0 for g in folds),flush=True)
    return folds,gaps,checks


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    a=ap.parse_args()
    test()
    folds=[];gaps=[];inputs={}
    for pid in ('M01','F01'):
        p,q,refs=process(a.root,pid)
        folds.extend(p);gaps.extend(q);inputs.update(refs)
    table(a.root/'fold-candidates.csv',folds)
    table(a.root/'lid-distances.csv',gaps)
    json_save(a.root/'distances.json',dict(inputs=inputs,
        files={key:digest(a.root/key) for key in ('fold-candidates.csv','lid-distances.csv')},
        note='The fold candidate is a neutral geometric turning pair. Visual correspondence needs a separate decision.'))
