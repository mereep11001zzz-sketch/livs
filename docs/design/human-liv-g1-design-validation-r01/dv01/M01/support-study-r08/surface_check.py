"""同じ第7稿での試案を再実行し、採った面が第8稿にそのまま入ったか確認する。
2つの対角を含む法線の回転角は第7稿への退行の目安。曲率の優劣ではない。
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
import support_release as release
import support_views as views
from brow_release import read,validate
from brow_control import digest
from verify import polygons
from ocular import clearance
from forms import at
from anatomy import ARM,LEG


def frame(scene,index):
    scene.frame_set(index)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    return {k:scene.objects[k].evaluated_get(dg) for k in ('Body','Trunks','Eye.R','Eye.L')}


def vertex(mesh):
    return read(mesh.vertices)


def identity(obs):
    result={}
    for key,obj in obs.items():
        m=obj.data
        if key=='Body':
            validate(m)
        result[key]={
            'co':digest(vertex(m)),'index':digest(read(m.loops,'vertex_index',1,'i4')),
            'start':digest(read(m.polygons,'loop_start',1,'i4')),
            'material':digest(read(m.polygons,'material_index',1,'i4')),
        }
        if key=='Body':
            result[key]['clay']=digest(read(m.attributes['Clay'].data,'value',1))
    return result


def compare_parts(first,now,scope):
    assert first.keys()==now.keys()
    for key,fields in first.items():
        for attr,v in fields.items():
            if attr=='co' and key in scope:
                continue
            assert v==now[key][attr],(key,attr)


def normals(vertices,idx):
    a,b,c=(vertices[idx[:,k]] for k in range(3))
    return np.cross(b-a,c-a)


def angles(before,after,m):
    moved=(after!=before).any(axis=1)
    q,t=polygons(m)
    q=q[moved[q].any(axis=1)]
    t=t[moved[t].any(axis=1)]
    biggest=-1.
    amin,amax=2.,0.
    count=fail=attention=0
    for indices in (t,q[:,[0,1,2]],q[:,[0,2,3]],q[:,[1,2,3]],q[:,[1,3,0]]):
        for i in range(0,len(indices),65536):
            part=indices[i:i+65536]
            a=normals(before,part)
            b=normals(after,part)
            l=np.linalg.norm(a,axis=1)
            r=np.linalg.norm(b,axis=1)
            assert min(l.min(),r.min())>0.
            cosine=np.einsum('ij,ij->i',a,b)/(l*r)
            scale=r/l
            a0=float(scale.min())
            a1=float(scale.max())
            amin=min(amin,a0)
            amax=max(amax,a1)
            count+=len(part)
            j=np.argmin(cosine)
            angle=float(np.degrees(np.arccos(np.clip(cosine[j],-1.,1.))))
            if angle>biggest:
                biggest=angle
                location=after[part[j]].mean(axis=0).round(6).tolist()
                peak=part[j].tolist()
            attention+=int(np.sum((cosine<.5)|(scale<.5)|(scale>2.)))
            fail+=int(np.sum(cosine<=0.))
    assert fail==0
    return dict(vertices_moved=int(moved.sum()),triangles=count,turn_ge90=fail,
                check_gt60_or_scale_outside_half_double=attention,area_ratio=[amin,amax],
                peak_deg=biggest,peak_vertices=peak,peak_center_mm=location)


def volume(p,m):
    m.calc_loop_triangles()
    t=read(m.loop_triangles,'vertices',3,'i4')
    v=0.
    for i in range(0,len(t),65536):
        k=t[i:i+65536]
        v+=float(np.sum(np.einsum('ij,ij->i',p[k[:,0]],normals(p,k))))
    return v/6000.


def ray(body,origin,direction,component):
    vec=Vector(direction).normalized()
    ok,p,n,idx=body.ray_cast(Vector(origin)*.001,vec,distance=1.)
    if not ok:
        raise ValueError(('no hit',origin,direction))
    return float(p[component]*1000.),int(idx)


def lines(obs,index,head,dest):
    m=obs['Body']
    records={}
    def arc(name,t,origins,direction,col):
        rows=np.array([ray(m,q,direction,col) for q in origins])
        records[name]=np.column_stack([t,rows])
    for side,s in (('R',1.),('L',-1.)):
        if head:
            # 目頭から額、鼻から口輪。+Y の手前の体表まで。眼裂は検査対象外。
            for x in (0,6,9,12,16,19,23,29,36,44,53):
                z=np.arange(1570.,1740.1,.5)
                arc(side+'_face'+str(x),z,[(x*s,215.,h) for h in z],(0,-1,0),1)
            for z in (1614,1624,1636,1642,1646,1649,1653,1657,1663,1670,1698,1704):
                x=np.arange(0.,59.1,.25)
                arc(side+'_slice'+str(z),x,[(i*s,215.,z) for i in x],(0,-1,0),1)
            # 顎下で Y+Z の値を固定し、前下方から垂直に当てる。
            for x in (0,9,18,26,34,42,50):
                u=np.arange(-38.,60.1,.5)
                arc(side+'_jaw'+str(x),u,[(x*s,189.+t*.5,1455.+t*.5) for t in u],(0,-1,1),1)
                row=records[side+'_jaw'+str(x)]
                row[:,1]=(row[:,1]*2.-u-178.)/np.sqrt(2.)
                row[:,0]/=np.sqrt(2.)
        elif index==1:
            # それぞれの中心線と横方向比率に沿い、前後から表面を交差。
            for prefix,table,z in (
                 ('arm',ARM,np.arange(916.,1388.01,2.)),
                 ('leg',LEG,np.arange(136.,772.01,2.))):
                cx,w,_,_=at(z,table)
                for label,f in (('inner',-.42),('mid',0.),('outer',.42)):
                    x=(cx+f*w)*s
                    for k,j in [('ant',1.),('post',-1.)]:
                        arc(f'{side}_{prefix}_{k}_{label}',z,list(zip(x,np.full(len(z),230.*j),z)),(0,-j,0),1)
            z=np.arange(1180.,1400.1,2.)
            arc(side+'_cap',z,[(s*430.,5.,h) for h in z],(-s,0,0),0)
            z=np.arange(975.,1420.1,2.)
            for x in (22,71,115):
                for label,j in [('ant',1.),('post',-1.)]:
                    arc(f'{side}_core_{label}{x}',z,[(s*x,j*230.,h) for h in z],(0,-j,0),1)
            z=np.arange(130.,494.1,2.)
            arc(side+'_outerleg',z,[(s*340.,0.,h) for h in z],(-s,0,0),0)
            # 下着の前後は身体と同じ線で別の最前点を記録。
            saved=m
            m=obs['Trunks']
            for x in (67,126):
                for label,j in [('ant',1.),('post',-1.)]:
                    z=np.arange(781.,1007.1,1.)
                    arc(f'{side}_fabric_{label}{x}',z,[(s*x,j*230.,h) for h in z],(0,-j,0),1)
            m=saved
        else:
            z=np.arange(1245.,1400.1,2.)
            arc(side+'_capA',z,[(s*540.,4.,h) for h in z],(-s,0,0),0)
            x=np.arange(155.,276.1,1.)
            arc(side+'_shoulderA',x,[(s*t,8.,1645.) for t in x],(0,0,-1),2)
    file=('face' if head else 'pose'+str(index))+'-cuts.npz'
    np.savez_compressed(dest/file,**records)
    return records


def save_json(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def eye_check(base,scene,dest,reference):
    from orbit_audit import cast_art
    from orbit_rays import sample
    assert json.loads((base/'r06'/'cameras.json').read_text())['art_head']==json.loads((base/'r07'/'cameras.json').read_text())['art_head']
    hit=cast_art(base,scene,dest)
    sample(scene,dest)
    q={}
    with np.load(dest/'orbit-rays.npz') as rays,np.load(reference/'art-hit.npz') as old:
        for side in ('R','L'):
            a=rays[side]
            wall=a[:,:,1]-a[:,:,5]
            eye_spacing=a[:,:,5]-a[:,:,6]
            diff=hit[side][:,:,0]!=old[side][:,:,0]
            target=hit[side][:,:,0]>=0.
            q[side]=dict(perspective_samples=diff.size,eye_exposed=int(target.sum()),
                         eye_class_changed=int(diff.sum()),
                         body_polygon_changed=int(np.sum(hit[side][:,:,1]!=old[side][:,:,1])),
                         orthographic_samples=wall.size,wall_measured=int(np.isfinite(wall).sum()),
                         min_cover_y_mm=float(np.nanmin(wall)),min_surface_gap_y_mm=float(np.nanmin(eye_spacing)))
    return q


def step(base,root,code,old,ids):
    dest=root/code
    dest.mkdir(exist_ok=True)
    final=code=='R08'
    if final:
        bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'source.blend'),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        assert scene['revision']==release.REVISION
    else:
        scene=views.launch(base)
        if code!='R07':
            edit=release.edit(scene,base,code,dest)
            assert edit==json.loads((HERE/code/'edit.json').read_text())
    head=code[0]!='P'
    body=code[0]!='H'
    report={}
    for i in (1,2):
        obs=frame(scene,i)
        parts=identity(obs)
        key=str(i)
        out=report[key]={'identity':parts}
        if code=='R07':
            ids[i]=parts
        compare_parts(ids[i],parts,('Body','Trunks') if body else ('Body',))
        if head and i==1:
            out['eyes']=eye_check(base,scene,dest,root/'R07')
            lines(obs,1,True,dest)
        if body:
            lines(obs,i,False,dest)
        for name in ('Body','Trunks'):
            m=obs[name].data
            p=vertex(m).astype('f8')*1.e3
            if code=='R07':
                old[i,name]=p
            rec=out[name]={'cm3':volume(p,m)}
            check=name=='Body' or body
            if code!='R07' and check:
                rec.update(angles(old[i,name],p,m))
            if name=='Body' and head:
                q,t=polygons(m)
                for j,n in ((1.,'Eye.R'),(-1.,'Eye.L')):
                    lower=clearance(p,q,t,j,vertex(obs[n].data).astype('f8')*1.e3)
                    assert lower>.08
                    rec[n]=lower
            if final and name=='Body':
                base_p=old[i,name]
                for title,mask in (
                    ('hands',(abs(old[1,name][:,0])>226.)&(old[1,name][:,2]<=903.)),
                    ('feet',base_p[:,2]<=111.),('crown',base_p[:,2]>=1747.)):
                    assert np.array_equal(base_p[mask],p[mask])
                    rec[title+'_unchanged']=int(mask.sum())
                assert abs(p[:,2].max()-1800.)<.005 and abs(p[:,2].min())<.005
        print('CHECK',code,i,flush=True)
    save_json(dest/'geometry.json',report)
    return report


def same(a,b):
    with np.load(a,allow_pickle=False) as p,np.load(b,allow_pickle=False) as q:
        assert p.files==q.files
        for key in p.files:
            assert np.array_equal(p[key],q[key],equal_nan=True),(a,b,key)


def main(r07,result):
    base=Path(r07).resolve()
    root=Path(result).resolve()
    root.mkdir(parents=True,exist_ok=True)
    # 当時の光源と眼の検査プログラムを使用。生成物やモデルの取り込みは行わない。
    sys.path.append(str(base/'orbit-study-r07'))
    old={}
    ids={}
    rec={}
    for code in ('R07','HA','HB','HC','HD','PA','PB','PC','R08'):
        rec[code]=step(base,root,code,old,ids)
    h,p=release.DESIGN.split('+')
    for src,files in ((h,('face-cuts','art-hit','orbit-rays')),(p,('pose1-cuts','pose2-cuts'))):
        for stem in files:
            file=stem+'.npz'
            same(root/src/file,root/'R08'/file)
    joined={}
    for i in (1,2):
        q=frame(bpy.context.scene,i)
        one=vertex(q['Body'].data)
        before=(old[i,'Body']*.001).astype('f4')
        ids0=before[:,2]>1.5
        hp,pp=before.copy(),before.copy()
        hp[ids0]=one[ids0]
        pp[~ids0]=one[~ids0]
        assert digest(hp)==rec[h][str(i)]['identity']['Body']['co']
        assert digest(pp)==rec[p][str(i)]['identity']['Body']['co']
        assert rec[p][str(i)]['identity']['Trunks']==rec['R08'][str(i)]['identity']['Trunks']
        joined[str(i)]={'head':digest(hp),'body':digest(pp),'trunks':digest(vertex(q['Trunks'].data))}
    save_json(root/'joined.json',{'design':release.DESIGN,'base_sha256':views.ORIGINAL,
        'current_sha256':sha256((HERE.parent/'source.blend').read_bytes()).hexdigest(),
        'partition_z_mm':1500.,'same_trial_geometry':joined,'same_samples':True})
    print('SURFACE STUDY OK',flush=True)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
