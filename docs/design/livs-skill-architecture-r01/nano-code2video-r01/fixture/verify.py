from pathlib import Path
from PIL import Image
import json
import numpy as np
import hashlib
p=Path(__file__).parent
a,b=p/'baseline',p/'compact'
manifest_same=json.loads((a/'manifest.json').read_text())==json.loads((b/'manifest.json').read_text())
frames=[]
for i in range(1,4):
    name=f'frame-{i:02d}.png'
    x=np.asarray(Image.open(a/name),dtype=np.int16)
    y=np.asarray(Image.open(b/name),dtype=np.int16)
    frames.append({'frame':i,'shape':list(x.shape),'differing_channels':int(np.count_nonzero(x-y)),'max_abs_difference':int(abs(x-y).max()),'baseline_sha256':hashlib.sha256((a/name).read_bytes()).hexdigest(),'compact_sha256':hashlib.sha256((b/name).read_bytes()).hexdigest()})
metrics={}
for name in ('baseline','compact'):
    src=(p/f'{name}.py').read_text()
    metrics[name]={'bytes':len(src.encode()),'lines':len(src.splitlines())}
r={'fixture':'hand-authored abstract procedural curves, not an agent A/B experiment','manifest_same':manifest_same,'frames':frames,'source_metrics':metrics,'byte_reduction_fraction':1-metrics['compact']['bytes']/metrics['baseline']['bytes'],'pass':manifest_same and all(x['differing_channels']==0 for x in frames),'audio':'none'}
(p/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
if not r['pass']: raise SystemExit(1)
