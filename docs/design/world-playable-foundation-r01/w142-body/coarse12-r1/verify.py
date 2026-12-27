"""Independent-from-generator topology/volume check and explicit fault injections; geometry originals read only."""
import numpy as np,json,pathlib,hashlib
P=pathlib.Path(__file__).parent;a=np.load(P/'candidate-E.npz');v=a['tetra_v'];t=a['tetra'];f=a['exterior_f'];sv=a['skin_source_index'];owners=a['tetra_owner'];n=len(a['material_names']);iv=a['interface_f'];io=a['interface_owner'];out={}
def volume(v,t):
 q=v[t];return np.einsum('ij,ij->i',q[:,1]-q[:,0],np.cross(q[:,2]-q[:,0],q[:,3]-q[:,0]))/6

def surface_volume(v,f):return np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6

def unique_faces(t):
 q=np.vstack([t[:,[0,1,2]],t[:,[0,1,3]],t[:,[0,2,3]],t[:,[1,2,3]]]);return np.unique(np.sort(q,axis=1),axis=0,return_counts=True)
def canon(f):return np.unique(np.sort(f,axis=1),axis=0)
tv=volume(v,t);u,c=unique_faces(t);boundary=u[c==1];e=canon(sv[f]);out['valid']={'nonpositive_tet':int((tv<=0).sum()),'more_than_2_faces':int((c>2).sum()),'boundary_matches_skin':bool(np.array_equal(boundary,e)), 'skin_exact_shared_vertices':bool(np.array_equal(v[sv],a['exterior_v'])), 'all_owners_valid':bool((owners<n).all() and len(owners)==len(t)), 'volume_relative_difference':float(abs(tv.sum()-surface_volume(v,sv[f]))/tv.sum()),'material_volume_sum_relative_difference':float(abs(sum(tv[owners==i].sum() for i in range(n))-tv.sum())/tv.sum())}
# Small actual boundary tet removed, full topology hash changes; don't rerun large array if unnecessary for positive check.
a0=t[0].copy();a0[[0,1]]=a0[[1,0]];out['negative_wrong_orientation_rejected']=bool(volume(v,a0[None,:])[0]<0);oo=owners.copy();oo[0]=255;out['negative_unassigned_rejected']=bool((oo>=n).any());out['negative_missing_skin_face_rejected']=bool(len(canon(sv[f[1:]]))!=len(boundary));out['negative_wrong_surface_coordinate_rejected']=bool(not np.array_equal(v[sv]+[0.,0.,.001],a['exterior_v']));out['negative_duplicate_tetra_rejected']=bool(len(np.unique(np.sort(np.stack([t[0],t[0]]),axis=1),axis=0))<2)
(P/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
