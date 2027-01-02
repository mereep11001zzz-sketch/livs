import hashlib,json
from pathlib import Path
P=Path(__file__).parent;files=[x for x in sorted(P.iterdir()) if x.is_file() and x.name!='TRACK-MANIFEST.json']
(P/'TRACK-MANIFEST.json').write_text(json.dumps(dict(scope='R19-A product and quadrature compatible PV transport',files=[dict(path=x.name,bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files]),indent=2)+'\n')
