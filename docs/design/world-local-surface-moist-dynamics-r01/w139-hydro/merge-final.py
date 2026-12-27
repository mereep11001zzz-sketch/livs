import json,hashlib
from pathlib import Path
P=Path('w139-hydro');S=P/'source';a=S/'balanced32-route';b=S/'balanced64-route'
for n in ['all-owner-closure.csv','country-seasonal-moisture.csv','five-country-moisture.csv']:
 v=(a/n).read_bytes();w=(b/n).read_bytes(); assert v.splitlines()[0]==w.splitlines()[0];(P/n).write_bytes(v+w[w.index(b'\n')+1:])
q=json.loads((a/'route-validation.json').read_text());r=json.loads((b/'route-validation.json').read_text());q['cases'].update(r['cases']);q['source_sha256']=r['source_sha256'];q['prior_balanced32_snapshot_sha256']=json.loads((P/'balanced32-snapshot-manifest.json').read_text())['full_sha256'];(P/'route-validation.json').write_text(json.dumps(q,indent=2))
q=json.loads((a/'W110-heldout-regression.json').read_text());r=json.loads((b/'W110-heldout-regression.json').read_text());q['results']+=r['results'];(P/'W110-heldout-regression.json').write_text(json.dumps(q,ensure_ascii=False,indent=2))
q=json.loads((a/'regional-regression.json').read_text());r=json.loads((b/'regional-regression.json').read_text());q['results'].update(r['results']);(P/'regional-regression.json').write_text(json.dumps(q,ensure_ascii=False,indent=2))
