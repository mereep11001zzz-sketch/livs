"""Match projected forearm, thumb pivots and pressure to the actual trial."""
import csv, math
from pathlib import Path

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def validate(ev,frames,groups,probe):
    here=Path(__file__).parent
    before=read(here/'prior.csv')
    measures=read(ev/'angles.csv')
    assert len(measures)==len(frames)
    for r,q in zip(frames,measures,strict=True):
        assert r['n']==int(q['n']) and r['stage']==q['stage']
        assert float(q['projection_error_px'])<.01 and float(q['ui_error_deg'])<.15, q
    print('PASS FK and projection', len(measures), 'max deg / px',
          max(float(q['ui_error_deg']) for q in measures),
          max(float(q['projection_error_px']) for q in measures))
    for s in 'MF':
        stage=lambda phase: groups[s+'-'+phase]
        for phase in ('reach','carry'):
            old=[x for x in before if x['stage']==s+'-'+phase][-1]
            new=measures[stage(phase)[-1]['n']]
            cols=['wrist','forearm_proj','cmc','mcp','ip','twist']
            print(s,phase,'wrist, projected fraction, CMC, MCP, IP, twist')
            for row in (old,new):print([round(float(row[k]),4) for k in cols])
            assert float(new['forearm_proj'])>float(old['forearm_proj'])
            assert float(new['mcp'])<float(old['mcp'])
            assert max(float(new[k])-float(old[k])for k in ('cmc','ip'))<1
        for name,view,layer,lod in [('pads',0,0,0),('profile',1,0,0),('skeleton',1,1,0),('reverse',2,0,0),('light',0,0,1),('transfer',0,0,1)]:
            for r in stage(name):
                assert r['pin_view']==view and r['layer']==layer and r['models'][r['config']['selected']]['lod']==lod
                assert r['grip']==2 and not r['contact'][1]
                assert min(r['pinch']['area_mm2'])>=6 and r['pinch']['limit_n']>=.3924
                assert max(map(abs,r['contact'][0][:2]))<=.002
                if not layer: assert r['detail_press']==r['pinch']['press']==1.,r['n']
        for k in ('surface_sha256','fk_sha256','forearm','cam_axis'):
            assert stage('profile')[-1][k]==stage('skeleton')[-1][k],k
        assert math.dist(stage('transfer')[-1]['piece'],(.193,1.165,.397))<1e-4
        print('PASS same profile, bones, pads, pressure and transfer',s)
    prior=read(here.parent/'thumb/result.csv')
    keys=['tag','lod','edit','stage']
    for a,b in zip(prior,probe,strict=True):
        assert all(a[k]==b[k] for k in keys)
    for tag in ('M','F','MX','FX'):
        for rows in (prior,probe):
            held=[x for x in rows if x['tag']==tag and x['stage']=='reach1.0']
            print(tag,len(held),'peak CMC MCP IP swing twist', [round(max(float(x[k])for x in held),4) for k in ('cmc','mcp_total','ip','swing','twist')])
        assert all(float(b['mcp_total'])<float(a['mcp_total']) for a,b in zip(prior,probe,strict=True) if a['tag']==tag and a['stage']=='reach1.0')
