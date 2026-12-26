#!/usr/bin/env python3
"""Reassemble frozen F-from-D patch from parts, optional compose C->F with exact D original patch."""
import sys,pathlib,hashlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
if sys.argv[1]=='split':
 b=(P/'F-from-D-height-patch.npz').read_bytes();a=[]
 for i,off in enumerate(range(0,len(b),2_000_000)):
  name=f'F-from-D-height-patch.npz.part{i:03d}';p=P/name;data=b[off:off+2_000_000];p.write_bytes(data);a.append({'file':name,'offset':off,'bytes':len(data),'sha256':sha(data)})
 reconstructed=b''.join((P/x['file']).read_bytes() for x in a);assert reconstructed==b
 manifest={'schema':'F patch cell_id int32, height_m int16; overwrite D','original_name':'F-from-D-height-patch.npz','original_bytes':len(b),'original_sha256':sha(b),'parts':a,'concat_exact':True,'decoded_F_sha256':'f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7','F_from_C_composed_sha256':'c6731ed61b4be5212785502dd484fdbac794c45c6ed572ec2e6e74196b7aa45c'}
 (P/'F-patch-parts.json').write_text(json.dumps(manifest,indent=2)+"\n");print(manifest)
elif sys.argv[1]=='join':
 m=json.load(open(P/'F-patch-parts.json'));a=[]
 for x in m['parts']:
  b=(P/x['file']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'];a.append(b)
 data=b''.join(a);assert len(data)==m['original_bytes'] and sha(data)==m['original_sha256'];pathlib.Path(sys.argv[2]).write_bytes(data)
elif sys.argv[1]=='compose':
 d=np.load(sys.argv[2]);f=np.load(sys.argv[3]);ids=np.unique(np.r_[d['cell_id'],f['cell_id']]).astype(np.int32)
 # C->D followed by D->F; overlapping entries prioritize F.
 vals=np.empty(len(ids),dtype=np.int16);vals[np.searchsorted(ids,d['cell_id'])]=d['height_m'];vals[np.searchsorted(ids,f['cell_id'])]=f['height_m']
 np.savez_compressed(sys.argv[4],cell_id=ids,height_m=vals)
 assert sha(pathlib.Path(sys.argv[4]).read_bytes())=='c6731ed61b4be5212785502dd484fdbac794c45c6ed572ec2e6e74196b7aa45c'
