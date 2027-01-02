from model import *
import ast,sys
P7=O26.parents[1]/'parallel-r07/representative/run.py';M7=json.load(open(P7.parent.parent/'PUBLICATION-MANIFEST.json'));sha=hashlib.sha256(P7.read_bytes()).hexdigest();assert sha==next(x['sha256'] for x in M7['files'] if x['path']=='representative/run.py')==hashlib.sha256((P7.parent.parent/'readback/restored/representative/run.py').read_bytes()).hexdigest();fn=next(x for x in ast.parse(P7.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='speed_bounds');exec(compile(ast.Module(body=[fn],type_ignores=[]),'locked-R07','exec'))
def bound(a,b):
 bs=[];d=b-a;h=np.linalg.norm(d[:3])
 for j,z in [(6,pa['lat']),(3,-pa['lat'])]:
  rb=speed_bounds(a[:3]+[0,0,z],b[:3]+[0,0,z],a[j:j+3],b[j:j+3],pa)
  if rb is None:return None
  bs.append(rb[0])
 for leg in (0,1):
  i=9+2*leg;arm=h+ARM_L[0]*abs(d[i])+ARM_L[1]*abs(d[i]+d[i+1]);bs.append(arm+(np.linalg.norm(HAND_OFF)+np.linalg.norm(HAND_HALF))*(abs(d[13])+abs(d[14])) if leg==0 else arm)
 return max(*bs,h,float(np.linalg.norm(d[3:6])),float(np.linalg.norm(d[6:9])))
def metrics(q,o):
 st=state15(q);lo,up,pair,fb=Q4.exact_space(st,o);margin=1e9
 for a,b in st['feet']:
  for _,c,d in o:margin=min(margin,.001-float(np.min(np.minimum(b,d)-np.maximum(a,c))))
 return float(lo+.001),float(margin),pair,fb
def plane(a,b,fix):
 d=b-a;mid=palm15((a+b)/2)[2];L=float(np.linalg.norm(d[:3])+ARM_L[0]*abs(d[9])+ARM_L[1]*abs(d[9]+d[10])+(np.linalg.norm(HAND_OFF)+np.linalg.norm(HAND_HALF))*(abs(d[13])+abs(d[14])))
 possible=mid[:,0].max()+L/2>=fix["x_bounds"][0] and mid[:,0].min()-L/2<=fix["x_bounds"][1] and mid[:,2].max()+L/2>=fix["z_bounds"][0] and mid[:,2].min()-L/2<=fix["z_bounds"][1]
 curve=ARM_L[0]*d[9]**2+ARM_L[1]*(d[9]+d[10])**2+(np.linalg.norm(HAND_OFF)+np.linalg.norm(HAND_HALF))*(abs(d[13])+abs(d[14]))**2
 lower=min(palm15(a)[2][:,1].min(),palm15(b)[2][:,1].min())-fix["height"]-curve/8
 return (not possible or lower>=-1e-6),lower
def interval(a,b,o,fix):
 stack=[(a,b,0)];n=0
 while stack:
  lo,hi,dep=stack.pop();L=bound(lo,hi);m=metrics((lo+hi)/2,o);pl,pb=plane(lo,hi,fix)
  if L is None or min(m[:2])< -1e-9 or m[3]:return False,n
  if min(m[:2])>=L/2 and pl:n+=1;continue
  if dep>=15:return False,n
  mid=(lo+hi)/2;stack.extend([(lo,mid,dep+1),(mid,hi,dep+1)])
 return True,n
