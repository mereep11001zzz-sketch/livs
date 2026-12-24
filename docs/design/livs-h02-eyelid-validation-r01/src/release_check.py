"""Compare two actual animations; check unchanged zones and evaluate all new states."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from release import *
from examine import classify_motion

def sample(sc,t):
    sc.frame_set(int(t),subframe=t-int(t))
    dg=bpy.context.evaluated_depsgraph_get()
    return extract(sc.objects['H02.Surface'].evaluated_get(dg)),dg

def check(src,dest,out,quick,glide=False):
    out.mkdir(exist_ok=True,parents=True)
    raw=[]
    folds=[]
    ports=[]
    touched={'H02.Surface','Lift.L','Lift.R','UpperPlate.L','UpperPlate.R'}
    for p in SUBJECTS:
        name=p+'-mono'
        timeline=sorted(set([f for f,*_ in trajectory(p)] + [i/2 for i in range(2,193)]))
        prior=list(csv.DictReader((ROOT/'data/scene'/(name+'-times.csv')).open()))
        assert len(timeline)==len(prior)
        if quick:
            timeline=[1,12,13,14,15,17,37,63,96]
        before=load_source(src/(name+'.blend'))
        base=manifest(before)
        samples=[sample(before,t)[0] for t in timeline]
        sc=load_source(dest/(name+'.blend'))
        compare=assert_same(base,manifest(sc),touched)
        bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
        _,ix,eyes=pair(p,'mono')
        allowed=np.zeros(len(samples[0]),dtype=bool)
        start=7 if glide else 10
        allowed[ix[:,start:29,1:FINE//2]]=True
        fs=chart_faces(ix)
        prev=None
        cache={}
        for n,(t,old) in enumerate(zip(timeline,samples)):
            if not quick:
                assert digest(old)==prior[n]['mesh']
            v,dg=sample(sc,t)
            sha=digest(v)
            b,y,pitch=state(p,t)
            drive=classify_motion(sc,v,ix,eyes,b,y,pitch)
            err=norm(v-old)
            unchanged=np.array_equal(v[~allowed],old[~allowed])
            assert unchanged and (b>(0. if glide else .5) or digest(old)==sha)
            integer=t==int(t)
            step=dec(norm(prev-v).max()) if integer and prev is not None else None
            if integer:
                prev=v
            if sha not in cache:
                tree=bv(v,fs)
                status=contact(v,ix,eyes,b>.99999,tree,fs)
                status.update(surface(v,ix))
                cache[sha]=status
                if sha!=digest(old) or t in (1,37,63):
                    for ring,(s,e) in zip(ix,eyes.items()):
                        g={k:mesh_data(sc.objects[k+'.'+s].evaluated_get(dg)) for k in
                           ('UpperPlate','LowerPlate','Pad','Lift','Orbit','Lashes','Brow')}
                        a=inside(g,tree)
                        h=strands(g,tree,e)
                        u,f=g['UpperPlate']
                        top=bv(u,f)
                        a['upper_skin']=len(tree.overlap(top))
                        a['upper_lower']=len(top.overlap(bv(*g['LowerPlate'])))
                        a['upper_self']=sum(1 for i,j in top.overlap(top) if i<j and set(f[i]).isdisjoint(f[j]))
                        bad=[k for k,x in a.items() if x and k not in ('lift_root_pairs','dock_mm')]
                        gap=dec(min(top.find_nearest(e['center'])[-1],
                                    bv(*g['Lift']).find_nearest(e['center'])[-1])-e['radius'])
                        if gap<-.005 or a['dock_mm']>.001: bad.append('reserve')
                        if h['body_pairs'] or h['brow_pad_crossings'] or h['root_max_mm']>.001: bad.append('groom')
                        ports.append(dict(subject=p,frame=dec(t),side=s,mesh=sha,**a,**h,min_support_gap=gap,issues=' '.join(bad)))
                        if bad: print('FLAG',p,t,s,bad,flush=True)
            row=dict(subject=p,frame=dec(t),**drive,comparison=compare,before=digest(old),after=sha,
                     local_delta_mm=dec(err.max()),other_delta_mm=dec(err[~allowed].max()),
                     rim_delta_mm=dec(err[ix[:,:6]].max()),frame_step_mm=step,**cache[sha])
            if t==14:
                for ring,s in zip(ix,SIDES):
                    for key,G in [('focus',old),('glide' if glide else 'release',v)]:
                        folds+=fold_trace(p,14,s,key,G[ring])
            raw.append(row)
            if not row['valid_contact'] or row['zero_tri'] or row['rotation_error_deg']>.001:
                print('ALERT',p,t,row['self_pairs'],row['min_globe_mm'],flush=True)
        for f,rows in [('times',raw),('trace',folds),('changed-support',ports)]:
            writecsv(out/(f+'.csv'),rows)
        rr=[r for r in raw if r['subject']==p]
        print('ACTION',p,len(rr),'changed',sum(r['before']!=r['after'] for r in rr),'contacts',sum(r['valid_contact'] for r in rr),
              'other',max(r['other_delta_mm'] for r in rr),'rim',max(r['rim_delta_mm'] for r in rr),
              'max_motion',max(r['frame_step_mm'] or 0 for r in rr),'support_issues',sum(bool(x['issues']) for x in ports if x['subject']==p),flush=True)
        del samples

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    check(*map(Path,args[:3]),quick='quick' in args,glide='glide' in args)
