import json, pathlib
from collections import defaultdict
# Four arbitrary catchment cells, each unit input. Directed acyclic graph drains to a sink.
arcs={0:2,1:2,2:3};incoming=[1.,1.,1.,1.]
for i in [0,1,2]:incoming[arcs[i]]+=incoming[i];incoming[i]=0.
assert abs(sum(incoming)-4.)<1e-12 and incoming[3]==4.
r={'scope':'synthetic mass bookkeeping on 4 cells, not LIVS water source/physical climate','input':4.0,'outlet':incoming[3],'residual':sum(incoming)-4,'pass':True,'actual_supply':False}
p=pathlib.Path(__file__).resolve().parent/'evidence'/'WATERSHED-PROBE.json';p.write_text(json.dumps(r,indent=2)+'\n')
