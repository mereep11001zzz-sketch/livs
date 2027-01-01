"""Lossless compression: bitwise XOR against full-resolution model results at the
same interfaces, byte shuffle and XZ. Restore original NumPy NPZ including layout.
No external reference arrays included. Run with pinned NumPy 2.5.5."""
from pathlib import Path
import json,numpy as np,lzma,hashlib,io
P=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
def pack():
    names=sorted(x.name for x in P.glob('flux-*.npz'))
    bases=['flux-lw256-60.npz','flux-sw224-60.npz']
    names=bases+[n for n in names if n not in bases];meta=[];blocks=[]
    for name in names:
      x=np.load(P/name);idx=x['idx'];kind=name[5:7]
      base=bases[0 if kind=='lw' else 1];a=np.load(P/base)
      row={'file':name,'sha256':sha((P/name).read_bytes()),'bytes':(P/name).stat().st_size,'idx':idx.tolist(),'arrays':{}}
      for k in ('up','down'):
         v=x[k];co=np.ascontiguousarray(v).view('<u8');info={'shape':list(v.shape),'order':'F' if v.flags.f_contiguous and not v.flags.c_contiguous else 'C','sha256_c_order':sha(v.tobytes(order='C'))}
         if name.endswith('-batch1.npz'):
             assert np.array_equal(v,a[k]);info['duplicate_base']=base
         else:
             ref=None if name in bases else np.ascontiguousarray(a[k][:,:,idx]).view('<u8')
             dif=co if ref is None else np.bitwise_xor(co,ref)
             # all equal -> 0; high-order bytes are similar across sites/levels
             raw=np.ascontiguousarray(dif.view(np.uint8).reshape(-1,8).T).tobytes()
             info.update({'base':None if ref is None else base,'offset':sum(len(b) for b in blocks),'size':len(raw)})
             blocks.append(raw)
         row['arrays'][k]=info
      meta.append(row)
    raw=b''.join(blocks);packed=lzma.compress(raw,preset=9|lzma.PRESET_EXTREME)
    (P/'flux-payload.xz').write_bytes(packed);m={'numpy_version':np.__version__,'packed_bytes':len(packed),'packed_sha256':sha(packed),'decoded_bytes':len(raw),'files':meta}
    (P/'FLUX-PACK-MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
    print('npz bytes',sum(x['bytes'] for x in meta),'packed',len(packed),'n',len(meta))
def restore(directory):
    m=json.load(open(P/'FLUX-PACK-MANIFEST.json'));data=(P/'flux-payload.xz').read_bytes();assert sha(data)==m['packed_sha256'];raw=lzma.decompress(data);assert len(raw)==m['decoded_bytes']
    directory=Path(directory);directory.mkdir(exist_ok=True)
    for obj in m['files']:
       name=obj['file'];idx=np.array(obj['idx'],dtype=np.int64);o={}
       for k,inf in obj['arrays'].items():
          if inf.get('duplicate_base'):
             v=np.load(directory/inf['duplicate_base'])[k]
          else:
             b=raw[inf['offset']:inf['offset']+inf['size']]
             delta=np.ascontiguousarray(np.frombuffer(b,dtype=np.uint8).reshape(8,-1).T).view('<u8').reshape(inf['shape'])
             if inf['base'] is not None:
                 full=np.load(directory/inf['base'])[k];base=np.ascontiguousarray(full[:,:,idx]).view('<u8')
                 delta=np.bitwise_xor(delta,base)
             v=delta.view('<f8')
          assert sha(v.tobytes(order='C'))==inf['sha256_c_order']
          o[k]=np.asfortranarray(v) if inf['order']=='F' else np.ascontiguousarray(v)
       b=io.BytesIO();np.savez_compressed(b,**o,idx=idx);data=b.getvalue()
       assert sha(data)==obj['sha256'] and len(data)==obj['bytes'],name
       f=directory/name
       if f.exists():assert f.read_bytes()==data
       else:f.write_bytes(data)
    print('restored exact NPZ',len(m['files']))
if __name__=='__main__':
    import sys
    if sys.argv[1]=='pack':pack()
    else:restore(sys.argv[2])
