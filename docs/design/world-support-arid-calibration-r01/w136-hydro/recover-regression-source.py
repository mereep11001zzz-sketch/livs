import subprocess,json,hashlib,sys
from pathlib import Path
P=Path(__file__).parent; S=P/'source'; S.mkdir(exist_ok=True)
commit='6f4ca5f0856b9aecc6c367f8e7c54584ddeea9a0'
files={
 'W109-L-review.json':'docs/design/world-integrated-natural-r01/climate/L-review.json',
 'W109-build-global-climate.py':'docs/design/world-integrated-natural-r01/climate/build-global-climate.py',
 'W110-criteria.json':'docs/design/world-climate-cause-controls-r01/regions/criteria.json',
 'W110-groups.json':'docs/design/world-climate-cause-controls-r01/regions/groups.json'}
rows=[]
for n,path in files.items():
 out=S/n
 blob=subprocess.check_output(['git','-C','livs-geo-cache','rev-parse',commit+':'+path]).decode().strip()
 if not out.exists():out.write_bytes(subprocess.check_output(['git','-C','livs-geo-cache','show',commit+':'+path]))
 assert subprocess.check_output(['git','hash-object',str(out)]).decode().strip()==blob
 rows.append(dict(local=n,repo=path,git_blob=blob,sha256=hashlib.sha256(out.read_bytes()).hexdigest()))
(P/'regression-source-manifest.json').write_text(json.dumps(dict(commit=commit,files=rows),indent=2))
