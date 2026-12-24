"""Link saved H02 revisions by actual evaluated geometry, then inspect the changed internal layers."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import load_source
from examine import *
from sections import mesh_data
from edit import token

def test(src,output,prior):
    output.mkdir(parents=True,exist_ok=True)
    links=[]
    reports=[]
    for file in sorted(src.glob('*.blend')):
        name=file.stem
        sc=load_source(file)
        person=sc['subject']
        recipe=json.loads(sc['input'])
        sc.frame_set(1)
        new=manifest(sc)
        original_path=prior/(name+'-manifest.json')
        old=json.loads(original_path.read_text())
        altered=[k for k,x in old['objects'].items() if token(x)!=token(new['objects'][k])]
        if any(k.split('.')[0] not in ('Lift','Pad') for k in altered):
            raise AssertionError(altered)
        def frozen(m):
            return token({**m,'objects':{k:v for k,v in m['objects'].items() if k not in altered}})
        assert frozen(old)==frozen(new)
        writejson(output/(name+'-manifest.json'),new)
        path0=prior/(name+'-times.csv')
        rows=list(csv.DictReader(path0.open()))
        _,ids,eyes=pair(person,recipe)
        bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
        memo={}
        frames=sorted(set([i for i,_,_,_ in path(person)] + [i/2 for i in range(2,193)])) if sc['motion'] else [1]
        assert len(rows)==len(frames)
        for t,row in zip(frames,rows):
            assert abs(t-float(row['frame']))<=.000001
            sc.frame_set(int(t),subframe=t-int(t))
            dg=bpy.context.evaluated_depsgraph_get()
            geom=sc.objects['H02.Surface'].evaluated_get(dg)
            sha=digest(extract(geom))
            assert sha==row['mesh'],(name,t,sha,row['mesh'])
            check=classify_motion(sc,extract(geom),ids,eyes,*state(person,t))
            assert check['rotation_error_deg']<=.001
            for side in SIDES:
                for layer in ('Pad','Lift'):
                    ob=sc.objects[layer+'.'+side].evaluated_get(dg)
                    pts,fs=mesh_data(ob)
                    h=digest(pts)
                    if h not in memo:
                        tree=BVHTree.FromPolygons(pts.tolist(),fs.tolist())
                        pairs=sum(1 for i,j in tree.overlap(tree) if i<j and set(fs[i]).isdisjoint(fs[j]))
                        gap=dec(tree.find_nearest(eyes[side]['center'])[-1]-eyes[side]['radius'])
                        memo[h]=(pairs,gap)
                    pairs,gap=memo[h]
                    reports.append(dict(case=name,frame=dec(t),side=side,proxy=layer,mesh=h,self_pairs=pairs,min_globe=gap))
                    if pairs or gap<-.005:
                        print('ALERT',name,side,t,layer,pairs,gap,flush=True)
        links.append(dict(case=name,identical_samples=len(frames),frozen_except=' '.join(sorted(altered)),
                          common_digest=frozen(new),old_manifest=token(old),new_manifest=token(new)))
        print('LINK',name,len(frames),altered,len(memo),flush=True)
        writecsv(output/'generation-links.csv',links)
        writecsv(output/'deep-support.csv',reports)
    print('SAMPLES',sum(s['identical_samples'] for s in links),'PROXIES',len(reports),
          'MIN_GAP',min(s['min_globe'] for s in reports),'SELF',sum(s['self_pairs'] for s in reports))

if __name__=='__main__':
    test(*map(Path,sys.argv[sys.argv.index('--')+1:]))
