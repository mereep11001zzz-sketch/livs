from pathlib import Path
import numpy as np,json,zipfile,hashlib
P=Path(__file__).resolve().parent;B=P.parent
names=['RADIATIVE75','RADIATIVE_COLD75','RADIATIVE_HALF75','RADIATIVE_FINE150']
manifest={}
for x in names:
 p=P/f'{x}-monthly.npz'
 if not p.exists():continue
 f=np.load(p);arr=f['fields']; parts=[]
 for i,ind in enumerate([list(range(10)),list(range(10,20))],1):
  target=P/f'{x}-fields{i}.npz';d={'fields':arr[:,ind],'field_names':f['field_names'][ind],'field_indices':np.array(ind)}
  if i==1:d.update({k:f[k] for k in f.files if k not in ('fields','field_names')})
  np.savez_compressed(target,**d);assert np.array_equal(np.load(target)['fields'],arr[:,ind]);parts.append(target)
  manifest[target.name]={'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size}
 if sum(p.stat().st_size for p in parts)<18_500_000:
  with zipfile.ZipFile(B/f'LIVS-{x}-fields-R02.zip','w',zipfile.ZIP_STORED) as z:
   for p in parts:z.write(p,p.name)
 else:
  for i,p in enumerate(parts,1):
   with zipfile.ZipFile(B/f'LIVS-{x}-fields-R02-part{i}.zip','w',zipfile.ZIP_STORED) as z:z.write(p,p.name)
core=[]
for p in P.iterdir():
 if not p.is_file():continue
 if p.name=='manifest.json':continue
 if p.suffix in ['.py','.md','.json','.tsv','.png','.txt','.log'] or (p.suffix=='.npz' and ('current-' in p.name or 'air-' in p.name or '-year' in p.name)):
  core.append(p)
for p in core:manifest[p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
(P/'manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(B/'LIVS-physical-climate-R02-design.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in core+[P/'manifest.json']:z.write(p,P.name+'/'+p.name)
 print('design files',len(core))
