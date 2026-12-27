D=ROOT/'w141-visual';z=np.load(D/'fx01-evidence.npz');j=read(D/'fx01-results.json');ck('V06 FX01 exact evidence SHA',sha(D/'fx01-evidence.npz')==j['artifact_sha256'])
def proj(v,c):
 A=np.array([c['right'],[-x for x in c['up']]])*c['scale'];b=np.array(c['size'])/2-A@np.array(c['origin']);return np.c_[v,np.ones(len(v))]@np.c_[A,b].T
def section(v,f,ids,height):
 out=[]
 for row,id in zip(f,ids):
  a=v[row];low=np.flatnonzero(a[:,1]<height);high=np.flatnonzero(a[:,1]>=height)
  if len(low) not in (1,2):continue
  pts=[]
  for i in low:
   for k in high:
    t=(height-a[i,1])/(a[k,1]-a[i,1]);pts.append((1-t)*a[i]+t*a[k])
  xy=sorted(tuple(x) for x in np.round(pts,10));out.append((int(id),*xy[0],*xy[1]))
 return np.array(sorted(out))
def render_ind(v,f,ids,c):
 P0=proj(v,c);d=(v-np.array(c['origin']))@np.array(c['eye']);w,h=c['size'];dep=np.full((h,w),-np.inf);seg=np.zeros((h,w),int)
 for tri,id in zip(f,ids):
  a,b,c0=P0[tri];ab=b-a;ac=c0-a;den=ab[0]*ac[1]-ab[1]*ac[0]
  if abs(den)<1e-12:continue
  lo=np.maximum(np.floor(np.min([a,b,c0],axis=0)).astype(int),0);hi=np.minimum(np.ceil(np.max([a,b,c0],axis=0)).astype(int),np.array([w-1,h-1]));
  if np.any(hi<lo):continue
  y,x=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];qx=x+.5-a[0];qy=y+.5-a[1];u=(qx*ac[1]-qy*ac[0])/den;v0=(ab[0]*qy-ab[1]*qx)/den;w0=1-u-v0;ok=(u>=-1e-10)&(v0>=-1e-10)&(w0>=-1e-10);val=w0*d[tri[0]]+u*d[tri[1]]+v0*d[tri[2]];sl=np.s_[lo[1]:hi[1]+1,lo[0]:hi[0]+1];take=ok&(val>dep[sl]);dep[sl][take]=val[take];seg[sl][take]=id
 return P0,dep,seg
cache={}
for f,met in j['metadata'].items():
 v=z[f+'__local_v'];faces=z[f+'__faces'];ids=z[f+'__face_ids'];vid=z[f+'__vertex_ids'];h=np.array(met['hinge_m']);offA=np.array(met['witness_A_m'])-h;offB=np.array(met['witness_B_m'])-h;ck(f+' independent static marker and fixed hinge axis',np.max(abs(offA-[.95,0,0]))<1e-9 and np.max(abs(offB-[0,0,-.95]))<1e-9)
 for state in ['A','B']:
  w=z[f'{f}__{state}__v'];expect=v.copy();dx=v[vid>=10]-h
  if state=='B':expect[vid>=10]=np.stack([dx[:,2],dx[:,1],-dx[:,0]],1)+h
  ck(f+' '+state+' actual static vertex pose',np.max(abs(w-expect))<1e-9 and np.array_equal(w[vid<10],v[vid<10]))
  for q,y in enumerate([h[1]+.0001,h[1]+.8001]):
   t=section(w,faces,ids,y);s=z[f'{f}__{state}__section{q}'];ck(f+' '+state+' independent reference cut '+str(q),t.shape==s.shape and np.max(abs(t-s))<1e-8)
  for k,c in enumerate(met['cameras']):
   p,d,g=render_ind(w,faces,ids,c);ref=f'{f}__{state}__ref{k}';refd=z[ref+'__depth'];refseg=z[ref+'__seg'];valid=np.isfinite(d);other=np.isfinite(refd);ck(f+' '+state+' reference view'+str(k)+' independent projection mask and depth',np.max(abs(p-z[ref+'__p']))<1e-8 and np.array_equal(valid,other) and np.max(abs(d[valid]-refd[valid]),initial=0)<1e-9);cache[ref]=(p,d,g)
for r in j['checks']:
 f=r['fixture'];st=r['state'];case=r['case'];a=f'{f}__{st}';b=a+'__'+case;v=z[a+'__v'];w=z[b+'__v'];faces=z[f+'__faces'];ids=z[f+'__face_ids'];h=np.array(j['metadata'][f]['hinge_m']);allgood=True
 for k,row in enumerate(r['views']):
  p=proj(w,row['camera']);p0,d,g=cache[a+'__ref'+str(k)];key=b+'__'+str(k);seg=z[key+'__seg'];seg0=z[a+'__ref'+str(k)+'__seg'];rgb=z[key+'__rgb'];rgb0=z[a+'__ref'+str(k)+'__rgb'];diff=float(np.max(abs(p-p0)));siou=float(((seg>0)&(seg0>0)).sum()/((seg>0)|(seg0>0)).sum());equal=float(np.mean(seg==seg0));change=int(np.any(rgb!=rgb0,axis=-1).sum());sh={str(i):int((seg==i).sum()) for i in np.unique(ids)}
  # independently recompute visible geometry triangles for changed variants. Material/light are same geometry proof by actual coordinate and identical depth.
  p1,d1,g1=render_ind(w,faces,ids,row['camera']);rd=z[key+'__depth'];mask=np.isfinite(d1);rm=np.isfinite(rd);ck(key+' actual independent projection/depth mask and raw metrics',np.max(abs(p-z[key+'__p']))<1e-8 and np.array_equal(mask,rm) and np.max(abs(d1[mask]-rd[mask]),initial=0)<1e-9 and abs(diff-row['projection_diff_px'])<1e-8 and abs(siou-row['silhouette_iou'])<1e-10 and abs(equal-row['foremost_part_equal_fraction'])<1e-10 and sh==row['visible_part_pixels'] and change==row['rgb_changed_pixels'])
  allgood &= diff<=1e-8 and siou>=.999 and equal==1 and (case not in ['lighting','material'] or change>0)
 secok=True
 for k,height in enumerate([h[1]+.0001,h[1]+.8001]):
  t=section(w,faces,ids,height);candidate=z[b+'__section'+str(k)];ref=z[a+'__section'+str(k)];same=t.shape==candidate.shape and np.max(abs(t-candidate),initial=0)<1e-8
  ck(b+' cut '+str(k)+' independently verified expected geometry consistency',same==(not(case=='section-mismatch' and k==0)))
  secok &= candidate.shape==ref.shape and np.max(abs(candidate-ref),initial=0)<=1e-8
 same=np.max(abs(v-w))<=1e-9;out='NOT_VERIFIED' if not r['known_camera'] else 'PASS' if same and secok and allgood else 'FAIL';ck(b+' independent declared outcome',out==r['outcome']==r['expected'])
pending('V06 camera unknown and photo reconstruction, integrated original mesh and runtime','unknown camera never eligible; known static original fixture only; independent geometry differs from M25 static asset')
