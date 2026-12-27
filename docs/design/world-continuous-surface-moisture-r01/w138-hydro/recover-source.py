import subprocess,hashlib,json
from pathlib import Path
P=Path(__file__).parent;S=P/'source';S.mkdir(exist_ok=True)
commit='6f4ca5f0856b9aecc6c367f8e7c54584ddeea9a0';path='docs/design/world-integrated-natural-r01/terrain/L-from-C-height-patch.npz';f=S/'L-from-C-height-patch.npz'
if not f.exists():f.write_bytes(subprocess.check_output(['git','-C','livs-geo-cache','show',commit+':'+path]))
blob=subprocess.check_output(['git','-C','livs-geo-cache','rev-parse',commit+':'+path]).decode().strip();assert subprocess.check_output(['git','hash-object',str(f)]).decode().strip()==blob
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fixed={n:sha(n) for n in ['w137-hydro/source/climate-candidate.npz','w137-hydro/regional-snow-arrays.npz','w136-hydro/regional-bucket-arrays.npz','w136-hydro/source/W109-build-global-climate.py','w136-hydro/source/W110-criteria.json','w136-hydro/source/W110-groups.json','w137-hydro/source/W110-evaluate.py','w121-recovered/terrain-base/C-z.bin','w121-recovered/terrain-base/Hstrict-z.bin','w138-hydro/transport-kernel.cpp']}
(P/'source-manifest.json').write_text(json.dumps(dict(commit=commit,patch=dict(repo=path,git_blob=blob,sha256=sha(f)),fixed_inputs=fixed),indent=2))
