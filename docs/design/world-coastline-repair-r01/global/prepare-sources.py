#!/usr/bin/env python3
"""Materialize fixed W105 evidence to a new directory without changing project originals.
Usage: python prepare-sources.py GIT_REPOSITORY NEW_SOURCE_DIRECTORY
"""
import sys,subprocess,hashlib,json
from pathlib import Path
import numpy as np
repo=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
rev='c11911dcc15f64ff192bb79a0d021e8840790541'
files={
'earth-hybrid.py':'world-map-draft-r03/earth-hybrid.py',
'landmask-r03.json':'world-map-draft-r03/landmask-rle.json',
'landmask-r04.json':'world-map-draft-r04/landmask-r04-rle.json',
'world-map-draft-04.json':'world-map-draft-r04/world-map-draft-04.json',
'landgeo-fixed.json':'world-map-draft-r03/ne_110m_land.geojson',
'elevation-W51.npz':'world-elevation-r01/elevation-candidate.npz',
'reference-raster.npz':'world-urban-supply-review-r01/nature/reference-raster.npz',
'W105-natural-audit.json':'world-urban-supply-review-r01/nature/WORLD105-natural-audit.json',
'W105-hubs.json':'world-urban-supply-review-r01/global/hubs.json',
'W105-population.npz':'world-urban-supply-review-r01/population/population-candidate.npz',
'island-patch.npz':'world-minashiro-r01/island-patch.npz',
'effective-atlas.npz':'world-minashiro-r01/effective-atlas-candidate.npz'
}
def sha(b):return hashlib.sha256(b).hexdigest()
def ah(a):return sha(a.tobytes())
manifest={}
for name,path in files.items():
 path='docs/design/'+path
 b=subprocess.check_output(['git','-C',str(repo),'show',rev+':'+path]);blob=subprocess.check_output(['git','-C',str(repo),'rev-parse',rev+':'+path],text=True).strip()
 assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==blob
 p=out/name
 if p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
 manifest[name]={'path':path,'git_blob':blob,'sha256':sha(b)}
w=np.load(out/'elevation-W51.npz');l=w['landmask'].copy();o=w['oceanmask'].copy()
p=np.load(out/'island-patch.npz');y0,y1,x0,x1=p['crop'];l[y0:y1,x0:x1]=p['landmask'];o[y0:y1,x0:x1]=p['oceanmask']
assert np.array_equal(l,np.load(out/'effective-atlas.npz')['territorial_index']>0)
assert ah(l)=='0a14fa40da75828416592a1c593a9859f3bb003083916b87c0585e002f6efcb6' and ah(o)=='ca7e3535f312b0866187a4da7016559075558b4258c7c645fa89b68ce1dc8eb6'
p=out/'effective-physical.npz'
if p.exists():
 a=np.load(p);assert np.array_equal(l,a['landmask']) and np.array_equal(o,a['oceanmask'])
else:np.savez_compressed(p,landmask=l,oceanmask=o)
manifest['effective-physical.npz']={'source':'W51 exact physical + W71 patch','land_decoded_sha256':ah(l),'ocean_decoded_sha256':ah(o),'file_sha256':sha(p.read_bytes())}
(out/'fixed-input-manifest.json').write_text(json.dumps({'fixed_commit':rev,'files':manifest},indent=2)+'\n')
print('Fixed data verified:',len(manifest))
