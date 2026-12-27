import numpy as np
def metrics(v,f):
 t=v[f];norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);sz=np.linalg.norm(norm,axis=1);norm/=np.maximum(sz[:,None],1e-20)
 ed=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);face=np.tile(np.arange(len(f)),3);o=np.lexsort((ed[:,1],ed[:,0]));ed=ed[o];face=face[o];es,n=np.unique(ed,axis=0,return_counts=True);adj=(ed[:-1]==ed[1:]).all(1);pp=np.c_[face[:-1][adj],face[1:][adj]];angles=np.degrees(np.arccos(np.clip((norm[pp[:,0]]*norm[pp[:,1]]).sum(1),-1,1)));cent=v[ed[:-1][adj]].mean(1);sel=(cent[:,2]>.525)&(cent[:,2]<1.255)
 d=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6;V=d.sum();M=(d[:,None]*t.sum(1)).sum(0)/4
 return {'non2_edges':int((n!=2).sum()),'near_degenerate_faces':int((sz<1e-12).sum()),'noncap_max_deg':float(angles[sel].max()),'noncap_over40':int((angles[sel]>40).sum()),'volume_L':float(V*1000),'geometric_center_mm':(M/V*1000).tolist(),'vertices':len(v),'faces':len(f)}
def sec(v,f,h):
 t=v[f];z=t[:,:,2];sel=(z.min(1)<h)&(z.max(1)>h);t=t[sel];z=z[sel];e=np.zeros((len(t),2,2));n=np.zeros(len(t),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  i=np.where((z[:,a]<h)!=(z[:,b]<h))[0];u=(h-z[i,a])/(z[i,b]-z[i,a]);e[i,n[i]]=t[i,a,:2]+u[:,None]*(t[i,b,:2]-t[i,a,:2]);n[i]+=1
 return e
