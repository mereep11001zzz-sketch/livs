"""Reopen final copies, confirm scope of both edits, inspect real mesh pairs and verify the motion."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachments import *
from groom import HAIR,CARRIERS,assert_same
from examine import classify_motion

def scan(source,ledger,out,quick=False):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    reports=[]
    for file in sorted(source.glob('*.blend')):
        name=file.stem
        baseline=json.loads((ROOT/'data/scene'/(name+'-manifest.json')).read_text())
        middle=json.loads((ledger/(name+'-groom-only.json')).read_text())
        sc=load_source(file)
        end=manifest(sc)
        assert token(end)==token(json.loads((ledger/(name+'-manifest.json')).read_text()))
        p=sc['subject']
        _,ids,eyes=pair(p,json.loads(sc['input']))
        link=dict(case=name,hair=assert_same(baseline,middle),layers=assert_same(middle,end,CARRIERS),
                  retained=assert_same(baseline,end,HAIR|CARRIERS))
        sc.frame_set(1)
        bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
        ref=list(csv.DictReader((ROOT/'data/scene'/(name+'-times.csv')).open()))
        times=sorted(set([f for f,*_ in trajectory(p)] + [i/2 for i in range(2,193)]))
        assert len(ref)==len(times)
        cache={}
        increments=0
        for t,line in zip(times,ref):
            assert abs(t-float(line['frame']))<.000001
            if quick and t not in (1,12,14,37,63,96):
                continue
            sc.frame_set(int(t),subframe=t-int(t))
            dg=bpy.context.evaluated_depsgraph_get()
            def geo(tag):
                return mesh_data(sc.objects[tag].evaluated_get(dg))
            v,f=geo('H02.Surface')
            local=extract(sc.objects['H02.Surface'].evaluated_get(dg))
            # The baseline stores local float32 bytes. An identity world transform
            # keeps positions identical but flips the sign of zero on the midline.
            assert digest(local)==line['mesh'] and np.array_equal(v,local),(name,t)
            assert classify_motion(sc,v,ids,eyes,*state(p,t))['rotation_error_deg']<=.001
            increments+=1
            skin=None
            for s,e in eyes.items():
                parts={k:geo(k+'.'+s) for k in ('Brow','Lashes','Orbit','Lift','Pad','UpperPlate','LowerPlate')}
                sha=token([s,line['mesh'],*[digest(x[0]) for x in parts.values()]])
                if sha not in cache:
                    if skin is None:
                        skin=bv(v,f)
                    d=inside(parts,skin)
                    h=strands(parts,skin,e)
                    distances={k+'_gap_mm':dec(bv(*parts[k]).find_nearest(e['center'])[-1]-e['radius']) for k in ('Lift','Pad')}
                    invalid=[k for k,w in d.items() if k not in ('dock_mm','lift_root_pairs') and w]
                    if d['dock_mm']>.001 or min(distances.values())<-.005:
                        invalid.append('attachment')
                    for k in ('body_pairs','tip_pairs','brow_pad_crossings'):
                        if h[k]:
                            invalid.append(k)
                    if h['root_max_mm']>.001 or h['tip_center_min_globe_mm']<-.005 or h['shaft_min_vertex_mm']<-.005:
                        invalid.append('strand')
                    cache[sha]=dict(**d,**h,**distances,alerts=' '.join(invalid))
                    if invalid:
                        print('FLAG',name,t,s,[(i,cache[sha].get(i)) for i in invalid],flush=True)
                rows.append(dict(check=name,time=dec(t),side=s,geometry=sha,**cache[sha]))
        reports.append(dict(**link,samples=increments,unique=len(cache)))
        writecsv(out/'focus-links.csv',reports)
        writecsv(out/'focus-times.csv',rows)
        print('REOPEN',name,increments,len(cache),'flags',sum(bool(r['alerts']) for r in rows if r['check']==name),flush=True)
    summary([{k:v for k,v in r.items() if k!='alerts'} for r in rows])

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    scan(*map(Path,args[:3]),quick='quick' in args)
