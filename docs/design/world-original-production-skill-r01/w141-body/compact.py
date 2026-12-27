"""Publish exact rendering/material arrays without regenerable dense floating field; preserve raw full NPZ SHA."""
import pathlib,hashlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parent
out={}
for m in ['A','B','A2','C','D']:
 f=P/f'candidate-{m}.npz';a=np.load(f);keys=[k for k in a.files if k!='field_grid'];g=P/f'compact-{m}.npz';np.savez_compressed(g,**{k:a[k] for k in keys})
 b=np.load(g);assert all(np.array_equal(a[k],b[k]) for k in keys)
 out[m]={'full_raw_SHA256':hashlib.sha256(f.read_bytes()).hexdigest(),'compact_SHA256':hashlib.sha256(g.read_bytes()).hexdigest(),'full_bytes':f.stat().st_size,'compact_bytes':g.stat().st_size,'omitted_array':('field_grid (regenerable using build-D.py)' if m=='D' else 'field_grid (regenerable using build-C.py)' if m=='C' else 'field_grid (regenerable using build.py)'),'omitted_array_SHA256':hashlib.sha256(a['field_grid'].tobytes()).hexdigest(),'exact_present_arrays':keys}
(P/'compact-audit.json').write_text(json.dumps(out,indent=2)+'\n')
