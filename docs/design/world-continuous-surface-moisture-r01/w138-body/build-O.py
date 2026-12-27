"""Independent parametric patch network with common vertices and Catmull–Clark smooth skin.
No old exterior or union-of-support used. Fixed K/L material grids diagnostic afterwards only.
"""
import json,pathlib,numpy as np
from scipy.interpolate import PchipInterpolator
P=pathlib.Path(__file__).resolve().parent
N=48
TH=np.arange(N)*2*np.pi/N
S=1.8/1.695
ZBR=.884
# reference parameters with unit m. Shapes between measured planes and angular harmonic terms are explicit hypotheses.
def interp(z,zs,v):return PchipInterpolator(zs,v)(z)
# M masculine-like standard dimension proxy, N wider waist/hips & redistributed posterior depth, not claimed female/range.
CFG={
 'M':{'trunk_z':[.884,.94,1.02,1.128,1.19,1.26],'trunk_half_width':[.1736,.168,.150,.1366,.142,.149],'trunk_front':[.111,.111,.105,.104,.103,.106],'trunk_back':[.1486,.139,.125,.1219,.116,.116],'trunk_shift':[.007,.006,.003,-.003,-.005,0],'leg_z':[.52,.60,.68,.735,.765],'leg_cx':[.100,.101,.102,.100,.098],'leg_rx':[.060,.067,.076,.084,.0887],'leg_front':[.059,.068,.077,.086,.091],'leg_back':[.059,.068,.078,.089,.0933],'leg_shift':[0,-.003,-.004,-.001,.002],'crotch_z':.79327,'posterior_groove':.009,'posterior_groove_mid':.010,'trunk_exp':.92},
 'N':{'trunk_z':[.884,.94,1.02,1.128,1.19,1.26],'trunk_half_width':[.184,.179,.157,.133,.138,.148],'trunk_front':[.114,.116,.108,.100,.102,.106],'trunk_back':[.161,.154,.129,.116,.111,.116],'trunk_shift':[.009,.008,.003,-.003,-.005,0],'leg_z':[.52,.60,.68,.735,.765],'leg_cx':[.100,.101,.101,.101,.102],'leg_rx':[.060,.069,.080,.090,.095],'leg_front':[.059,.069,.081,.090,.096],'leg_back':[.059,.070,.084,.097,.102],'leg_shift':[0,-.003,-.003,0,.003],'crotch_z':.800,'posterior_groove':.012,'posterior_groove_mid':.014,'trunk_exp':.95}}
def superang(theta,ex=1):
 return np.sign(np.sin(theta))*abs(np.sin(theta))**ex, np.sign(np.cos(theta))*abs(np.cos(theta))**ex
def trunk(z,t,c):
 rx=interp(z,c['trunk_z'],c['trunk_half_width']); front=interp(z,c['trunk_z'],c['trunk_front']);back=interp(z,c['trunk_z'],c['trunk_back']);cy=interp(z,c['trunk_z'],c['trunk_shift'])
 sn,co=superang(t,c['trunk_exp']);x=rx*sn
 y=cy-np.where(co>=0,front,back)*co
 # local posterior cleft fades toward lateral and waist; no circumferential fold
 near=np.exp(-((x)/.034)**2)*np.maximum(-co,0)**4
 amp=c['posterior_groove']*np.exp(-((z-ZBR)/.085)**2)
 y-=amp*near
 return np.stack([x,y,np.broadcast_to(z,np.shape(x))],axis=-1)
def leg(z,t,c):
 # More exterior surface belongs to the leg's anterior/posterior-medial arc, leaving a short medial crotch arc.
 # Angular sampling changes smoothly along thigh (not actual ellipse radii or cross-section control).
 alpha=np.clip((z-.68)/(.765-.68),0,1);alpha=alpha*alpha*(3-2*alpha)
 biased=np.where(t<=np.pi,-np.pi/4+1.5*t,5*np.pi/4+.5*(t-np.pi))
 t=(1-alpha)*t+alpha*biased
 cx=interp(z,c['leg_z'],c['leg_cx']);rx=interp(z,c['leg_z'],c['leg_rx']);front=interp(z,c['leg_z'],c['leg_front']);back=interp(z,c['leg_z'],c['leg_back']);cy=interp(z,c['leg_z'],c['leg_shift'])
 sn,co=superang(t,.96)
 return np.stack([cx+rx*sn,cy-np.where(co>=0,front,back)*co,np.broadcast_to(z,np.shape(sn))],axis=-1)
def hermite(p0,p1,m0,m1,u):
 return (2*u**3-3*u*u+1)*p0+(u**3-2*u*u+u)*m0+(-2*u**3+3*u*u)*p1+(u**3-u*u)*m1
def create(c):
 vertices=[];faces=[];fpatch=[];groups={}
 def add(v):k=len(vertices);vertices.extend(np.asarray(v).tolist());return np.arange(k,len(vertices))
 def connect(a,b,tag,flip=False):
  for i in range(len(a)):
   j=(i+1)%len(a);q=[a[i],a[j],b[j],b[i]]
   faces.append(q[::-1] if flip else q);fpatch.append(tag)
 # shared trunk start ring and named seam, posterior to anterior. z for crotch seam free.
 ring0=add(trunk(ZBR,TH,c));groups['trunk_join']=ring0
 half=N//2
 t=np.arange(1,half)/half
 anchorBack=np.array(vertices[ring0[half]]);anchorFront=np.array(vertices[ring0[0]])
 # posterior seam down to perineum and back to front, tangent flattened near endpoints by cosine.
 yy=anchorBack[1]+(anchorFront[1]-anchorBack[1])*(.5-.5*np.cos(np.pi*t))
 # crotch saddle: low point shifted slightly anterior; at midline z floor candidate
 zz=ZBR-(ZBR-c['crotch_z'])*(np.sin(np.pi*t)**1.4)
 seam=add(np.c_[np.zeros(len(t)),yy,zz]);groups['crotch_seam']=np.r_[ring0[half],seam,ring0[0]]
 # Loft trunk rings with PCHIP. Keep planes of reference calibration explicit.
 p=ring0
 for z in np.r_[np.linspace(ZBR,1.26,15)[1:],]:
  r=add(trunk(float(z),TH,c));connect(p,r,'trunk');p=r
 groups['upper_cut']=p
 for tag,sgn in [('R',1),('L',-1)]:
  # Right parameter front->lateral->posterior->medial; mirror left and reverse winding.
  q0=np.r_[ring0[:half+1],seam] if sgn==1 else np.r_[ring0[(-np.arange(half+1))%N],seam]
  target=np.array(vertices)[q0]
  p=None
  for z in np.linspace(.52,.765,11):
   a=leg(float(z),TH,c);a[:,0]*=sgn;r=add(a)
   if p is None:groups['lower_cut_'+tag]=r
   else:connect(p,r,'leg_'+tag,sgn<0)
   p=r
  start=leg(.765,TH,c);start[:,0]*=sgn
  # end tangent from upper torso at outer half; medial seam is approached across X (not a cylinder).
  d0=(leg(.765,TH,c)-leg(.764,TH,c))/.001*.12;d0[:,0]*=sgn
  righttr=trunk(ZBR+.001,TH[:half+1],c)-trunk(ZBR,TH[:half+1],c)
  righttr=righttr/.001*.12
  righttr[:,0]*=sgn
  d1=np.zeros_like(start);d1[:half+1]=righttr
  # medial seam tangent outward across common seam; preserve contact smoothness across mirrored legs.
  tt=np.arange(1,half)/half
  d1[half+1:,0]=-sgn*(.07+.06*np.sin(np.pi*tt))
  # local posterior fold at lower branch: pull y inward only on posterior medial side (not a horizontal band)
  delta=target-start
  # monotone cubic Hermite slopes per component prevent overshooting the narrow crotch height/width.
  # At a local extremum use zero tangent; common subdivision still smooths the join.
  d0=np.sign(delta)*np.minimum(np.maximum(d0*np.sign(delta),0),2.0*abs(delta))
  d1=np.sign(delta)*np.minimum(np.maximum(d1*np.sign(delta),0),2.0*abs(delta))
  for u in np.linspace(0,1,10)[1:-1]:
   a=hermite(start,target,d0,d1,u)
   post=np.maximum(-np.cos(TH),0)**4
   medial=np.exp(-((TH-np.pi*1.13)/.63)**2)
   a[:,1]-=0.0*post*medial
   r=add(a);connect(p,r,'branch_'+tag,sgn<0);p=r
  connect(p,q0,'branch_'+tag,sgn<0)
 return np.array(vertices,float),np.array(faces,np.int32),np.array(fpatch),groups
# deterministic Catmull-Clark on open surface patch network. All shared edges same points; boundary vertex rule stays planar.
def subdiv(v,f,fp):
 nv=len(v);nf=len(f);edges=np.sort(np.stack([f,np.roll(f,-1,axis=1)],axis=-1),axis=-1)
 e,ei=np.unique(edges.reshape(-1,2),axis=0,return_inverse=True);ei=ei.reshape(-1,4)
 facepoints=v[f].mean(1);ne=len(e)
 facecount=np.bincount(ei.ravel(),minlength=ne);esum=np.zeros((ne,3));np.add.at(esum,ei.ravel(),np.repeat(facepoints,4,axis=0))
 mid=v[e].mean(1);ep=(v[e].sum(1)+esum)/(2+facecount[:,None]);boundary=facecount==1;ep[boundary]=mid[boundary]
 vc=np.zeros(nv,int);vf=np.zeros_like(v);np.add.at(vc,f.ravel(),1);np.add.at(vf,f.ravel(),np.repeat(facepoints,4,axis=0))
 ve=np.zeros_like(v);ec=np.zeros(nv,int)
 for j in range(2):np.add.at(ve,e[:,j],mid);np.add.at(ec,e[:,j],1)
 vnew=(vf/np.maximum(vc,1)[:,None]+2*ve/np.maximum(ec,1)[:,None]+(vc-3)[:,None]*v)/np.maximum(vc,1)[:,None]
 bsum=np.zeros_like(v);bc=np.zeros(nv,int)
 for j in range(2):np.add.at(bsum,e[boundary,j],v[e[boundary,1-j]]);np.add.at(bc,e[boundary,j],1)
 sel=bc>0;vnew[sel]=.75*v[sel]+.25*bsum[sel]/bc[sel,None]
 newf=[];idx=np.arange(nf)+nv+ne
 for j in range(4):newf.append(np.c_[f[:,j],nv+ei[:,j],idx,nv+ei[:,(j-1)%4]])
 return np.vstack([vnew,ep,facepoints]),np.vstack(newf).astype(np.int32),np.tile(fp,4)
def cap_and_tri(v,f,fp):
 # cap exact end boundary loops after smooth subdivision. Triangulate each quad; end triangles have deliberate cut normals.
 tri=np.vstack([f[:,[0,1,2]],f[:,[0,2,3]]]);tags=np.tile(fp,2)
 edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]),axis=1)
 e,n=np.unique(edges,axis=0,return_counts=True);b=e[n==1];allc=[]
 for z,sgn in [(.52,-1),(1.26,1)]:
  eb=b[np.all(abs(v[b,2]-z)<1e-8,axis=1)]
  # loops separated for left and right legs; top one.
  if sgn<0:
   lists=[eb[v[eb].mean(1)[:,0]>0],eb[v[eb].mean(1)[:,0]<0]]
  else:lists=[eb]
  for es in lists:
   if not len(es):continue
   ids=np.unique(es);center=v[ids].mean(0);center[2]=z;ci=len(v);v=np.vstack([v,center])
   q=np.column_stack([np.full(len(es),ci),es])
   T=v[q];cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);flip=cross[:,2]*sgn<0;q[flip]=q[flip,::-1]
   allc.append(q)
 if allc:tri=np.vstack([tri,*allc]);tags=np.r_[tags,np.full(sum(map(len,allc)),'cut_caps')]
 # global orientation volume positive
 t=v[tri];vol=(t[:,0]*np.cross(t[:,1],t[:,2])).sum()/6
 if vol<0:tri=tri[:,::-1].copy()
 return v,tri,tags
def moments(v,f):
 t=v[f];d=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6;return d.sum(),(d[:,None]*t.sum(1)).sum(0)/4
def sec(v,f,h,axis=2):
 t=v[f];z=t[:,:,axis];sel=(z.min(1)<h)&(z.max(1)>h);t=t[sel];z=z[sel];coords=[i for i in range(3) if i!=axis];ep=np.zeros((len(t),2,2));cnt=np.zeros(len(t),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  ii=np.where((z[:,a]<h)!=(z[:,b]<h))[0];p=(h-z[ii,a])/(z[ii,b]-z[ii,a]);ep[ii,cnt[ii]]=t[ii,a][:,coords]+p[:,None]*(t[ii,b][:,coords]-t[ii,a][:,coords]);cnt[ii]+=1
 return ep
def topology(v,f,tags):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);face=np.tile(np.arange(len(f)),3);ord=np.lexsort((e[:,1],e[:,0]));e=e[ord];face=face[ord];uniq,count=np.unique(e,axis=0,return_counts=True);adj=(e[:-1]==e[1:]).all(1);pairs=np.c_[face[:-1][adj],face[1:][adj]]
 t=v[f];norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normsize=np.linalg.norm(norm,axis=1);norm/=np.maximum(normsize[:,None],1e-20)
 cos=(norm[pairs[:,0]]*norm[pairs[:,1]]).sum(1);angles=np.degrees(np.arccos(np.clip(cos,-1,1)))
 def st(sel):return {'edge_count':int(sel.sum()),'max_deg':float(angles[sel].max()) if sel.any() else None,'p95_deg':float(np.percentile(angles[sel],95)) if sel.any() else None}
 a,b=tags[pairs[:,0]],tags[pairs[:,1]]
 return {'non2_edges':int((count!=2).sum()),'degenerate_faces':int((normsize<1e-12).sum()),'patch_boundary_angles':{k:st(((a==x)&(b==y))|((a==y)&(b==x))) for k,x,y in [('trunk_branch_R','trunk','branch_R'),('trunk_branch_L','trunk','branch_L'),('crotch_seam','branch_R','branch_L'),('branch_leg_R','branch_R','leg_R'),('branch_leg_L','branch_L','leg_L')]},'noncap_shared_angles':st((a!='cut_caps')&(b!='cut_caps'))}
def export_mode(mode):
 c=CFG[mode];v0,q0,tag0,g=create(c);v,q,tag=v0,q0,tag0
 for _ in range(2):v,q,tag=subdiv(v,q,tag)
 v,f,tag=cap_and_tri(v,q,tag)
 np.savez_compressed(P/f'candidate-{mode}.npz',exterior_v=v,exterior_f=f,face_patch=tag,control_v=v0,control_q=q0,control_patch=tag0,**{'landmark_'+x:a for x,a in g.items()})
 V,M=moments(v,f);r={'outer_volume_L':float(V*1000),'outer_geometric_center_mm':(M/V*1000).tolist(),'control_vertices':len(v0),'control_quads':len(q0),'smooth_vertices':len(v),'smooth_faces':len(f),'topology':topology(v,f,tag),'sections':{}}
 for name,h in [('max_thigh_hypothesis',.768274),('crotch_ref',.793274),('troch_ref',.876106),('buttock_apex_ref',.88354),('waist_min_breadth_ref',1.127788)]:
  e=sec(v,f,h+1e-7);p=e
  if name=='max_thigh_hypothesis':p=e[(e[:,:,0]>0).all(1)]
  r['sections'][name]={'z_mm':h*1000,'width_mm':float(np.ptp(p[:,:,0])*1000),'depth_mm':float(np.ptp(p[:,:,1])*1000),'perimeter_mm':float(np.linalg.norm(p[:,1]-p[:,0],axis=1).sum()*1000)}
 return r
if __name__=='__main__':
 CFG={'O':CFG['M']}
 out={n:export_mode(n) for n in CFG}
 (P/'O-results.json').write_text(json.dumps({'configuration':CFG,'candidates':out},indent=2)+'\n')
 print({n:{'V':x['outer_volume_L'],'topology':x['topology']} for n,x in out.items()})
