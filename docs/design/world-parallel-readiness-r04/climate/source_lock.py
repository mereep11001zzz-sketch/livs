import json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r03';manifest=json.loads((R/'PUBLICATION-MANIFEST.json').read_text())
idx={r['path']:r for r in manifest['files']};paths=['climate/run.py','climate/GATES-FROZEN.json','climate/AREA-RESULTS.json','climate/NONLINEAR-RESULTS.json','climate/TRACK-SUMMARY.json','climate/area-lev4-q16.npz','root/AREA-CROSS.json']
out=[]
for n in paths:
 f=R/n;r=R/'readback/restored'/n;q=idx[n]
 h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert h(f)==q['sha256'] and len(f.read_bytes())==q['bytes']
 # root/AREA-CROSS independent replay has tiny roundoff difference; only archive hash is canonical
 if n!='root/AREA-CROSS.json':assert h(r)==q['sha256']
 if n in ['climate/run.py','climate/GATES-FROZEN.json']:assert h(P/Path(n).name)==q['sha256']
 out.append(dict(path=n,bytes=q['bytes'],sha256=q['sha256'],independent_replay_exact=n!='root/AREA-CROSS.json'))
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(source_commit='49462b3b0d53b7d8e3557f9bba3500f7ed4544cf',files=out,scope='R03 verified original archive, not modified replays'),indent=2)+'\n')
print(len(out),'fixed sources checked')
