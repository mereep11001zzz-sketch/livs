"""Cross-revision horizontal cuts at fixed world positions, plus local vertical profiles.

Run with Python in dv01 after span_sections.py. The output suffices for plotting
the shoulders, face and leg traces without keeping the large horizontal caches.
"""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import shutil
import numpy as np
from arc_probe import compile_kernel, both, highest, SOURCE
from span_sections import PLAN, SHIFT, unpack, meta, readj, digest, json_save
from cut import table

SCALES=(1,2,5,10)


def record(cache,folder,pid,revision,planfile):
    src=cache/pid/revision
    index=readj(src/'sections.json')
    m=meta(pid,revision)
    assert index['person']==pid and index['revision']==revision
    assert index['study_sha256']==m['blend_sha256'] and index['plan_sha256']==digest(planfile)
    assert index['vertical_normal_shift_mm']==SHIFT and index['unit']=='mm'
    copies=folder/revision
    copies.mkdir(exist_ok=True,parents=True)
    for f,names in index['frames'].items():
        assert names.keys()==m['frames'][f].keys()
        for name,p in names.items():
            for key in ('vertices','triangles'):
                assert p['mesh'][key]==m['frames'][f][name][key]
            for axis in ['horizontal','vertical']:
                q=p[axis]
                assert q['file']==f+'-'+name+'-'+axis+'.npz'
                fn=src/q['file']
                assert digest(fn)==q['sha256']
                if axis=='vertical':
                    shutil.copyfile(fn,copies/fn.name)
                    assert digest(copies/fn.name)==q['sha256']
    shutil.copyfile(src/'sections.json',copies/'sections.json')
    return src,index


def curves(k,plan,z,first,second):
    widths=plan['stations_mm']
    result=both(k,first,second,widths,plan['arc_step_at_most_mm'])
    row=dict(z_mm=z,loops_a=len(first),loops_b=len(second),
             same_loop_count=len(first)==len(second),queries=sum(p['queries'] for p in result.values()),
             sampled_max_mm=max((p['furthest_mm'] for p in result.values()),default=''))
    for width in widths:
        info=highest(result,width) if result else {}
        prefix='w%d_'%width
        for field in ('rms_mm','arc_mm','targets_in_arc','direction','loop_source',
                      'loop_target','loop_length_mm','arc_peak_mm','spacing_mm'):
            row[prefix+field]=info.get(field,'')
        for key in ('location','foot'):
            for value,axis in zip(info.get(key,['','']),'xy'):
                row[prefix+key+'_'+axis+'_mm']=value
    return row


def nominal_windows(plan,f,profile):
    indexed={r['z_mm']:r for r in profile}
    for name,win in plan['frames'][f]['windows'].items():
        data=[indexed[z] for z in win['z_mm'] if z in indexed]
        if not data:
            continue
        active=[r for r in data if r['queries']]
        row=dict(span=name,center_z_mm=win['anchor_z'],first_z_mm=win['z_mm'][0],
                 last_z_mm=win['z_mm'][-1],nominal_planes=len(win['z_mm']),seen=len(data),
                 paired=len(active),loop_count_changes=sum(not a['same_loop_count'] for a in data))
        assert row['nominal_planes']==45
        for width in plan['stations_mm']:
            key='w%d_'%width
            peak=max(active,key=lambda r:r[key+'rms_mm'],default={})
            for field in ('rms_mm','targets_in_arc','direction','location_x_mm','location_y_mm','arc_peak_mm'):
                row[key+field]=peak.get(key+field,'')
            row[key+'z_mm']=peak.get('z_mm','')
        yield row


def profile(lines,levels,delta):
    # At each V a half-open crossing rule counts every intersection of the
    # section, including its hidden side. Select the largest U within the fixed
    # window. This is a geometric trace, not a guarantee of front visibility.
    hits=np.zeros(len(levels),np.int32)
    outer=np.full(len(levels),-np.inf)
    group=np.full(len(levels),-1,np.int32)
    for loop,p in enumerate(lines):
        q=np.roll(p,-1,axis=0)
        for a,b in zip(p,q):
            if a[1]==b[1]:
                continue
            i,j=np.searchsorted(levels, sorted([a[1],b[1]]))
            if i==j:
                continue
            ids=np.arange(i,j)
            u=a[0]+(b[0]-a[0])*((levels[ids]-a[1])/(b[1]-a[1]))
            within=abs(u)<=delta
            hits[ids[within]]+=1
            choose=within&(outer[ids]<u)
            outer[ids[choose]]=u[choose]
            group[ids[choose]]=loop
    outer[group<0]=np.nan
    return np.column_stack([outer,hits,group])


def turn(trace,step,radius):
    # Signed angle and curvature from three actual points. Skip gaps, loop
    # switches and a changed number of local intersections inside the stencil.
    gap=round(radius/step)
    assert gap*step==radius
    dt=np.lib.stride_tricks.sliding_window_view(trace[:,0],2*gap+1)
    tags=np.lib.stride_tricks.sliding_window_view(trace[:,1:],2*gap+1,axis=0)
    valid=np.isfinite(dt).all(axis=1)&(np.ptp(tags,axis=2)==0).all(axis=1)
    left=dt[:,gap]-dt[:,0]
    right=dt[:,-1]-dt[:,gap]
    normal=-np.degrees(np.arctan2(left+right,2*radius))
    delta=np.degrees(np.arctan2(right,radius)-np.arctan2(left,radius))
    curve=2*radius*(right-left)/(np.hypot(left,radius)*np.hypot(right,radius)*np.hypot(left+right,2*radius))
    out=np.full((len(trace),3),np.nan)
    out[gap:-gap][valid]=np.c_[normal,delta,curve][valid]
    return out


def effect(values,z):
    good=np.flatnonzero(np.isfinite(values))
    if not len(good):
        return 0,'','',''
    loc=good[np.argmax(abs(values[good]))]
    return len(good),float(values[loc]),float(z[loc]),float(np.sqrt(np.mean(np.square(values[good]))))


def traces(lines,pl,step):
    z=np.arange(-pl['half_z'],pl['half_z']+step/2,step)
    a,b=[profile(v,z,pl['half_u']) for v in lines]
    diff=b[:,0]-a[:,0]
    all_rows=[z[:,None],a,b,diff[:,None]]
    fields=['V_mm','U_a_mm','hits_a','loop_a','U_b_mm','hits_b','loop_b','delta_U_mm']
    n,du,dz,rms=effect(diff,z)
    row=dict(zone=pl['zone'],side=pl['side'],samples=len(z),both=n,
             only_one=int((np.isfinite(a[:,0])^np.isfinite(b[:,0])).sum()),
             hit_count_changes=int((a[:,1]!=b[:,1]).sum()),
             peak_delta_U_mm=du,at_V_mm=dz,rms_U_mm=rms)
    for radius in SCALES:
        turns=[]
        for sub,name in ((a,'a'),(b,'b')):
            arr=turn(sub,step,radius)
            turns.append(arr)
            fields.extend([f'{attr}_{name}_{radius}mm' for attr in ['normal_deg','turn_deg','curvature_per_mm']])
            all_rows.append(arr)
        for i,field in enumerate(['normal_deg','turn_deg','curvature_per_mm']):
            count,worst,at,rms=effect(turns[1][:,i]-turns[0][:,i],z)
            key=f'{radius}mm_'
            row[key+'valid']=count
            row[key+field+'_delta']=worst
            row[key+field+'_at_V']=at
            row[key+field+'_rms']=rms
    return np.column_stack(all_rows),fields,row


def compare(cache,folder,pid,before,after,k):
    folder=folder/pid
    planfile=PLAN/(pid+'-plan.json')
    plan=readj(planfile)
    assert plan['person']==pid and before!=after
    inputs=[record(cache,folder,pid,r,planfile) for r in (before,after)]
    n=plan['z_count']
    horizontal=[];spans=[];vertical=[];samples={}
    for f,frame in plan['frames'].items():
        one,two=[index['frames'][f] for _,index in inputs]
        assert one.keys()==two.keys()
        for name in sorted(one):
            key=dict(person=pid,frame=f,layer=name)
            for axis in ('horizontal','vertical'):
                with ExitStack() as stack:
                    a,b=[stack.enter_context(np.load(path/index['frames'][f][name][axis]['file'],
                                                       allow_pickle=False)) for path,index in inputs]
                    def layer(z):
                        return [unpack(arc,z) if z in arc else [] for arc in (a,b)]
                    keys=set(a)|set(b)
                    if axis=='horizontal':
                        rows=[]
                        for id_ in sorted(map(int,keys)):
                            assert 0<=id_<n
                            z=round(plan['z_start_mm']+plan['z_step_mm']*id_,2)
                            r=curves(k,plan,z,*layer(str(id_)))
                            rows.append({**key,'index':id_,**r})
                        if name=='Body':
                            assert len(rows)==n
                        horizontal.extend(rows)
                        spans.extend({**key,**w} for w in nominal_windows(plan,f,rows))
                    else:
                        for id_ in sorted(keys):
                            pl=frame['sections'][id_]
                            arr,fields,row=traces(layer(id_),pl,plan['probe_z_step_mm'])
                            index=f+'_'+name+'_'+id_
                            if row['only_one'] or row['both'] or row['hit_count_changes']:
                                vertical.append({**key,'section':id_,'trace':index,**row})
                                samples[index]=arr
            print(pid,f,name,len(horizontal),len(spans),len(vertical),flush=True)
    table(folder/'horizontal.csv',horizontal)
    table(folder/'spans.csv',spans)
    table(folder/'vertical.csv',vertical)
    np.savez_compressed(folder/'traces.npz',**samples)
    with np.load(folder/'traces.npz',allow_pickle=False) as pack:
        for r in vertical:
            recovered=pack[r['trace']]
            assert recovered.shape==(r['samples'],len(fields))
            assert np.array_equal(recovered,samples[r['trace']],equal_nan=True)
    json_save(folder/'trace-index.json',dict(person=pid,a=before,b=after,trace_columns=fields,
              scales_mm=SCALES,kernel=digest(SOURCE),plan=digest(planfile),planes=len(horizontal),
              windows=len(spans),profiles=len(vertical),traces=digest(folder/'traces.npz'),
              inputs=[digest(folder/r/'sections.json') for r in (before,after)]))


def test():
    z=np.arange(-5,5.1,.5)
    # A second loop only on the upper right; the near loop must switch.
    p=np.array([[-2.,-6.],[3.,-6.],[3.,6.],[-2.,6.]])
    t=profile([p,p*.25+[5.,3.]],z,10.)
    assert (t[:12,0]==3).all() and t[16,0]==5.75 and t[16,1]==4
    assert np.isnan(turn(t,.5,1)[13]).all()
    r=18.
    u=np.sqrt(r*r-z*z)
    arc=turn(np.c_[u,z*0+1,z*0],.5,2)
    assert np.isclose(arc[10,0],0) and np.max(abs(arc[4:-4,2]+1/r))<1e-10


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('people',nargs='+',choices=['M01','F01'])
    ap.add_argument('--pair',nargs=2,default=('r07','r08'))
    args=ap.parse_args()
    test()
    with TemporaryDirectory() as tmp:
        kernel=compile_kernel(tmp)
        for pid in args.people:
            compare(args.cache,args.folder,pid,*args.pair,kernel)
