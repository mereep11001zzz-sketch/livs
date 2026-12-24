"""Two paired static partial hoods. Fix the same brows over both underlying shapes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from groom import *
from hood import TRANSITION,records
from attachments import strands,inside,mesh_data
from targets import rgb

from audit import crease
from hood import dip

def canopy(p,hood,limit):
    b,ix,eyes=pair(p,'partial',hood=hood)
    if hood is not None and limit:
        # Preserve the entire first 30 rings. Only blend the superior return
        # into the unchanged footprint of the paired control.
        a,_,_=pair(p,'partial')
        k=np.arange(30,limit+1)
        for ring in ix:
            b[ring[k,:129]]=lerp(b[ring[k,:129]],a[ring[k,:129]],smooth(29,limit,k)[:,None,None])
            b[ring[limit:,:129]]=a[ring[limit:,:129]]
    return b,ix,eyes

def envelope(p,limit):
    a,ix,_=pair(p,'partial')
    b,_,_=canopy(p,TRANSITION,limit)
    fs=chart_faces(ix)
    return BVHTree.FromPolygons(np.vstack((a,b)).tolist(),np.vstack((fs,fs+len(a))).tolist())

def fix(sc,hood,env,limit):
    person=sc['subject']
    v,ix,eyes=canopy(person,hood,limit)
    actors={o.name:o for o in sc.objects if o.type=='MESH'}
    ob=actors['H02.Surface']
    if hood is not None and limit:
        ob.data.vertices.foreach_set('co',v.ravel())
        ob.data.update()
        sc['rest_digest']=digest(v)
        sc['upper_hold']=limit
    assert np.array_equal(v,extract(ob))
    for ring,(side,e) in zip(ix,eyes.items()):
        g=v[ring]
        a,b=brow(e,env,SPEC[person])
        c=lashes(e,g,SPEC[person])
        support=layers(e,g,anterior=True)
        for label,(pts,fs) in zip(['Brow','Locks','Lashes','Pad','Lift'],[a,b,c,support['Pad'],support['Lift']]):
            ob=actors[label+'.'+side]
            assert len(ob.data.vertices)==len(pts) and len(ob.data.polygons)==len(fs)
            ob.data.vertices.foreach_set('co',np.ascontiguousarray(pts,'f').ravel())
            ob.data.update()
    pigment(actors,person)
    sc['groom']='Paired upper envelope | '+SPEC['name']
    sc['bearing']='Lift on upper plate and anterior pad'
    bpy.data.texts.new('H02.groom.json').write(json.dumps(SPEC,indent=2))
    bpy.context.view_layer.update()

def audit(sc,tag,prior,images):
    val,ix,tree,res=records(sc,'partial')
    assert res['valid_contact'] and res['outer_angle_deg']<=20 and res['outer_backfaces']==0
    assert np.array_equal(prior[ix[:,:30]],val[ix[:,:30]])
    assert np.array_equal(prior[ix[:,-9:]],val[ix[:,-9:]])
    assert np.array_equal(prior[ix[:,:,129:]],val[ix[:,:,129:]])
    _,_,eyes=pair(sc['subject'],'partial')
    for ring,(side,e) in zip(ix,eyes.items()):
        profile=list(dip(crease(val[ring],tree),tree))
        coverage=''.join(str(profile[i]['visible']) for i in (0,30,60))
        assert coverage=='001' and sum(a['visible']!=b['visible'] for a,b in zip(profile,profile[1:]))==1
        images.extend([dict(person=sc['subject'],case=tag,side=side,**p) for p in profile])
        parts={k:mesh_data(sc.objects[k+'.'+side]) for k in ('Brow','Lashes','Orbit','Lift','Pad','UpperPlate','LowerPlate')}
        h=strands(parts,tree,e)
        support=inside(parts,tree)
        pad=parts['Brow'][0].reshape(91,13,3)
        edge=np.concatenate((pad[0],pad[1:,0],pad[1:,-1]))
        reserve=np.array([tree.find_nearest(x)[-1] for x in edge])
        issue=[]
        if reserve.max()>.2:
            issue.append('brow_gap')
        if h['brow_pad_crossings'] or h['body_pairs'] or h['tip_pairs'] or h['root_max_mm']>.001:
            issue.append('hair')
        if h['tip_center_min_globe_mm']<-.005 or h['shaft_min_vertex_mm']<-.005:
            issue.append('globe')
        if any(v for k,v in support.items() if k not in ('lift_root_pairs','dock_mm')) or support['dock_mm']>.001:
            issue.append('support')
        report=dict(person=sc['subject'],case=tag,side=side,edge_points=len(edge),pattern=coverage,
                    forehead_delta=dec(norm(val[ring[-9:]]-prior[ring[-9:]]).max()),
                    maximum_delta=dec(norm(val[ring]-prior[ring]).max()),
                    median_valley=dec(np.median([r['outer_dip_mm'] for r in profile[:31]])),
                    max_outer_angle=res['outer_angle_deg'],visible=sum(r['visible'] for r in profile),
                    min_edge=dec(reserve.min()),max_edge=dec(reserve.max()),count_above=int((reserve>.20).sum()),
                    status=' '.join(issue),min_globe=res['min_globe_mm'],**h,**support)
        print('BROW',sc['subject'],tag,side,report['max_edge'],report['count_above'],h['brow_pad_crossings'],
              h['body_pairs'],report['status'] or 'within',flush=True)
        yield report

def run(root,out,limit,render=False,source=None):
    out.mkdir(exist_ok=True,parents=True)
    stats=[]
    scans=[]
    for p in SUBJECTS:
        shared=envelope(p,limit)
        for tag,sub,hood in [('partial','originals',None),('taper','partial',TRANSITION)]:
            label=p+'-'+tag
            sc=load_source((root/sub/(p+'-partial.blend')).resolve())
            initial=manifest(sc)
            prior=extract(sc.objects['H02.Surface'])
            save=(source or out)/(label+'.blend')
            if not save.exists():
                assert source is None
                fix(sc,hood,shared,limit)
                bpy.ops.wm.save_as_mainfile(filepath=str(save.resolve()),compress=True)
            sc=load_source(save.resolve())
            meta=manifest(sc)
            # The two original inputs retain every unrelated object and graph.
            allowed=HAIR|(CARRIERS if hood is None else set())
            if hood is not None and limit:
                allowed|={'H02.Surface'}|CARRIERS
                assert sc['upper_hold']==limit
                assert meta['objects']['H02.Surface']['H02.Color']==initial['objects']['H02.Surface']['H02.Color']
            held=assert_same(initial,meta,allowed)
            identity=token({k:v for k,v in meta['objects'].items()
                            if k not in CARRIERS and not k.startswith(('Lashes.','H02.Surface','UpperPlate.'))})
            if tag=='partial':
                common=identity
            assert common==identity
            writejson(out/(label+'-manifest.json'),meta)
            stats.extend([dict(**r,held=held,common=common) for r in audit(sc,tag,prior,scans)])
            writecsv(out/'profile.csv',scans)
            writecsv(out/'paired.csv',stats)
            if render:
                for shot_id in ('front','detail','oblique','slope'):
                    capture(sc,out/(label+'-'+shot_id+'.png'),shot_id,(840,400),16)
    print('PAIRED',len(stats),'issues',sum(bool(x['status']) for x in stats),flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(Path(args[0]),Path(args[1]),int(args[2]),'render' in args,Path(args[4]) if len(args)>4 else None)
