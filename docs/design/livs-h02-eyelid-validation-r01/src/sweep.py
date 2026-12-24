"""Run in Blender. Independent checks of nominal geometry, angular decimation and closure."""
from pathlib import Path
import sys, itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import *

def variants():
    for rec,cfg in STUDY['recipes'].items():
        yield rec,cfg
    for k,(_,lo,hi) in STUDY['controls'].items():
        for label,val in [('lo',lo),('hi',hi)]:
            yield k+'-'+label,{k:val}

def lod_error(lo,hi):
    # Quick and full have the very same angular samples at even indices.
    direct=norm(hi[:,::2]-lo)
    error=norm(hi[:,1::2]-(lo+np.roll(lo,-1,1))*.5)
    return dec(direct.max()),dec(error[0].max()),dec(error[:band(45)].max()),dec(error.max())

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    checks=[]
    measurements=[]
    profiles=[]
    failures=[]
    for person in SUBJECTS:
        baseline,id0,_=pair(person)
        for label,recipe in variants():
            stamp=time.monotonic()
            try:
                closed=recipe.get('E31')==1
                points,ids,eyes=pair(person,recipe)
                detailed=time.monotonic()-stamp
                t0=time.monotonic()
                small,index,loweyes=pair(person,recipe,n=QUICK)
                quick=time.monotonic()-t0
                tree,fs=build_tree(points,ids)
                row=dict(subject=person,case=label,cfg=json.dumps(recipe,separators=(',',':')),
                         mesh=digest(points),far_identical=int(np.array_equal(far_fields(points,ids),far_fields(baseline,id0))),
                         fine_ms=dec(detailed*1000),preview_ms=dec(quick*1000))
                a=contact(points,ids,eyes,closed,tree,fs)
                b=surface(points,ids)
                low=contact(small,index,loweyes,closed)
                meta=dict(preview_contact=low['valid_contact'],preview_self=low['self_pairs'],preview_min_mm=low['min_globe_mm'])
                forced={key:value for key,value in recipe.items() if key!='E31'}
                c=a if closed else contact(*pair(person,forced,blink=1.),True)
                checks.append({**row,**a,**b,**meta,'closure_valid':c['valid_contact'],'closure_self':c['self_pairs'],'closure_gap':c['min_globe_mm']})
                for j,(side,eye) in enumerate(eyes.items()):
                    hi=points[ids[j]]
                    lo=small[index[j]]
                    common,outline,inner,allerr=lod_error(lo,hi)
                    summ,curve=summarize(eye,hi,tree)
                    solids=layers(eye,hi)
                    vols={key+'_mm3':dec(signed_volume(*solids[key])) for key in ['UpperPlate','LowerPlate','Pad']}
                    tag=dict(subject=person,case=label,side=side)
                    measurements.append({**tag,**summ,**vols,'same_ids_mm':common,'outline_error_mm':outline,
                                         'inner_interp_mm':inner,'max_interp_mm':allerr,
                                         'side_sha':digest(hi),'same_as_base':int(np.array_equal(hi,baseline[id0[j]]))})
                    if label in STUDY['recipes'] or label[:3] in ('E13','E14','E15','E16','E17'):
                        profiles.extend([{**tag,**pt} for pt in curve])
                warning=not (a['valid_contact'] and low['valid_contact'] and c['valid_contact'] and row['far_identical']
                    and not b['zero_tri'] and b['outer_angle_deg']<=20 and b['outer_backfaces']==0)
                print('SWEEP',person,label,'inspect' if warning else 'within',a['min_globe_mm'],a['self_pairs'],low['self_pairs'],
                      c['self_pairs'],b['outer_angle_deg'],b['outer_backfaces'],row['far_identical'],dec(time.monotonic()-stamp),flush=True)
            except ValueError as exc:
                failures.append(dict(subject=person,case=label,error=str(exc)))
                print('FAILED',person,label,exc,flush=True)
        for file,rows in [('sweep',checks),('eyes',measurements),('width-curves',profiles)]:
            writecsv(out/(file+'.csv'),rows)
        writejson(out/'exceptions.json',failures)
    print('CASES',len(checks),'EYES',len(measurements),'PROFILES',len(profiles),'EXCEPTIONS',len(failures))

if __name__=='__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]))
