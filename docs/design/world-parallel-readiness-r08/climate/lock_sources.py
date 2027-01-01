import hashlib,json
from pathlib import Path
P=Path(__file__).parent;root=P.parent.parent
old=root/'parallel-r07/climate';oss=root/'oss-acquisition-r01'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for n in ['base_r04.py','run.py','local.py','local_adjoint.py','DYNAMIC-GATES.json','GATES-FROZEN.json','TRACK-SUMMARY.json','HIGH-RESULTS.json','LOCAL-IMPROVEMENT-RESULTS.json','INDEPENDENT-RESULTS.json']:
 src=old/n;copy=P/n;row=dict(source='parallel-r07/climate/'+n,sha256=digest(src),bytes=src.stat().st_size,copy=copy.exists());assert not row['copy'] or digest(copy)==row['sha256'];rows.append(row)
lock=json.load(open(oss/'SOURCE-LOCK.json'));external=[]
for repo,files,note in [('CliMA/Oceananigans.jl',['docs/src/physics/shallow_water_model.md','validation/shallow_water_model/shallow_water_Bickley_jet.jl'],'Identifies vector-invariant equations and comparison of stencil families. Bickley jet is rectangular GPU case, NOT run or numerically reproduced here.'),('CliMA/ClimaAtmos.jl',['config/model_configs/held_suarez.yml','config/model_configs/baroclinic_wave_conservation.yml'],'Future dry 3D Held-Suarez and baroclinic wave conservation comparisons; current one-layer test is not equivalent.'),('MITgcm/MITgcm',['verification/tutorial_held_suarez_cs/code/apply_forcing.F'],'Alternative atmosphere benchmark forcing source only, no execution.')]:
 r=next(x for x in lock['rows'] if x['repo']==repo);mf=oss/r['source_manifest_path'];assert digest(mf)==r['source_manifest_sha256'];table={a[0]:a[3] for a in (ln.split('\t') for ln in mf.read_text().splitlines())};records=[]
 for f in files:
  p=oss/'git-metadata'/repo.replace('/','__')/f;v=digest(p);assert v==table[f];records.append(dict(path=f,sha256=v,bytes=p.stat().st_size))
 external.append(dict(repo=repo,source_commit=r['source_commit'],manifest_sha256=r['source_manifest_sha256'],files=records,state='source_only_verified',built=False,executed=False,adopted=False,note=note))
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(prior=rows,external=external),indent=2)+'\n')
