import hashlib,json
from pathlib import Path
P=Path(__file__).parent;root=P.parent.parent;old=root/'parallel-r10/climate';oss=root/'oss-acquisition-r01'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for n in ['base_r04.py','run.py','local.py','local_adjoint.py','moment.py','moment_refined.py','DYNAMIC-GATES.json','GATES-FROZEN.json','TRACK-SUMMARY.json','TRACK-MANIFEST.json','SOURCE-LOCK.json','REFERENCE-COMPARISON.json','REF-wave_A.json','REF-wave_B.json','FINE-wave_A.json','FINE-wave_B.json','spectral.py']:
 a=old/n;b=P/n;copied=n in {'base_r04.py','run.py','local.py','local_adjoint.py','moment.py','moment_refined.py','DYNAMIC-GATES.json','GATES-FROZEN.json','REF-wave_A.json','REF-wave_B.json','FINE-wave_A.json','FINE-wave_B.json','spectral.py'};assert not copied or h(a)==h(b);rows.append(dict(path='parallel-r10/climate/'+n,sha256=h(a),bytes=a.stat().st_size,copy=copied))
lock=json.load(open(oss/'SOURCE-LOCK.json'));external=[]
for repo,files,note in [('CliMA/Oceananigans.jl',['docs/src/physics/shallow_water_model.md','validation/shallow_water_model/shallow_water_Bickley_jet.jl'],'Conservative and vector-invariant equations and GPU Bickley jet are source references; this newly executed nonaxisymmetric spectral case is not their benchmark.'),('CliMA/ClimaAtmos.jl',['config/model_configs/baroclinic_wave_conservation.yml','config/model_configs/held_suarez.yml'],'Future 3D atmosphere source references only.')]:
 r=next(x for x in lock['rows'] if x['repo']==repo);mf=oss/r['source_manifest_path'];assert h(mf)==r['source_manifest_sha256'];table={x[0]:x[3] for x in (s.split('\t') for s in mf.read_text().splitlines())};ff=[]
 for n in files:
  p=oss/'git-metadata'/repo.replace('/','__')/n;assert h(p)==table[n];ff.append(dict(path=n,sha256=h(p),bytes=p.stat().st_size))
 external.append(dict(repo=repo,commit=r['source_commit'],manifest_sha256=h(mf),files=ff,state='source_only',executed=False,adopted=False,note=note))
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(prior=rows,external=external),indent=2)+'\n')
