"""Inspect CP8→9 in native mm. No cameras, imported meshes or colour.
Use the first body intersection from +Y for the anterior profiles. Separately
measure the actual 3-D turns on changed mesh edges and the adjacent ring.
"""
import argparse,csv,json
from pathlib import Path
import numpy as np
from replay9 import load
from sections8 import Lines
from integration import normals

ZONES=[('chin',1475.,1489.),('fold',1489.5,1498.),
       ('lower',1498.5,1505.),('seam',1505.5,1514.),('upper',1514.5,1522.)]
HEIGHTS=[(1580.,20.),(1584.,24.),(1586.,27.)]+[(z,43.) for z in
         (1588.,1590.,1592.,1594.,1596.,1598.,1602.)]


def turn(y,n):
    # Difference between the signed angles of two adjacent 0.5*n mm chords.
    t=np.rad2deg(np.arctan2(y[n:]-y[:-n],.5*n))
    return np.r_[np.full(n,np.nan),t[n:]-t[:-n],np.full(n,np.nan)]


def number(x):
    return f'{x:.6f}' if np.isfinite(x) else ''


def profiles(folder,before,after):
    t=before['Body_T']
    profiles={}
    for sign,side in [(1.,'R'),(-1.,'L')]:
        for version,data in [('08',before),('09',after)]:
            p=data['Body']
            x,y,z=p.T
            # All candidates at these heights have anterior depth >105 mm.
            # Include adjacent side planes and all triangles around the rays.
            profiles[side,version]=Lines(p,t,(z>1432.)&(y>10.)).frame(
                (sign,0.,0.),(0.,1.,0.),(0.,0.,1.))
    with (folder/'connection-sections.csv').open('w',newline='') as raw,(
          folder/'connection-turns.csv').open('w',newline='') as peak:
        w=csv.writer(raw,lineterminator='\n')
        out=csv.writer(peak,lineterminator='\n')
        w.writerow(('patch','side','x','z','y08','triangle08','y09','triangle09','dy',
                    'signed_turn08_deg','signed_turn09_deg'))
        out.writerow(('patch','side','band','fixed_axis','at_mm','start','end','chord_mm',
                      'peak_deg08','location08','peak_deg09','location09'))

        def write(patch,side,axis,pos,fixed,x,z,baselab,newlab,n,zones):
            u,k=baselab
            v,j=newlab
            if min(np.nanmin(u),np.nanmin(v))<50. or np.any((k<0)|(j<0)):
                raise ValueError('Missing anterior profile')
            a,b=turn(u,n),turn(v,n)
            for row in zip(x,z,u,k,v,j,v-u,a,b):
                x0,z0,y0,f0,y1,f1,d,r,s=row
                w.writerow([patch,side,x0,z0,number(y0),f0,number(y1),f1,number(d),number(r),number(s)])
            for name,low,high in zones:
                active=np.flatnonzero((pos>=low)&(pos<=high))
                if not np.isfinite(a[active]).all() or not np.isfinite(b[active]).all():
                    raise ValueError('Chord overhang')
                i=active[np.argmax(abs(a[active]))]
                j=active[np.argmax(abs(b[active]))]
                out.writerow([patch,side,name,axis,fixed,low,high,n*.5,number(abs(a[i])),
                              pos[i],number(abs(b[j])),pos[j]])

        for sign,side in [(1.,'R'),(-1.,'L')]:
            u=profiles[side,'08'];v=profiles[side,'09']
            for z,stop in HEIGHTS:
                x=np.arange(10.,stop+.01,.5)
                write('H02.arch',side,'Z',x,z,sign*x,np.full_like(x,z),u.pick(z,x),v.pick(z,x),6,
                      [('medial',13.,stop-3.)])
        # -1.15 is the authored F01 mental midline, not a reflected surface.
        x=-1.15+np.arange(-30.,30.01,5.)
        z=np.arange(1466.,1528.01,.5)
        samples=[]
        for version in ('08','09'):
            l=profiles['R',version]
            samples.append(tuple(map(np.array,zip(*(l.pick(h,x) for h in z)))))
        for j,x0 in enumerate(x):
            side='M' if j==6 else 'L' if j<6 else 'R'
            src,dst=[(u[:,j],k[:,j]) for u,k in samples]
            write('H05.chin',side,'X',z,x0,np.full_like(z,x0),z,src,dst,10,ZONES)


def stats(a,b):
    return dict(n=len(a),over90_before=int((a>90.).sum()),over90_after=int((b>90.).sum()),
                new_above90=int(((a<=90.)&(b>90.)).sum()),
                now_below90=int(((a>90.)&(b<=90.)).sum()),
                angle08_median_max=np.quantile(a,[.5,1.]).tolist(),
                angle09_median_max=np.quantile(b,[.5,1.]).tolist())


def bends(p,q,t,ids,briefs=False):
    active=np.zeros(len(p),bool)
    active[ids]=True
    moved=active[t].any(1)
    ring=active.copy()
    ring[t[moved].ravel()]=True
    fi=np.flatnonzero(ring[t].any(1))
    tri=t[fi]
    e=np.stack((tri,tri[:,[1,2,0]]),axis=2).reshape(-1,2)
    key=e.min(1)*np.int64(len(p))+e.max(1)
    order=np.argsort(key)
    match=np.flatnonzero(np.diff(key[order])==0)
    a,b=order[match]//3,order[match+1]//3
    mask=moved[fi[a]]|moved[fi[b]]
    a,b=a[mask],b[mask]
    uv=e[order[match[mask]]]
    if int(moved[fi[a]].sum()+moved[fi[b]].sum())!=3*int(moved.sum()):
        raise ValueError('Missing adjacent face')
    def measure(y):
        n,area=normals(y,tri)
        return np.rad2deg(np.arccos(np.clip((n[a]*n[b]).sum(1),-1.,1.)))
    r,s=measure(p),measure(q)
    result={'adjacent_to_changed_faces':stats(r,s)}
    show=(r>90.)|(s>90.)
    if briefs:
        # An outer edge has one front triangle and one closure triangle.
        n=len(p)//2
        outside=(tri<n).all(1)
        roll=(outside[a]!=outside[b])&active[uv].all(1)
        result['outer_to_closure']=stats(r[roll],s[roll])
        result['min_outer_inner_mm']=float(np.linalg.norm(q[ids]-q[ids+n],axis=1).min())
        result['inner_panel_exact']=bool(np.array_equal(q[n:],p[n:]))
        show|=roll
    else:
        roll=np.zeros(len(a),bool)
    result['max_offset_mm']=float(np.linalg.norm((q-p)[ids],axis=1).max())
    rows=[]
    for j in np.flatnonzero(show):
        i,k=uv[j]
        rows.append((i,k,fi[a[j]],fi[b[j]],int(roll[j]),number(np.linalg.norm(p[i]-p[k])),
                     number(np.linalg.norm(q[i]-q[k])),number(r[j]),number(s[j])))
    return result,rows


def main(folder):
    before,after=load(folder)
    profiles(folder,before,after)
    data={'version':'DV01-09','scope':'Affected triangles and all their edge neighbours, native mm.',
          'edge_export':'Any angle above 90 degrees, and paired active outer to closure edges.'}
    with np.load(folder/'connection-layer.npz',allow_pickle=False) as rec,(
            folder/'connection-edges.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('frame','group','vertex0','vertex1','triangle0','triangle1','outer_to_closure',
                    'length08_mm','length09_mm','angle08_deg','angle09_deg'))
        for frame,suffix in enumerate(('','_A'),1):
            result={}
            for part in ('H02.canthus','H02.arch','H05.chin','C01.leg'):
                name='Briefs' if part=='C01.leg' else 'Body'
                tag=name+suffix
                t=before[name+'_T']
                ids=rec[name+'_ids'][rec[part+'_rows']]
                report,rows=bends(before[tag],after[tag],t,ids,name=='Briefs')
                for row in rows:w.writerow([frame,part,*row])
                result[part]=report
                print(frame,part,report)
            data[str(frame)]=result
    (folder/'connection-bends.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    main(ap.parse_args().folder)
