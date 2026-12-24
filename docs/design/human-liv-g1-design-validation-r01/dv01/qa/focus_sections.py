"""R08 to R09 supplementary cuts chosen AFTER the shape edits. Keep the blind spots of the original plan.

The new plane origin is locked to the old surface, never to a remeasured
point on the newer surface. All intersections use the audited triangles.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import numpy as np
from span_sections import DV, PLAN, SHIFT, geometry, meta, digest, Mesh, slice_axis, store, json_save
from correspondence import support, compile_kernel, transport
from cut import table

PAIR=('r08','r09')


def reference(p,fr,layer,v,w):
    specs={}
    def record(name,label,index,span,view,mode='sagittal',neighbors=()):
        ids=np.atleast_1d(index).astype(int)
        c=v[ids].mean(0)
        u=np.array([0.,1.,0.])
        up=np.array([0.,0.,1.])
        s=1 if c[0]>0 else -1
        if mode=='edge':
            assert len(ids)==2
            # U projects anterior or outward, V follows the section.
            tangent=v[ids[1]]-v[ids[0]]
            n=tangent/np.linalg.norm(tangent)
            guess=u if layer=='Body' else np.array([s,0.,0.])
            u=guess-n*(n@guess)
            assert np.linalg.norm(u)>.2
            u/=np.linalg.norm(u)
            up=np.cross(n,u)
            if up[2]<0:
                up=-up
        elif mode=='oblique':
            u=np.array([s,1.,0.])/np.sqrt(2.)
        elif mode=='lateral':
            u=np.array([s,0.,0.])
        else:
            assert mode=='sagittal'
        basis=np.array([u,up,np.cross(u,up)])
        assert np.allclose(basis@basis.T,np.eye(3)) and np.isclose(np.linalg.det(basis),1.)
        specs[name]=dict(frame=fr,layer=layer,source_ids=ids.tolist(),label=label,mode=mode,view=view,
                         center=c.tolist(),u=u.tolist(),v=up.tolist(),n=basis[2].tolist(),
                         half_u=span/2,half_z=span*.5*412/531,span=span,neighbors=list(neighbors))
    if p=='M01':
        x,y,z=v.T
        delta=np.linalg.norm(v-w,axis=1)
        def largest(mask):
            keep=np.flatnonzero(mask)
            vertex=keep[np.argmax(delta[keep])]
            assert delta[vertex]>0
            return vertex
        if fr==1:
            for sign,side,part in [(1,'R','右'),(-1,'L','左')]:
                k=largest((x*sign>9)&(x*sign<15)&(z>1678)&(z<1690)&(y>106))
                record('orbit.'+side,'目頭と鼻根・本人'+part,k,32,'eyes','sagittal',('Eye.'+side,))
            k=largest((abs(x)<4)&(z>1638)&(z<1646)&(y>149))
            record('tip','鼻柱の下から上唇',k,41,'nose')
            k=largest((x>12)&(x<35)&(z>1572)&(z<1595)&(y>115))
            record('chin','右口角の下から顎',k,61,'nose','oblique')
        # Same vertex in both poses. Both positions come from R08.
        assert np.linalg.norm(w[132581]-v[132581])>3.
        record('axilla'+str(fr),'胸から右脇・'+('立位' if fr==1 else 'A ポーズ'),
               132581,125,'shoulder_R','oblique')
    elif layer=='Body':
        record('brow','右の眉頭から鼻根',652240,45,'eyes')
        record('outer.R','右目尻の強い折れ',[750372,750361],4,'eyes','edge',('Eye.R',))
        record('outer.L','左目尻の強い折れ',[482143,482142],4,'eyes','edge',('Eye.L',))
        record('chin','下唇の下から顎',615403,50,'nose')
    else:
        # Distinguish the largest inward displacement from the newly steep
        # short edge at the other side. Adjacent Body is never a garment.
        record('hem.L','左脚口・外側',18055,12,'pelvis','lateral',('Body',))
        record('hem.R','右脚口・後ろの折れ',[19524,19523],8,'leg_R_back','edge',('Body',))
    return specs


def cuts(coords,triangles,planes):
    result={}
    for key,pl in planes.items():
        u=np.array([pl[k] for k in ('u','v','n')])
        x,y,z=u@pl['center']
        result[key]=slice_axis(Mesh(np.ascontiguousarray(coords@u.T),triangles),z+SHIFT,(x,y))
    return result


def run(cache,dest,pid,kernel):
    docs=[meta(pid,r) for r in PAIR]
    assert docs[0]['cameras_sha256']==docs[1]['cameras_sha256']
    out=dest/pid
    out.mkdir(exist_ok=True,parents=True)
    layout={}
    arrays={}
    report=[]
    for fr,layer in ([(1,'Body'),(2,'Body')] if pid=='M01' else [(1,'Body'),(1,'Briefs')]):
        (v,t),(w,tw)=[geometry(cache,d,fr,layer) for d in docs]
        assert np.array_equal(t,tw)
        a=reference(pid,fr,layer,v,w)
        for key,pl in a.items():
            if len(pl['source_ids'])==2:
                i,j=pl['source_ids']
                assert np.count_nonzero((t==i).any(1)&(t==j).any(1))==2
        layout.update(a)
        raw=cuts(v,t,a)
        updated=cuts(w,t,a)
        for name in a:
            arrays[name+'_r08_'+layer]=raw[name]
            arrays[name+'_r09_'+layer]=updated[name]
            for neighbor in a[name]['neighbors']:
                mesh=geometry(cache,docs[1],fr,neighbor)
                arrays[name+'_r09_'+neighbor]=cuts(*mesh,{name:a[name]})[name]
        n0=support(kernel,v,t)[1]
        n1=support(kernel,w,t)[1]
        class Group(dict):
            @property
            def files(self):
                return list(self)
        for name,packet,stats in transport(v,w,t,n0,n1,a,Group(raw)):
            arrays[name+'_transfer']=packet
            report.append(dict(person=pid,frame=fr,layer=layer,section=name,**stats))
        print(pid,fr,layer,len(a),flush=True)
    assert len(report)==len(layout)==6 and {r['section'] for r in report}==set(layout)
    table(out/'motion.csv',report)
    path=out/'sections.npz'
    np.savez_compressed(path,**arrays)
    with np.load(path,allow_pickle=False) as f:
        assert all(np.array_equal(f[k],v,equal_nan=True) for k,v in arrays.items())
    json_save(out/'plan.json',dict(person=pid,revisions=list(PAIR),selection='after R09 edit',
             study=[d['blend_sha256'] for d in docs],cameras=docs[0]['cameras_sha256'],
             motion=digest(out/'motion.csv'),shapes=digest(path),origin_shift_on_n_mm=SHIFT,
             planes=layout))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('--root',type=Path,default=PLAN/'focus')
    ap.add_argument('--people',nargs='+',default=['M01','F01'])
    opts=ap.parse_args()
    with TemporaryDirectory() as tmp:
        kernel=compile_kernel(tmp)
        for pid in opts.people:
            run(opts.cache,opts.root,pid,kernel)
