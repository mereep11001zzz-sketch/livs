import json,numpy as np
from pathlib import Path
from run import geometry
from fast_complex import RankStable
P=Path(__file__).parent;M=RankStable(geometry(2,1250000),40/1250000);rng=np.random.default_rng(8924);u=rng.normal(size=M.p.shape);u-=np.sum(u*M.p,axis=1)[:,None]*M.p
v=M.project(u);w=M.project(u.copy());assert np.array_equal(v,w);w[:]=0.;v2=M.project(u);assert np.array_equal(v,v2)
u[0]+=M.ta[0]*.125;v3=M.project(u);assert not np.array_equal(v,v3);M.cache_enabled=False;v4=M.project(u);assert np.array_equal(v3,v4)
r=dict(equal_hit_bitwise=True,returned_copy_mutation_safe=True,one_component_input_mutation_detected=True,cache_disabled_equal=True,total_calls=M.proj_calls,cache_hits=M.cache_hits,solves=M.solve_calls)
(P/'CACHE-CHECK.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
