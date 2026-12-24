"""Geometry audit of every evaluated Blender frame. No physics simulation in this file."""
import json, sys, hashlib, csv, math, os
from pathlib import Path as P
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from study import writecsv,sha
from gateway import CASES
norm=lambda v:np.linalg.norm(v,axis=-1)
dot=lambda a,b:(a*b).sum(axis=-1)

def triangles(f):
    return np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])
def segment(a,b,p):
    d=b-a
    u=np.clip(dot(p-a,d)/np.maximum(dot(d,d),1e-25),0.,1.)
    return norm(p-a-u[...,None]*d)
def tri_dist(tri,p):
    a,b,c=[tri[...,i,:] for i in range(3)]
    n=np.cross(b-a,c-a)
    inside=np.ones_like(dot(n,p-a),dtype=bool)
    for x,y in ((a,b),(b,c),(c,a)):
        inside&=dot(np.cross(y-x,p-x),n)>=0
    d=np.abs(dot(n,p-a))/np.maximum(norm(n),1e-18)
    return np.where(inside,d,np.minimum(np.minimum(segment(a,b,p),segment(b,c,p)),segment(c,a,p)))
def layer_gap(low,up,faces,split):
    # Exact closest point on a triangle for each opposite vertex. Vertical samples
    # additionally distinguish a clear sheet above from a sheet that passed through.
    a=faces[faces[:,0]<split]
    b=faces[faces[:,0]>=split]-split
    def closest(pts,tri):
        return tri_dist(tri[None],pts[:,None,:]).min()
    lower=low[a]
    upper=up[b]
    d=min(closest(up,lower),closest(low,upper))
    x,y=up[:,0:1],up[:,1:2]
    ax,ay,az=lower[:,0].T
    bx,by,bz=lower[:,1].T
    cx,cy,cz=lower[:,2].T
    det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    assert np.min(abs(det))>1e-8
    u=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/det
    v=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/det
    ok=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
    above=up[:,2:3]-(u*az+v*bz+(1-u-v)*cz)
    return d,above[ok].min(),np.count_nonzero(np.any(ok,axis=1))

def drape(v,f,step=.000125):
    # Union of projected triangles, not a convex hull. Pixel centers approximate area.
    res=int(round(.36/step));c=res//2
    points=np.rint(v[:,:2]/step).astype(int)+c
    assert points.min()>=0 and points.max()<res
    image=Image.new('L',(res,res))
    draw=ImageDraw.Draw(image)
    for tri in points[f].tolist():draw.polygon([tuple(p) for p in tri],fill=1)
    mask=np.asarray(image)
    kd=(mask.sum()*step**2-math.pi*.09**2)/(math.pi*(.15**2-.09**2))
    theta=np.linspace(0,2*math.pi,720,endpoint=False)[:,None]
    r=np.arange(.080,.175,step)[None,:]
    x=np.rint(c+np.cos(theta)*r/step).astype(int)
    y=np.rint(c+np.sin(theta)*r/step).astype(int)
    rho=np.max(mask[y,x]*r,axis=1)
    smooth=gaussian_filter1d(rho,sigma=6,mode='wrap')
    peaks,_=find_peaks(np.tile(smooth,3),prominence=.002,distance=24)
    lobes=int(((peaks>=720)&(peaks<1440)).sum())
    return kd,lobes
def curv(q):
    tangent=np.diff(q,axis=-2)
    u=tangent/np.maximum(norm(tangent)[...,None],1e-12)
    angles=np.arccos(np.clip(dot(u[...,1:,:],u[...,:-1,:]),-1,1))
    arc=norm(tangent).sum(axis=-1)
    return arc,angles.sum(axis=-1)/arc

def guides(v):
    return v.reshape(*v.shape[:-2],4,25,2,3).mean(-2)
def followers(q,info):
    u=np.linspace(1,1.5,25)
    curves=[]
    for r in info['Followers']:
        j=r['guide_id']-101
        a,b=r['uv']
        root=np.array([.48*(a-.5),.09*(b-.5),.52])
        offset=root-np.array(info['roots'][j]['rest'][0])
        curves.append(q[j]+u[:,None]*offset)
    return np.array(curves)
def guide_gap(v,center,r):
    return segment(v[...,:-1,:],v[...,1:,:],center).min(axis=-1)-r
def disk_gap(v,faces):
    # Upper bound on the minimum over piecewise planar faces, complemented by BVH.
    tri=v[faces]
    samples=np.concatenate([v,tri.mean(1),((tri+np.roll(tri,-1,axis=1))*.5).reshape(-1,3)])
    d=np.column_stack([norm(samples[:,:2])-.09,np.abs(samples[:,2]-.09)-.09])
    return np.min(norm(np.maximum(d,0))+np.minimum(0,d.max(1)))
def clean(row):
    return {k:float(f'{v:.10g}') if isinstance(v,(np.floating,float)) else v for k,v in row.items()}
def run(folder):
    raw=folder/'raw'
    frames=[];fibers=[];hashes=[];summary=[];ablation=[];rawlogs=[]
    banks={}
    for case in CASES:
        c=folder/'contract'/f'{case}.json'
        spec=json.loads(c.read_text())
        logs=[json.loads((raw/f'{case}.{stage}.json').read_text()) for stage in ('build','reopen','repeat')]
        for stage in ['build','reopen','repeat']:
            log=(folder/'logs'/f'{case}.{stage}.log').read_text().replace(str(folder),'$LAB')
            rawlogs.append('===== '+case+' '+stage+' =====\n'+log.strip())
        assert logs[0]['is_baked'] and logs[1]['is_baked'] and not logs[2]['is_baked']
        assert all(r['sha256']==logs[0]['sha256'] for r in logs)
        assert sha(raw/f'{case}.f32')==logs[0]['sha256']
        v=np.fromfile(raw/f'{case}.f32',dtype='<f4').astype(float).reshape(61,-1,3)
        banks[case]=v
        assert np.isfinite(v).all() and np.allclose(v[0],spec['rest'],atol=1e-7,rtol=0)
        f=triangles(np.array(spec['faces']))
        edges=np.array(spec['edges'])
        L=norm(v[:,edges[:,0]]-v[:,edges[:,1]])
        strain=L/L[0]-1
        E=spec['cloth']['mass']*np.square(np.diff(v,axis=0)*30).sum(axis=(1,2))*.5
        pins=spec['pins'];split=spec['split']
        records=[]
        for frame,verts in enumerate(v):
            d=logs[0]['details'][frame]
            sig=[l['details'][frame]['hash'] for l in logs]
            assert len(set(sig))==1 and sig[0]==hashlib.sha256(verts.astype('<f4').tobytes()).hexdigest()
            assert all(l['details'][frame]['hits']==d['hits'] for l in logs)
            hashes.append(dict(case=case,frame=frame+1,build=sig[0],reopen=sig[1],repeat=sig[2]))
            pin_err=norm(verts[pins]-v[0,pins]-[d.get('shift',0),0,0]).max() if pins else 0.
            row=dict(case=case,frame=frame+1,t_s=frame/30,eval_ms=d['ms'],cache_ms=logs[1]['details'][frame]['ms'],
                     repeat_ms=logs[2]['details'][frame]['ms'],zmin_mm=verts[:,2].min()*1000,zmax_mm=verts[:,2].max()*1000,
                     peak_extension_pct=100*strain[frame].max(),compression_pct=-100*strain[frame].min(),
                     anchor_mm=1000*pin_err,kinetic_proxy_J=E[frame-1] if frame else 0.,
                     self_face_pairs=d['hits'][0],cross_layer_pairs=d['hits'][1],obstacle_pairs=d['hits'][2],
                     obstacle_gap_mm='',layer_vf_mm='',layer_z_mm='',covered_samples='',drape_Kd='',lobes='',
                     rim_drop_mm='',mean_drop_mm='',load_strain_pct='',load_curvature_m1='',
                     guide_bound_mm='',follower_bound_mm='',guide_root_mm='',follower_root_mm='',
                     follower_segment_gap_mm='',support_x_mm='',wind_setting='')
            if case.startswith('disk'):
                n=spec['grid'][0]
                edge=verts[np.array([k for k in range(n*n) if k%n in (0,n-1) or k//n in (0,n-1)])]
                kd,lobes=drape(verts,f)
                row.update(drape_Kd=kd,lobes=lobes,rim_drop_mm=1000*(.18-edge[:,2].min()),
                           mean_drop_mm=1000*(.18-edge[:,2].mean()),obstacle_gap_mm=1000*disk_gap(verts,f))
            if case.startswith('pin'):
                center=np.array(spec['support']['center'])
                row['obstacle_gap_mm']=1000*(tri_dist(verts[f],center).min()-spec['support']['r'])
            if split:
                dist,signed,num=layer_gap(verts[:split],verts[split:],f,split)
                row.update(layer_vf_mm=dist*1000,layer_z_mm=signed*1000,covered_samples=num)
            if case in ('warp','weft'):
                q=verts.reshape(17,7,3).transpose(1,0,2)
                arc,k=curv(q)
                row.update(load_strain_pct=100*(arc.mean()/.32-1),load_curvature_m1=k.mean())
            if case.startswith('hair'):
                q=guides(verts)
                center=np.array(spec['support']['center']);r=spec['support']['r']
                gaps=guide_gap(q,center,r)
                follower_gap=guide_gap(followers(q,spec),center,r)
                assert max(abs(d['Guides_gap_m']-gaps.min()),abs(d['Followers_gap_m']-follower_gap.min()))<1e-6
                if frame==0:assert d['Followers_gap_m']>.004
                if case!='hair_free':assert d['Followers_gap_m']>.00025 and d['Guides_gap_m']>.00075
                for key in ('Guides_binding_m','Followers_binding_m','Guides_root_m','Followers_root_m'):
                    assert all(l['details'][frame][key]<1e-6 for l in logs)
                row.update(guide_bound_mm=d['Guides_binding_m']*1000,follower_bound_mm=d['Followers_binding_m']*1000,
                           guide_root_mm=d['Guides_root_m']*1000,follower_root_mm=d['Followers_root_m']*1000,
                           obstacle_gap_mm=1000*gaps.min(),follower_segment_gap_mm=1000*follower_gap.min(),
                           support_x_mm=d['shift']*1000,wind_setting=d['wind'])
                arc,k=curv(q)
                for j,root in enumerate(spec['roots']):
                    tangent=q[j,1]-q[j,0]
                    r0=guides(v[0])[j]
                    ref=r0[1]-r0[0]
                    err=math.degrees(math.acos(np.clip(dot(tangent,ref)/(norm(tangent)*norm(ref)),-1,1)))
                    fibers.append(clean(dict(case=case,frame=frame+1,id=root['id'],name=root['label'],t_s=frame/30,
                        rest_mm=root['length']*1000,arc_mm=arc[j]*1000,delta_pct=100*(arc[j]/root['length']-1),
                        chord_mm=1000*norm(q[j,-1]-q[j,0]),mean_turn_per_m=k[j],root_tangent_deg=err,gap_mm=gaps[j]*1000,
                        root_x_mm=q[j,0,0]*1000,tip_x_mm=q[j,-1,0]*1000,tip_y_mm=q[j,-1,1]*1000,tip_z_mm=q[j,-1,2]*1000)))
            if frame==0:
                assert not any(d['hits'])
                assert row['obstacle_gap_mm']=='' or row['obstacle_gap_mm']>4
                if split:assert row['layer_z_mm']>12
            assert pin_err<1.e-6
            records.append(clean(row))
        frames+=records
        def take(key,op):
            a=[q[key] for q in records if q[key]!='']
            return op(a) if a else ''
        summary.append(clean(dict(case=case,frames=len(records),points=v.shape[1],asset_sha256=sha(folder/'assets'/f'{case}.blend'),
            contract_sha256=sha(c),trajectory_f32_sha256=logs[0]['sha256'],reopened_identical=logs[1]['byte_equal'],
            regenerated_identical=logs[2]['byte_equal'],eval_total_ms=take('eval_ms',sum),eval_p95_ms=take('eval_ms',lambda a:np.percentile(a,95)),
            peak_extension_pct=take('peak_extension_pct',max),peak_anchor_mm=take('anchor_mm',max),
            max_self_pairs=take('self_face_pairs',max),max_obstacle_pairs=take('obstacle_pairs',max),
            min_obstacle_gap_mm=take('obstacle_gap_mm',min),min_layer_z_mm=take('layer_z_mm',min),
            min_vf_mm=take('layer_vf_mm',min),min_follower_gap_mm=take('follower_segment_gap_mm',min),
            last_kd=records[-1]['drape_Kd'],last_lobes=records[-1]['lobes'],last_drop_mm=records[-1]['mean_drop_mm'],
            last_load_pct=records[-1]['load_strain_pct'],last_K_proxy_J=records[-1]['kinetic_proxy_J'])))
    def diff(a,b):return norm(guides(banks[a])[:,:,-1]-guides(banks[b])[:,:,-1])*1000
    for control in ('hair_calm','hair_free'):
        delta=diff('hair',control)
        for j in range(4):
            x=delta[:,j]
            ablation.append(clean(dict(control=control,id=101+j,first_delta_gt_001mm=int(np.argmax(x>.01)+1) if max(x)>.01 else '',
                                  peak_delta_mm=x.max(),peak_frame=int(x.argmax()+1),end_delta_mm=x[-1])))
    evidence=folder/'evidence'
    for name,rows in [('blender',frames),('guides',fibers),('frame_hashes',hashes),('authoring',summary),('hair_controls',ablation)]:
        writecsv(evidence/(name+'.csv'),rows)
    (evidence/'blender.log').write_text('\n'.join(rawlogs)+'\n')
    print('AUDIT',len(frames),'frames,',len(fibers),'guide rows. Initial states clear. All sample hashes match three ways.')
if __name__=='__main__':run(P(sys.argv[1]).resolve())
