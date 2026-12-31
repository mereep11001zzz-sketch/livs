from pathlib import Path
import json,hashlib,numpy as np
p=Path(__file__).resolve().parent;source=p/'geo-source';out=p/'routed';out.mkdir(exist_ok=True)
original=(source/'build-watersheds.py').read_text().split('# Global map:')[0]
code=original.replace("E=D/'world-elevation-r01'","E=D/'geo-source'").replace("=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131'","")
assert code!=original
exec(compile(code,'WORLD60-replay','exec'),{'__file__':str(out/'reroute.py'),'__name__':'__main__'})
a=json.loads((out/'watershed-review.json').read_text());b=json.loads((source/'watershed-review-original.json').read_text())
names=list(b['grid_output_hashes'])
res={'legacy_GRID_hashes':b['grid_output_hashes'],'replayed_GRID_hashes':a['grid_output_hashes'],'matched':{k:a['grid_output_hashes'][k]==b['grid_output_hashes'][k] for k in names},'review_equal':a==b,'actual_flow_verified':False}
(p/'W60-replay-verification.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
assert all(res['matched'].values())
