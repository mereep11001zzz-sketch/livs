"""Corroborate the intermediate-state trials over a common visible field."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hood import records,load_source,writecsv,dip,crease,dec,SUBJECTS,SIDES,build_tree,np,extract,digest,pair,bpy
from release_check import sample

def compare(before,intermediate,final,out,ticks=(1,11,12,13,14,17,20,96)):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    overview=[]
    for p in SUBJECTS:
        ix=pair(p,'mono')[1]
        ref={}
        base={}
        for name,source in [('focus',before),('release',intermediate),('glide',final)]:
            sc=load_source(source/(p+'-mono.blend'))
            for t in ticks:
                v,_=sample(sc,t)
                if t in (1,96):
                    if t==1 and name=='focus':
                        rest=digest(v)
                    assert digest(v)==rest
                if t==14:
                    if name=='release':
                        expected=digest(v)
                    if name=='glide':
                        assert digest(v)==expected
                tree,_=build_tree(v,ix)
                for ring,side in zip(ix,SIDES):
                    meridians=crease(v[ring],tree)
                    if name=='focus':
                        ref[t,side]=[(station['x'],station['z_margin'],station['z_fold']) for station in meridians]
                    # Common ray positions and height bounds independent of sliding fold marker.
                    probe=[]
                    for actual,(x,z0,z1) in zip(meridians,ref[t,side]):
                        assert actual['z_margin']==z0 and abs(actual['x']-x)<=.00001
                        probe.append(dict(t_pct=actual['t_pct'],x=x,z_margin=z0,z_fold=z1,
                                          current_z=actual['z_fold'],marker_visible=actual['visible']))
                    results=list(dip(probe,tree))
                    deepest=max(results,key=lambda x:x['outer_dip_mm'])
                    prefix=dict(subject=p,trial=name,frame=t,side=side)
                    rows.extend(dict(**prefix,**r) for r in results)
                    med=dec(np.median([r['outer_dip_mm'] for r in results]))
                    if name=='focus':
                        base[t,side]=med
                    overview.append(dict(**prefix,samples=len(results),median=med,max_dip=deepest['outer_dip_mm'],
                                         max_pct=deepest['t_pct'],delta_from_focus=dec(med-base[t,side]),
                                         marker_count=sum(r['marker_visible'] for r in results),mesh=digest(v)))
                print('DIP',p,name,t,*[r['median'] for r in overview[-2:]],flush=True)
            writecsv(out/'interval.csv',overview)
            writecsv(out/'valleys.csv',rows)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[-1]=='blink':
        compare(*map(Path,args[:-1]),ticks=range(9,25))
    else:
        compare(*map(Path,args))
