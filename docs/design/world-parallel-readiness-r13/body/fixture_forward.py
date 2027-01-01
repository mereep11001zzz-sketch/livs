# Held-out clearance control on independent precentered fixture: lift target +6mm forward after initial +6mm clearance, geometry unchanged.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent;source=(D/'centered_fixture.py').read_text().split('\nrows=[]\n')[0];exec(compile(source,str(D/'fixture_forward.py'),'exec'));up[0]+=.006;rows=[]
for n in [120,240,480]:
 r=trial13(n,'precentered-fixture-forward',0);rows.append(r);print(n,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']) for p in r['phases']],flush=True);(D/f'R13-FORWARD-{n}.json').write_text(json.dumps(dict(scope='independent precentered fixture, lift forward target +6mm, no coordinate reset',initial_q=qstart.tolist(),initial_v=vstart.tolist(),result=r),indent=2,default=lambda x:x.item())+'\n')
(D/'R13-FORWARD-FIXTURE.json').write_text(json.dumps(dict(scope='independent precentered fixture, lift forward target +6mm, no coordinate reset',initial_q=qstart.tolist(),initial_v=vstart.tolist(),results=rows),indent=2,default=lambda x:x.item())+'\n')
