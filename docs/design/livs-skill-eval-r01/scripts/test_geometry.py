"""Metrological controls only. These are known corruptions of truth, never independent productions."""
from geometry import Assessor, BASE, P, load_mesh, np, table, persist, json, topology
from seed_shape import generate
import sys

def negatives(v,f):
    thin=v.copy()
    thin[:,1]*=.60
    yield 'narrow_depth',thin,f
    no_relief=np.array(generate()[0])
    # Keep all vertices outside the edited footprint identical to the measured readback.
    region=generate()[-1]
    filled=v.copy()
    filled[region]=no_relief[region].round(6)
    yield 'filled_basin',filled,f
    broken=v.copy()
    high=broken[:,2]>106.82
    # Remove triangles spanning this horizontal plane. Open edges remain, without isolated points.
    keep=(high[f].sum(axis=1)%3)==0
    yield 'open_collar',broken,f[keep]
    pinched=v.copy()
    mask=(pinched[:,2]>102)&(pinched[:,2]<114)
    weight=(1-((pinched[mask,2]-108)/6)**2)**3
    pinched[mask,0]=16+(pinched[mask,0]-16)*(1-.42*weight)
    yield 'pinched_neck',pinched,f
    inverted=f.copy()
    inverted[0]=inverted[0,::-1]
    yield 'flipped_face',v,inverted

def exercise(folder,rebuilt):
    truth=load_mesh(BASE/'judge/form/truth/mesh.json')
    assessor=Assessor(*truth)
    folder.mkdir(parents=True,exist_ok=False)
    records=[]
    for name,v,f in [('independent_rebuild',*load_mesh(rebuilt)),*negatives(*truth)]:
        report=assessor.measure(v,f)
        persist(folder/name,report)
        summary=report['summary']
        failed=[key for key,ok in report['gates'].items()if not ok]
        evidence=dict(test=name,geometry_pass=report['geometry_pass'],front_iou=report['views']['front']['iou'],
                public_p95_mm=summary.get('public_p95_mm'),hidden_p95_mm=summary.get('hidden_p95_mm'),
                section_p95_mm=summary.get('section_p95_mm'),normal_deg=summary.get('normal_deg'),
                curvature_per_mm=summary.get('curvature_per_mm'),basin_max_error_mm=summary.get('basin_max_error_mm'),
                collar_max_error=summary.get('collar_max_error'),components=report['topology']['components'],
                boundary=report['topology']['boundary_edges'],failed='|'.join(failed))
        records.append(evidence)
        print(name,'pass',report['geometry_pass'],'front',round(evidence['front_iou'],5),
              'heldout',evidence['hidden_p95_mm'],'basin',evidence['basin_max_error_mm'],'fail',failed,flush=True)
        assert report['geometry_pass']==(name=='independent_rebuild')
        if name=='independent_rebuild':
            assert summary['hidden_p95_mm']==0 and summary['basin_max_error_mm']==0
        if name=='narrow_depth':
            assert evidence['front_iou']==1 and 'hidden' in failed
        if name=='filled_basin':
            assert 'basin_max_error_mm' in failed
        if name=='open_collar':
            assert 'connected_closed' in failed and evidence['components']==2 and evidence['boundary']>0
        if name=='pinched_neck':
            assert 'collar_max_error' in failed and report['topology']['valid']
        if name=='flipped_face':
            assert report['topology']['flipped_shared_edges']==3 and not report['topology']['valid']
    table(folder/'sensitivity.csv',records)

if __name__=='__main__':
    exercise(P(sys.argv[1]),P(sys.argv[2]))
