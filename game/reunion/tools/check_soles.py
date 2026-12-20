"""Evaluate deformed foot vertices from the game's actual skinning matrices.

Call with the identical release GLB and walk-M01.json / walk-F01.json written by LIVS.
Coordinates in the report use metres except fields carrying mm or degrees.
"""
from pathlib import Path
import numpy as np
import sys, json, hashlib, argparse, struct

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read_feet(p):
    b=p.read_bytes()
    jl=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+jl])
    buf=memoryview(b)[28+jl:]
    def accessor(i):
        a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]
        dim={'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1}[a['type']]
        dtype=np.dtype({5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}[a['componentType']])
        off=v.get('byteOffset',0)+a.get('byteOffset',0)
        stride=v.get('byteStride',dim*dtype.itemsize)
        data=np.ndarray((a['count'],dim),dtype=dtype,buffer=buf,offset=off,strides=(stride,dtype.itemsize))
        if a.get('normalized'):return data.astype(float)/np.iinfo(dtype).max
        return data
    body=next(n for n in doc['nodes'] if n['name']=='Body')
    names=[doc['nodes'][q]['name'] for q in doc['skins'][body['skin']]['joints']]
    surfaces=doc['meshes'][body['mesh']]['primitives']
    verts,joints,weights=[np.concatenate([accessor(obj['attributes'][part]) for obj in surfaces],axis=0) for part in ('POSITION','JOINTS_0','WEIGHTS_0')]
    out={}
    for sign,side in ((1,'L'),(-1,'R')):
        k=(verts[:,1]<.103)&(sign*verts[:,0]>.01)
        P=verts[k].astype(float)
        J=joints[k]
        W=weights[k]
        W=W/W.sum(axis=1,keepdims=True)
        parts={}
        for i in np.unique(J[W>0]):
            w=(W*(J==i)).sum(axis=1)
            live=w>0
            parts[names[i]]=(live,np.column_stack((P[live],np.ones(live.sum())))*w[live,None])
        out[side]=(P,parts)
    return out

def stats(pairs):
    if not pairs:return {'count':0}
    arr=np.array(pairs)
    i=int(np.argmax(arr[:,0]))
    return {'count':len(pairs),'max_mm':round(float(arr[i,0]),4),'max_frame':int(arr[i,1]),'p95_mm':round(float(np.percentile(arr[:,0],95)),4)}

def analyze(asset,capture,save,verbose=False):
    info=json.loads(capture.read_text(encoding='utf8'))
    frames=info['frames']
    report={'asset':asset.name,'asset_sha256':sha(asset),'capture':capture.name,'capture_sha256':sha(capture),
            'mode':info['mode'],'build':info['build'],'frame_count':len(frames),'stats':info.get('metrics',{}),
            'states':sorted(set(f['state'] for f in frames)),'stride_m':frames[110]['stride'],
            'horizontal_travel_m':frames[-1]['distance'],'final_pose':frames[-1]['state'],
            'method':'Actual glTF Body skin, y<103 mm in rest, same vertex on 2 consecutive frames. Support when the solver reports load. Floor band -2..+2 mm. Horizontal displacement at 60 Hz. Straight = ticks 95 to 398, pivot = ticks 42 to 94 and 406 to 453. Window widths 1 tick and entire interval of each grounded vertex.'}
    all_min=[]
    for side,(P,parts) in read_feet(asset).items():
        samples=[];angles=[];contacts=[]
        for i,f in enumerate(frames):
            Q=np.zeros_like(P)
            for name,(valid,wp) in parts.items():
                Q[valid]+=wp@np.array(f['bones'][name])
            samples.append(Q*1000)
            angles.append(f[side]['knee'])
            contacts.append(f[side]['support'])
        T=np.asarray(samples)
        floor=T[:,:,1].min(axis=1)
        all_min.append(floor)
        step=np.hypot(*np.diff(T[:,:,[0,2]],axis=0).transpose(2,0,1))
        near=np.abs(T[:,:,1])<=2.0
        contact=np.asarray(contacts)
        same=near[1:]&near[:-1]
        both=contact[1:]&contact[:-1]
        crossing=contact[1:]|contact[:-1]
        peak=np.where(same,step,0).max(axis=1)
        pivot_limited=[i for i,f in enumerate(frames) if f[side]['pivot_limit'] and f[side]['support']]
        if verbose:
            print(side,'limited',pivot_limited[:70])
            for ix in np.argsort(-(peak*both))[:7]:
                i=int(ix)+1;f=frames[i]
                print(i,round(peak[ix],2),'mm',round(f[side]['knee'],2), f['state'],round(f['yaw'],2),np.round(f[side]['target'],3).tolist(),f['swing'],round(f['phase'],2))
        d={'foot_vertices':len(P),'min_floor_mm':round(float(floor.min()),4),'stance_max_floor_mm':round(float(max(floor[contact])),4),
           'peak_lift_mm':round(float(floor.max()),4),'knee_deg':[round(min(angles),3),round(max(angles),3)],'limited_support_count':len(pivot_limited)}
        d['all_contact_1tick']=stats([(peak[i],i+1) for i in range(len(peak)) if same[i].any() and crossing[i]])
        d['support_1tick']=stats([(peak[i],i+1) for i in range(len(peak)) if same[i].any() and both[i]])
        d['steady_1tick']=stats([(peak[i],i+1) for i in range(len(peak)) if same[i].any() and both[i] and 95<=i+1<=398])
        d['pivot_1tick']=stats([(peak[i],i+1) for i in range(len(peak)) if same[i].any() and both[i] and (42<=i+1<=94 or 406<=i+1<=453)])
        start=T[0].copy();slip=[];steady=[]
        for i in range(1,len(frames)):
            keep=same[i-1] & both[i-1]
            start[~keep]=T[i,~keep]
            if np.any(keep):
                dxz=np.linalg.norm((T[i,keep]-start[keep])[:,[0,2]],axis=1)
                slip.append((dxz.max(),i))
                if 95<=i<=398:steady.append((dxz.max(),i))
        d['support_interval']=stats(slip);d['steady_interval']=stats(steady)
        report[side]=d
    report['highest_lowest_sole_mm']=round(float(np.min(all_min,axis=0).max()),4)
    report['lowest_sole_mm']=round(float(np.min(all_min)),4)
    report['positive_knees']=all(report[side]['knee_deg'][0]>0 for side in ('L','R'))
    report['state_sequence_ok']=report['states']==['Idle','Start','Stop','Walk'] and report['final_pose']=='Idle'
    print(asset.name, report['mode'], 'floor min/max',report['lowest_sole_mm'],report['highest_lowest_sole_mm'],'travel',round(report['horizontal_travel_m'],3))
    for side in ('L','R'):
        d=report[side]
        print(side, 'knee',d['knee_deg'],'max mm/frame (support including turns / steady)',d['support_1tick']['max_mm'],d['steady_1tick']['max_mm'],'max mm/support (all / steady)',d['support_interval']['max_mm'],d['steady_interval']['max_mm'])
    save.parent.mkdir(parents=True,exist_ok=True)
    save.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('asset',type=Path);ap.add_argument('capture',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--detail',action='store_true')
    a=ap.parse_args()
    result=analyze(a.asset,a.capture,a.out,a.detail)
    if not result['positive_knees'] or not result['state_sequence_ok']:
        raise SystemExit(1)
