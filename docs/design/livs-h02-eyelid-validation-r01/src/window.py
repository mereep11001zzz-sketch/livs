"""Track the same real eyelid during re-opening. Distinguish displacement, edge occlusion and window effects."""
from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hood import load_source,writecsv,crease,dec,SUBJECTS,SIDES,build_tree,np,digest,pair
from release_check import sample

def scan(tree,probe,n):
    x=probe['x']
    z0=probe['z_margin']
    zs=np.arange(z0+.30,probe['z_fold']+2.0001,.05)
    zs=np.r_[z0+.20,z0+.25,zs]  # Keep every original ray, add just two lower samples.
    hit=[tree.ray_cast((x,-100.,z),(0.,1.,0.)) for z in zs]
    depth=np.array([-h[0][1] for h in hit])
    band=np.array([(h[2]//n)%97 for h in hit])
    values=.5*(depth[20:]+depth[:-20])-depth[10:-10]
    idx=np.argmax(abs(np.diff(depth)))
    return [dict(height=dec(zs[j+10]-z0),depth=dec(values[j]),at_start=int(j==m),
                 center_band=int(band[j+10]),above_band=int(band[j+20]),below_band=int(band[j]),
                 step_height=dec(zs[idx]-z0),step_mm=dec(depth[idx+1]-depth[idx]),
                 step_from=int(band[idx]),step_to=int(band[idx+1]))
            for m in (0,2,4) for j in [m+np.argmax(values[m:])]]

def audit(src,out):
    out.mkdir(exist_ok=True,parents=True)
    with (out/'valleys.csv').open() as f:
        archived={(r['subject'],r['trial'],int(r['frame']),r['side'],int(r['t_pct'])):r for r in csv.DictReader(f)}
    summary=[]
    detail=[]
    for p,end in zip(SUBJECTS,(23,24)):
        ix=pair(p,'mono')[1]
        assert ix.shape==(2,98,256)
        frames=sorted(set(range(9,25))|{end-j/8 for j in range(17)})
        base={}
        for variant in ('focus','glide'):
            sc=load_source(src/variant/(p+'-mono.blend'))
            prev=None
            for tick in frames:
                v,_=sample(sc,tick)
                tree,_=build_tree(v,ix)
                for ring,side in zip(ix,SIDES):
                    upper=v[ring[:30,:129]]
                    step=None if prev is None else dec(np.linalg.norm(upper-prev[ring[:30,:129]],axis=-1).max())
                    tags=dict(subject=p,trial=variant,frame=dec(tick),side=side)
                    if variant=='focus':
                        base[tick,side]=crease(v[ring],tree)
                    recs=[[],[],[]]
                    for probe in base[tick,side]:
                        pc=probe['t_pct']
                        results=scan(tree,probe,ix.shape[2])
                        if tick==int(tick):
                            before=archived[p,variant,tick,side,pc]
                            assert results[1]['depth']==float(before['outer_dip_mm'])
                            assert abs(results[1]['height']+probe['z_margin']-float(before['at_z']))<.000002
                        for a,r in zip(recs,results):
                            a.append(r)
                        detail.append(dict(**tags,t_pct=pc,near=results[0]['depth'],far=results[2]['depth'],**results[1]))
                    for floor,group in zip((.7,.8,.9),recs):
                        heights=[r['depth'] for r in group]
                        summary.append(dict(**tags,first_center_mm=floor,median=dec(np.median(heights)),
                            mean=dec(np.mean(heights)),max_mm=max(heights),over_030=sum(x>.30 for x in heights),
                            at_start=sum(r['at_start'] for r in group),
                            prior_frames=None if prev is None else dec(tick-last),upper_step_mm=step,mesh=digest(v)))
                prev=v
                last=tick
            print('WINDOW',p,variant,len(frames),'samples per eye',flush=True)
            writecsv(out/'window.csv',summary)
            writecsv(out/'station.csv',detail)
    assert len(summary)==720 and len(detail)==14640
    print('WINDOW',len(summary),'rows',len(detail),'meridians',len(archived)*2//3,'original stations reproduced')

if __name__=='__main__':
    audit(*map(Path,sys.argv[sys.argv.index('--')+1:]))
