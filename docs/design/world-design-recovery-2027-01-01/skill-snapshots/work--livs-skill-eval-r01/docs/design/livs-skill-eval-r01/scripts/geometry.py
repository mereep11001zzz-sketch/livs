"""Independent shape tests. No fitting, alignment or reference-to-worker geometry transfer."""
import math
import json
from pathlib import Path as P
import numpy as np
from scipy.ndimage import gaussian_filter1d, binary_erosion, distance_transform_edt
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

BASE=P(__file__).resolve().parents[1]
CFG=json.loads((BASE/'inputs/form/cameras.json').read_text())
HIDDEN=json.loads((BASE/'judge/form/hidden.json').read_text())
VIEWS={**CFG['views'],**HIDDEN}
LEVELS=(6.271,23.047,40.123,54.317,65.177,80.431,94.157,101.293,108.117,113.547,124.113,132.311)
COLLAR=LEVELS[7:10]
PORT=65.177
PITCH=.125
N=int(CFG['orthographic_width_mm']/PITCH)
CENTER=np.array(CFG['center_mm'])

def load_mesh(path):
    if P(path).stat().st_size>48_000_000:
        raise ValueError('mesh exceeds capture contract')
    raw=json.loads(P(path).read_text())
    v=np.asarray(raw['mm'],dtype=float)
    f=np.asarray(raw['triangles'])
    if not (4<=len(v)<=175000 and 4<=len(f)<=350000 and v.shape==(len(v),3) and f.shape==(len(f),3)):
        raise ValueError('mesh dimensions outside contract')
    if f.dtype.kind not in 'iu' or f.min()<0 or f.max()>=len(v) or not np.isfinite(v).all() or abs(v).max()>1000:
        raise ValueError('invalid index or coordinate')
    return v,f.astype(np.int64)

def topology(v,f):
    corners=v[f]
    edges=f[:,[0,1,1,2,2,0]].reshape(-1,2)
    a,b=edges.T
    lo,hi=np.minimum(a,b),np.maximum(a,b)
    ids,idx,n=np.unique(lo*len(v)+hi,return_inverse=True,return_counts=True)
    unbalanced=np.bincount(idx.ravel(),weights=np.where(a<b,1,-1))
    graph=csr_matrix((np.ones(len(a)),(a,b)),shape=(len(v),len(v)))
    cc=connected_components(graph,directed=False,return_labels=False)
    normals=np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0])
    area2=np.linalg.norm(normals,axis=1)
    vol=float(np.sum(normals*corners[:,0])/6)
    result=dict(components=int(cc),boundary_edges=int((n==1).sum()),nonmanifold_edges=int((n>2).sum()),
        flipped_shared_edges=int(((n==2)&(unbalanced!=0)).sum()),degenerate=int((area2<1e-10).sum()),
        isolated=int(len(v)-len(np.unique(f))),signed_volume_mm3=vol,
        euler=int(len(v)-len(ids)+len(f)),vertices=len(v),triangles=len(f))
    result['valid']=bool(cc==1 and not any(result[k] for k in
        ('boundary_edges','nonmanifold_edges','flipped_shared_edges','degenerate','isolated')) and vol>0 and result['euler']==2)
    return result

def axes(w):
    w=np.array(w,dtype=float)
    w/=np.linalg.norm(w)
    u=np.cross([0,0,1],w)
    u/=np.linalg.norm(u)
    v=np.cross(w,u)
    return np.array([u,v,w])

def project(v,f,w):
    xy=((v-CENTER)@axes(w)[:2].T)*[1/PITCH,-1/PITCH]+N/2
    if xy.min()<0 or xy.max()>=N:
        raise ValueError('outside calibrated film')
    coords=np.floor(xy).astype(np.int32)[f].reshape(len(f),6)
    canvas=Image.new('L',(N,N),0)
    d=ImageDraw.Draw(canvas)
    for p in coords.tolist():
        d.polygon(p,fill=1)
    return np.asarray(canvas,dtype=bool)

def silhouette(ref,test):
    ref_edge=ref ^ binary_erosion(ref)
    test_edge=test ^ binary_erosion(test)
    if not (ref_edge.any() and test_edge.any()):
        raise ValueError('empty image')
    dist=np.r_[distance_transform_edt(~ref_edge)[test_edge],distance_transform_edt(~test_edge)[ref_edge]]*PITCH
    return dict(iou=float((ref&test).sum()/(ref|test).sum()),
          p95_mm=float(np.percentile(dist,95)),mean_mm=float(dist.mean()),max_mm=float(dist.max()),
          added_mm2=float((test&~ref).sum()*PITCH**2),missing_mm2=float((ref&~test).sum()*PITCH**2))

def cut(v,f,z):
    """Linear edge-plane intersections connected by actual shared edge IDs, no radial assumption."""
    if np.any(abs(v[:,2]-z)<1e-9):
        raise ValueError('vertex on section, manual review required')
    high=v[:,2]>z
    num=high[f].sum(axis=1)
    active=f[(num>0)&(num<3)]
    if not len(active):
        raise ValueError('missing slice')
    segments=active[:,[0,1,1,2,2,0]].reshape(-1,2)
    a,b=segments.T
    segments=np.sort(segments[high[a]!=high[b]],axis=1)
    ab,ids=np.unique(segments,axis=0,return_inverse=True)
    x,y=v[ab[:,0]],v[ab[:,1]]
    points=x[:,:2]+((z-x[:,2])/(y[:,2]-x[:,2]))[:,None]*(y[:,:2]-x[:,:2])
    adj=[[]for p in points]
    for left,right in ids.reshape(-1,2):
        adj[left].append(right)
        adj[right].append(left)
    if not all(len(pair)==2 for pair in adj):
        raise ValueError('open or branching section')
    order=[0]
    prev=-1
    cur=0
    while len(order)<=len(points):
        a,b=adj[cur]
        prev,cur=cur,(b if a==prev else a)
        if cur==0:
            break
        order.append(cur)
    if cur!=0 or len(order)!=len(points):
        raise ValueError('multiple or invalid loops')
    poly=points[order]
    area=.5*np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))
    if area<0:
        poly=poly[::-1]
    return poly,abs(float(area))

def differential(poly):
    """Uniform arc-length samples and oriented planar derivatives at 1.25 mm smoothing."""
    loop=np.vstack([poly,poly[0]])
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(loop,axis=0),axis=1))]
    count=max(64,int(math.ceil(s[-1]/.16)))
    if count>50000 or s[-1]<.5:
        raise ValueError('abnormal slice perimeter')
    ds=s[-1]/count
    xy=np.column_stack([np.interp(np.arange(count)*ds,s,loop[:,i])for i in range(2)])
    smooth=gaussian_filter1d(xy,1.25/ds,mode='wrap',axis=0)
    d1=(np.roll(smooth,-1,axis=0)-np.roll(smooth,1,axis=0))/(2*ds)
    d2=(np.roll(smooth,-1,axis=0)+np.roll(smooth,1,axis=0)-2*smooth)/(ds*ds)
    speed=np.linalg.norm(d1,axis=1)
    if np.min(speed)<1e-6:
        raise ValueError('collapsed section tangent')
    tangent=d1/speed[:,None]
    curvature=(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0])/(speed**3)
    return xy,tangent,curvature

def compare_loop(ref,test):
    left,right=differential(ref),differential(test)
    rows=[]
    for (u,du,ku),(v,dv,kv) in ((left,right),(right,left)):
        distance,near=cKDTree(v).query(u)
        cos=np.clip(np.sum(du*dv[near],axis=1),-1,1)
        rows.append(np.column_stack([distance,np.degrees(np.arccos(cos)),np.abs(ku-kv[near])]))
    delta=np.vstack(rows)
    ext=lambda p:np.r_[p.min(axis=0),p.max(axis=0)]
    diff=ext(test)-ext(ref)
    return dict(p95_mm=float(np.percentile(delta[:,0],95)),mean_mm=float(delta[:,0].mean()),
       normal_deg=float(delta[:,1].mean()),curvature_per_mm=float(delta[:,2].mean()),
       x_min_delta_mm=float(diff[0]),y_min_delta_mm=float(diff[1]),x_max_delta_mm=float(diff[2]),y_max_delta_mm=float(diff[3]))

def front_y(poly,x):
    nxt=np.roll(poly,-1,axis=0)
    cross=(poly[:,0]>x)!=(nxt[:,0]>x)
    a,b=poly[cross],nxt[cross]
    if not len(a):
        raise ValueError('missing anterior section')
    t=(x-a[:,0])/(b[:,0]-a[:,0])
    return float(np.max(a[:,1]+t*(b[:,1]-a[:,1])))

def average(items,key):
    return float(np.mean([x[key]for x in items]))

class Assessor:
    def __init__(self,v,f):
        self.v,self.f=v,f
        self.images={key:project(v,f,w) for key,w in VIEWS.items()}
        self.slices={z:cut(v,f,z) for z in LEVELS}

    def measure(self,v,f):
        dims=np.ptp(v,axis=0)
        report={'topology':topology(v,f),'dimensions_mm':dims.tolist(),'z_min_mm':float(v[:,2].min()),
                'views':{},'sections':[],'manual_review':[],'summary':{},'gates':{}}
        gates=report['gates']
        gates['connected_closed']=report['topology']['valid']
        gates['dimensions']=bool((abs(dims-np.array([90.4,68.9,140]))<=1).all() and abs(report['z_min_mm'])<=.2)
        summary=report['summary']
        for name,w in VIEWS.items():
            try:
                mask=project(v,f,w)
                report['views'][name]=silhouette(self.images[name],mask)
            except ValueError as e:
                report['manual_review'].append([name,str(e)])
        for group,views,threshold,iou in [('public',CFG['views'],1.,.95),('hidden',HIDDEN,2.,.92)]:
            valid=[report['views'][view]for view in views if view in report['views']]
            if len(valid)==len(views):
                avg=average(valid,'p95_mm')
                summary[group+'_p95_mm']=avg
                summary[group+'_min_iou']=min(u['iou'] for u in valid)
                gates[group]=avg<=threshold and summary[group+'_min_iou']>=iou
            else:
                gates[group]=False
        marks=[]
        for z in LEVELS:
            ref,a0=self.slices[z]
            try:
                test,a1=cut(v,f,z)
                s=compare_loop(ref,test)
                marks.extend([abs(s[k]) for k in ('x_min_delta_mm','y_min_delta_mm','x_max_delta_mm','y_max_delta_mm')])
                report['sections'].append(dict(z_mm=z,ref_area_mm2=a0,test_area_mm2=a1,
                    relative_area_error=abs(a1/a0-1),**s))
                if z==PORT:
                    report['basin']=[dict(x_mm=x,reference_y_mm=front_y(ref,x),test_y_mm=front_y(test,x))
                                     for x in (5.,7.5,10.,12.5,15.)]
                    summary['basin_max_error_mm']=max(abs(p['reference_y_mm']-p['test_y_mm']) for p in report['basin'])
            except ValueError as e:
                report['manual_review'].append([z,str(e)])
        sections=report['sections']
        if len(sections)==len(LEVELS):
            summary.update(point_p95_mm=float(np.percentile(marks,95)),section_p95_mm=average(sections,'p95_mm'),
              normal_deg=average(sections,'normal_deg'),curvature_per_mm=average(sections,'curvature_per_mm'),
              collar_max_error=max(r['relative_area_error'] for r in sections if r['z_mm'] in COLLAR))
        for k,x in [('point_p95_mm',1.5),('section_p95_mm',2.5),('normal_deg',15.0),
                    ('curvature_per_mm',.045),('collar_max_error',.15),('basin_max_error_mm',3.)]:
            gates[k]=k in summary and summary[k]<=x
        report['geometry_pass']=all(gates.values()) and not report['manual_review']
        return report

def table(file,rows):
    import csv
    with file.open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0].keys()),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def persist(folder,report):
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'score.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    if report['views']:
        table(folder/'views.csv',[dict(name=name,**r)for name,r in report['views'].items()])
    if report['sections']:
        table(folder/'sections.csv',report['sections'])

if __name__=='__main__':
    import sys
    scorer=Assessor(*load_mesh(BASE/'judge/form/truth/mesh.json'))
    measured=scorer.measure(*load_mesh(sys.argv[1]))
    persist(P(sys.argv[2]),measured)
    print(measured['summary'],measured['gates'])
