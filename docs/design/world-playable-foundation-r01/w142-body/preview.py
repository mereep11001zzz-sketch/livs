# Execute identical analytic field/cut vertices through preregistered first stage, no final material data.
import pathlib
P=pathlib.Path(__file__).parent
exec((P/'build.py').read_text().split('# Build via face clipping')[0])
# Boundary polygons from sign pattern; deterministic triangulation uses same shared cut IDs as full build.
# Distinct tetra ordering is permitted but geometry set must be identical when full build completes.
EID=(e[:,0].astype(np.int64)*len(pts)+e[:,1]);polys=[]
for code in range(1,15):
 bits=np.array([bool(code>>i&1) for i in range(4)]);match=((cross_val<0)==bits).all(1);qq=cross[match]
 if not len(qq):continue
 inn=np.flatnonzero(bits);out=np.flatnonzero(~bits)
 if len(inn)==2: ii=[(inn[0],out[0]),(inn[0],out[1]),(inn[1],out[1]),(inn[1],out[0])]
 else:ii=[(i,j) for i in inn for j in out]
 ee=np.sort(qq[:,ii],axis=2);keys=ee[:,:,0]*len(pts)+ee[:,:,1];ix=np.searchsorted(EID,keys);assert np.array_equal(EID[ix],keys);rot=np.argmin(ix,axis=1);ix=np.take_along_axis(ix,(rot[:,None]+np.arange(ix.shape[1]))%ix.shape[1],axis=1)
 tts=[ix[:,[0,1,2]]]+([ix[:,[0,2,3]]] if len(ii)==4 else [])
 direct=pts[qq[:,out]].mean(1)-pts[qq[:,inn]].mean(1)
 for ttt in tts:
  pp=cut[ttt];flip=np.einsum('ij,ij->i',np.cross(pp[:,1]-pp[:,0],pp[:,2]-pp[:,0]),direct)<0;ttt[flip]=ttt[flip,::-1];polys.append(ttt)
f=np.concatenate(polys);v=cut;idx,inv=np.unique(f,return_inverse=True);v=v[idx];f=inv.reshape(-1,3).astype(np.int32)
np.savez_compressed(P/'preview-E.npz',exterior_v=v,exterior_f=f,profile_rows=rows);print('skin preview',len(v),len(f))
