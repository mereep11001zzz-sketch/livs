"""New anatomical proxy compartments on shared grid. No production or old-ring deformation."""
import pathlib,json,numpy as np,hashlib
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
P=pathlib.Path(__file__).resolve().parent
S=P.parent/'w132-body/parallel/field-local.npz'
src=np.load(S); assert hashlib.sha256(S.read_bytes()).hexdigest()=='0661743c7d1fa4a5ab3cbed2a175ec2b7784ebd72f77ede02ba50f8edf7404e0'
R=json.load(open(P/'inputs.json'))
Z0,Z1=.52,1.26; STEP=.004
scale=1.8/1.695
def vec(x):return np.asarray(x)
def interp(z,h,r):return PchipInterpolator(h,r,extrapolate=False)(np.clip(z,h[0],h[-1]))
def ec(a,b):return np.pi*(3*(a+b)-np.sqrt((3*a+b)*(a+3*b)))
def ell(X,Y,Z,c,r):
 return (np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)-1)*min(r)
def loft(X,Y,Z,zs,cxs,cys,rx,ry):
 a=interp(Z,zs,rx);b=interp(Z,zs,ry)
 return (np.sqrt(((X-interp(Z,zs,cxs))/a)**2+((Y-interp(Z,zs,cys))/b)**2)-1)*np.minimum(a,b)
def capsule(X,Y,Z,a,b,ra,rb=None):
 a=vec(a); b=vec(b); d=b-a; t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1)
 return np.sqrt((X-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(ra+(ra if rb is None else rb)*t-ra*t)
def sm(a,b,k):
 h=np.maximum(k-abs(a-b),0)/np.maximum(k,1e-6)
 return np.minimum(a,b)-.25*k*h*h
def union(items):
 return np.minimum.reduce(items)
# Landmark definitions of public metrics from W135: no inference from outer width to ASIS.
zc=.747*scale;zh=.832*scale;zt=.825*scale;zw=1.062*scale
asx=.115;asy=-.085;asz=1.025;psx=.070;psy=.095;psz=1.035;pelvic_h=.14
hjcx=asx-.14*(2*asx);hjcy=asy+.34*(psy-asy);hjcz=asz-.79*pelvic_h
knee_z=zt-.454
head_r=.024; shaft_r=np.sqrt(.00063/np.pi)  # proxy from published CSA, not literal cortical/shell anatomy
# X/Y independent shaped outer envelope with separate gluteal posterior and anterior abdominal support.
# reference planes are preserved as targets, interior shape interpolation is explicitly a design hypothesis.
hipx=.327*scale/2;hipy=.2445*scale/2;wx=.2573*scale/2;wy=brentq(lambda b:ec(wx,b)-.740*scale,.02,.25)
tx=.167*scale/2;ty=.1735*scale/2
def outer(X,Y,Z,a=0):
 X=np.abs(X)
 # proximal thigh axis is slightly oblique between hip and knee. Max-thigh plane uncertain.
 zs=[.52,.61,.71,zc-.025,zc,.83,.90,.98,1.26]
 rx=interp(Z,zs,[.0607,.065,.081,tx,tx,.086,.075,.045,.03])
 ry=interp(Z,zs,[.0578,.067,.078,ty,ty,.086,.076,.04,.03])
 cx=interp(Z,zs,[.100,.100,.100,.100,.094,.089,.082,.073,.073])
 cy=interp(Z,zs,[0,-.004,-.006,.001,.004,.009,.013,.008,0])
 # free correction away measured planes; no changes to reference breadth at max thigh, hip or waist
 bump=np.sin(np.pi*np.clip((Z-.52)/(.70-.52),0,1))**2+np.sin(np.pi*np.clip((Z-zh)/(zw-zh),0,1))**2
 # asymmetry in depth distinguishes anterior abdominal wall from posterior gluteal mass.
 ld=ry+a*bump;leg=(np.sqrt(((X-cx)/rx)**2+((Y-cy)/np.maximum(.02,ld))**2)-1)*np.minimum(rx,np.maximum(.02,ld));leg=np.maximum(leg,Z-1.01)
 zs2=[.73,.76,zc,.83,zt,zh,.94,1.02,zw,1.26]
 trx=interp(Z,zs2,[.025,.060,.106,.150,.326*scale/2,hipx,.164,.149,wx,.1395])
 trd=interp(Z,zs2,[.021,.040,.072,.105,.245*scale/2,hipy,.127,.116,wy,.1073])
 cent=interp(Z,zs2,[.006,.008,.008,.012,.015,.016,.010,.002,-.004,0])
 depth=np.maximum(.025,trd+a*bump)
 # distinct gluteal bilateral contour adds posterior bumps away from measured planes (not independent body surface claims).
 # amplitude controlled by glute support orientation, zero at reference apex height.
 post=.006*np.exp(-((X-.075)/.06)**2)*np.sin(np.pi*np.clip((Z-zh)/(.99-zh),0,1))**2
 depth=depth+np.where(Y>cent,post,0)
 tr=(np.sqrt((X/trx)**2+((Y-cent)/depth)**2)-1)*np.minimum(trx,depth)
 tr=np.maximum(tr,zc-Z)
 k=.025*np.exp(-((Z-.83)/.07)**4)+.0002
 return np.maximum(np.maximum(sm(tr,leg,k),Z0-Z),Z-Z1)
def anatomy(X,Y,Z,mscale=1,oscale=1):
 # Coordinates shared by pelvis and femora. Shapes are independent hypothesized envelopes with named attachment proxies;
 # not a scaled version of old muscle layer and no clipping to exterior.
 xb=np.abs(X)
 # separate pelvis support versus femur with articular interface clearance (1.5mm test; not clinical parameter)
 # lateral ilium wing, posterior sacrum near posterior midline, pubic arch and ischium.
 wings=ell(xb,Y,Z,(.078,.033,1.009),(.058,.072,.075))
 sac=ell(X,Y,Z,(0,.067,1.014),(.043,.031,.080))
 isch=capsule(xb,Y,Z,(.065,.035,.971),(.068,.034,.891),.022,.020)
 pub=capsule(xb,Y,Z,(.064,-.020,.969),(0,-.066,.929),.017,.014)
 pelvis=union([wings,sac,isch,pub])
 # acetabular clearance cut explicitly, no artificial bone-to-bone overlap
 joint_ball=ell(xb,Y,Z,(hjcx,hjcy,hjcz),(head_r+.0015,)*3)
 pelvis=np.maximum(pelvis,-joint_ball)
 femhead=ell(xb,Y,Z,(hjcx,hjcy,hjcz),(head_r,)*3)
 neck=capsule(xb,Y,Z,(hjcx,hjcy,hjcz),(.115,-.007,zt),.013,.019)
 shaft=capsule(xb,Y,Z,(.115,-.007,zt),(.100,0,knee_z),shaft_r*1.10,shaft_r*.95)
 trochanter=ell(xb,Y,Z,(.115,.004,zt),(.025,.020,.031))
 femur=union([femhead,neck,shaft,trochanter])
 # pelvis-pair contact classification: interior bone must not overlap in ball cavity; if other collision detected, fail.
 # Others: abdominal/pelvic cavity and neurovascular bundles. Old tissue goal only, no invented measured organs.
 other=union([ell(X,Y,Z,(0,-.020,1.125),(.083*oscale,.070*oscale,.120)),
              ell(X,Y,Z,(0,-.015,.958),(.060*oscale,.060*oscale,.095)),
              capsule(xb,Y,Z,(.060,-.030,.920),(.075,-.028,.52),.016*oscale,.014*oscale)])
 # muscle group proxy volumes by independent attachment fields: abductors, extensors, adductors,
 # quadriceps (anterior), hamstrings (posterior), iliopsoas, trunk wall/erectors.
 def e(c,r):return ell(xb,Y,Z,c,(r[0]*mscale,r[1]*mscale,r[2]))
 groups={
 'gluteus_max':e((.078,.068,.893),(.070,.059,.112)),
 'gluteus_med_min':e((.108,.022,.963),(.043,.055,.093)),
 'hip_flexor':e((.060,-.038,.973),(.027,.035,.125)),
 'adductors':e((.054,.002,.713),(.045,.049,.184)),
 'quadriceps':e((.105,-.043,.696),(.063,.047,.191)),
 'hamstrings':e((.108,.041,.687),(.060,.046,.191)),
 'trunk_wall':e((.105,-.023,1.127),(.037,.050,.132)),
 'trunk_erector':e((.057,.075,1.139),(.041,.032,.125))}
 # Fat/residual defined by remaining envelope; no external shrink wrap on any structure.
 return pelvis,femur,other,groups
def anatomy_J(X,Y,Z,mscale=1,oscale=1):
 # J: reference-calibrated explicit iliac plates and distinct muscle groups (separate anatomy, not H/I radius fit).
 # ASIS and head center axes based on CT means; depths/height remain provisional. Dimension data are independent subjects.
 xb=np.abs(X); hx=.080;hy=hjcy;hz=hjcz;hr=.0218
 # curved iliac plate (hypothetical thickness 18mm), central sacral block, pelvic arch supports
 plate=ell(xb,Y,Z,(.087,.023,1.010),(.052,.080,.085))
 plate=np.maximum(plate,np.abs(xb-(.086+.022*(Z-1.01)/.085+.014*(Y-.023)/.08))-.009)
 sac=ell(X,Y,Z,(0,.069,1.014),(.037,.023,.066))
 isch=capsule(xb,Y,Z,(.075,.032,.979),(.062,.034,.892),.017,.014)
 pub=capsule(xb,Y,Z,(.067,-.019,.976),(0,-.062,.929),.015,.011)
 acet=ell(xb,Y,Z,(hx-.007,hy+.003,hz),(.034,.034,.035))
 # open lateral socket, avoid shaft/necks: only medial half of shell plus lower/posterior arch; artificial clearance explicit.
 acet=np.maximum(acet,xb-(hx+.004))
 cavity=ell(xb,Y,Z,(hx,hy,hz),(hr+.0015,hr+.0015,hr+.0015))
 pelvis=np.maximum(union([plate,sac,isch,pub,acet]),-cavity)
 head=ell(xb,Y,Z,(hx,hy,hz),(hr,)*3)
 neck=capsule(xb,Y,Z,(hx,hy,hz),(.116,-.007,zt),.0132,.0165)
 shaft=capsule(xb,Y,Z,(.116,-.007,zt),(.100,0,knee_z),shaft_r*1.10,shaft_r*.95)
 femur=union([head,neck,shaft,ell(xb,Y,Z,(.116,.004,zt),(.022,.019,.028))])
 other=union([ell(X,Y,Z,(0,-.020,1.125),(.083*oscale,.070*oscale,.120)),ell(X,Y,Z,(0,-.015,.958),(.060*oscale,.060*oscale,.095)),capsule(xb,Y,Z,(.060,-.030,.920),(.075,-.028,.52),.016*oscale,.014*oscale)])
 def re(c,r,theta=0):
  u=(xb-c[0])*np.cos(theta)+(Y-c[1])*np.sin(theta)
  v=-(xb-c[0])*np.sin(theta)+(Y-c[1])*np.cos(theta)
  return (np.sqrt((u/r[0])**2+(v/r[1])**2+((Z-c[2])/r[2])**2)-1)*min(r)
 groups={
 'gluteus_max':re((.075,.074,.894),(.083,.023,.093),.10),
 'gluteus_med':re((.100,.021,.964),(.057,.0235,.069),.85),
 'gluteus_min':re((.088,.006,.925),(.0425,.0115,.047),1.1),
 'tensor_fasciae_latae':re((.133,-.028,.934),(.0195,.009,.075),-.25),
 'hip_flexor':re((.050,-.038,.985),(.023,.027,.114),0),
 'adductors':re((.058,.000,.698),(.038,.038,.159),.1),
 'quadriceps':re((.105,-.040,.696),(.061,.047,.186),.05),
 'hamstrings':re((.106,.038,.696),(.046,.039,.174),-.12),
 'trunk_wall':re((.088,-.022,1.127),(.029,.043,.127),.25),
 'trunk_erector':re((.053,.070,1.139),(.030,.026,.125),0)}
 return pelvis,femur,other,groups
# setup grid; geometry pieces closed at plane cuts for diagnostic volume integration.
xs=np.arange(-.27,.27+STEP/2,STEP);ys=np.arange(-.23,.25+STEP/2,STEP);zs=np.arange(.50,1.28+STEP/2,STEP)
X,Y,Z=xs[:,None,None],ys[None,:,None],zs[None,None,:]
clip=np.maximum(Z0-Z,Z-Z1)
def mesh(field,step=STEP):
 phi=np.broadcast_to(np.maximum(field,clip),(len(xs),len(ys),len(zs))).astype(np.float32)
 im=vtk.vtkImageData();im.SetDimensions(*phi.shape);im.SetOrigin(xs[0],ys[0],zs[0]);im.SetSpacing(step,step,step)
 data=numpy_to_vtk(phi.ravel(order='F'),deep=True);im.GetPointData().SetScalars(data)
 alg=vtk.vtkFlyingEdges3D();alg.SetInputData(im);alg.SetValue(0,.000019);alg.ComputeNormalsOff();alg.Update()
 cl=vtk.vtkCleanPolyData();cl.SetInputData(alg.GetOutput());cl.SetTolerance(0);cl.Update();out=cl.GetOutput()
 v=vtk_to_numpy(out.GetPoints().GetData()).astype(float);f=vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int32)
 if (v[f[:,0]]*np.cross(v[f[:,1]],v[f[:,2]])).sum()<0:f=f[:,::-1].copy()
 return v,f
def moments(v,f):
 t=v[f];d=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6
 V=d.sum(); M=(d[:,None]*t.sum(1)).sum(0)/4
 if V<0:return -V,-M
 return V,M
def closed(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,c=np.unique(e,axis=0,return_counts=True);return int((c!=2).sum())
parts=['waist','pelvis','thigh.R','thigh.L'];vv=[]
for p in parts:
 vv.append([moments(src[f'{p}_{i}_v'],np.vstack([src[f'{p}_{i}_f'],src[f'{p}_{i}_cap']])) for i in range(4)])
oldcum=np.array([[x[0] for x in p] for p in vv]);oldpart=np.diff(np.c_[np.zeros(4),oldcum],axis=1).sum(0)
oldM=np.array([[x[1] for x in p] for p in vv]);oldmom=np.diff(np.concatenate([np.zeros((4,1,3)),oldM],axis=1),axis=1).sum(0)
density=np.array([1500,1000,1040,920])
def make(label,a,ms,os):
 O=outer(X,Y,Z,a);pb,fb,ot,groups=(anatomy_J if label=='J' else anatomy)(X,Y,Z,ms,os)
 B=np.minimum(pb,fb)
 muscle=union(list(groups.values()))
 # anatomical CSG partition: independent tissue occupancy with bone/other higher priority and explicit overlap audit.
 # DO NOT intersect B/other/muscle with outer; if outside, they are invalid. No silently clipped muscles.
 fields={'outer':O,'pelvic_bone':pb,'femoral_bone':fb,'bone_union':B,'other':np.maximum(ot,-B),'muscle':np.maximum(np.maximum(muscle,-B),-ot)}
 # residual fat is mathematically inside outer and outside other compartments, not identified real SAT.
 fields['fat_residual']=np.maximum(np.maximum(np.maximum(O,-B),-ot),-muscle)
 for g,phi in groups.items(): fields['group_'+g]=phi
 ret={};stat={}
 for n,phi in fields.items():
  v,f=mesh(phi);ret[n+'_v']=v;ret[n+'_f']=f;V,M=moments(v,f)
  outside=0
  if n not in ['outer','fat_residual']:
   outside=int(np.count_nonzero(outer(v[:,0],v[:,1],v[:,2],a)>.0005))
  stat[n]={'volume_L':V*1000,'moment_m4':M.tolist(),'com_mm':(M/V*1000).tolist(),'vertices':len(v),'triangles':len(f),'non2_edges':closed(f),'outer_field_violation_vertices':outside}
 np.savez_compressed(P/f'candidate-{label}.npz',**ret)
 names=['bone_union','other','muscle','fat_residual'];V=np.array([stat[n]['volume_L']/1000 for n in names]);M=np.array([stat[n]['moment_m4'] for n in names])
 fieldbad={}
 for n,phi in [('bone',B),('other',fields['other']),('muscle',fields['muscle'])]:
  fieldbad[n]=float(((phi<0)&(O>.0005)&(clip<0)).sum()*STEP**3*1000)
 fieldbad['pelvis_femur_overlap_L']=float(((pb<0)&(fb<0)&(clip<0)).sum()*STEP**3*1000)
 r={'candidate':label,'outer_adjustment_m':a,'muscle_radius_scale':ms,'other_radius_scale':os,'meshes':stat,'partition_sum_L':float(V.sum()*1000),'outer_partition_error_ml':float((V.sum()-stat['outer']['volume_L']/1000)*1e6),'old_partition_L':(oldpart*1000).tolist(),'new_partition_L':(V*1000).tolist(),'total_mass_kg':float(V@density),'old_mass_kg':float(oldpart@density),'mass_difference_kg':float((V-oldpart)@density),'com_mm':(M.T@density/(V@density)*1000).tolist(),'old_com_mm':(oldmom.T@density/(oldpart@density)*1000).tolist(),'outside_voxel_volume_L':fieldbad}
 return r
if __name__=='__main__':
 # H = anatomical proxy independent radii; I = adjust free outer and independent anatomy radii via volume sample sensitivity
 cases={}
 cases['H']=make('H',0.,1.,1.)
 # Fit outer total and muscle/other local volume only approximately via sample field counts; geometry checks are decisive.
 target=oldpart.sum()
 def gridvol(a):
  return ((outer(X,Y,Z,a)<0)&(clip<0)).sum()*STEP**3-target
 a=brentq(gridvol,-.05,.05,xtol=.00015) if gridvol(-.05)*gridvol(.05)<0 else 0.
 # Other/muscle broad radii are unknown: match only prior aggregate proxy volumes, never trim tissue to fit outer.
 def bov(os):
  p,f,o,g=anatomy(X,Y,Z,1,os);return ((o<0)&(np.minimum(p,f)>0)&(clip<0)).sum()*STEP**3-oldpart[1]
 os=brentq(bov,.6,1.7,xtol=.003) if bov(.6)*bov(1.7)<0 else 1.
 def bmv(ms):
  p,f,o,g=anatomy(X,Y,Z,ms,os);return ((union(list(g.values()))<0)&(np.minimum(p,f)>0)&(o>0)&(clip<0)).sum()*STEP**3-oldpart[2]
 ms=brentq(bmv,.6,1.7,xtol=.003) if bmv(.6)*bmv(1.7)<0 else 1.
 cases['I']=make('I',a,ms,os)
 out={'reference':R,'landmarks_m':{'ASIS_right':[asx,asy,asz],'PSIS_right':[psx,psy,psz],'assumed_pelvic_height':pelvic_h,'HJC_right':[hjcx,hjcy,hjcz],'GT_height':zt,'estimated_condyle_height':knee_z,'femur_head_radius':head_r,'shaft_radius_proxy':shaft_r},'cases':cases}
 (P/'results.json').write_text(json.dumps(out,indent=2)+'\n')
 print({k:{x:v[x] for x in ['mass_difference_kg','new_partition_L','outside_voxel_volume_L','outer_partition_error_ml']} for k,v in cases.items()})
