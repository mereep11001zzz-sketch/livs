"""Independent restricted glTF 2.0 / GLB decoder; no Blender or importer library."""
from pathlib import Path
import json,struct,sys,math
import numpy as np
G=json.loads((Path(__file__).resolve().parent/'gates.json').read_text())
C=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],float)
CT={5120:('i1',1),5121:('u1',1),5122:('<i2',2),5123:('<u2',2),5125:('<u4',4),5126:('<f4',4)}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
class Reject(ValueError):pass
def require(cond,why):
 if not cond:raise Reject(why)
def load(path):
 p=Path(path)
 if p.suffix=='.glb':
  x=p.read_bytes();require(len(x)>=20,'GLB truncation');magic,ver,length=struct.unpack_from('<4sII',x);require(magic==b'glTF' and ver==2 and length==len(x),'GLB header length/version')
  chunks=[];i=12
  while i<len(x):
   require(i+8<=len(x),'GLB chunk header');n,k=struct.unpack_from('<II',x,i);i+=8;require(n%4==0 and i+n<=len(x),'GLB chunk range/alignment');chunks.append((k,x[i:i+n]));i+=n
  require(len(chunks)==2 and chunks[0][0]==0x4e4f534a and chunks[1][0]==0x004e4942,'unsupported GLB chunk structure')
  try:j=json.loads(chunks[0][1]);bins=[chunks[1][1]]
  except Exception as e:raise Reject('invalid GLB JSON') from e
  require(len(j.get('buffers',[]))==1 and 'uri' not in j['buffers'][0],'GLB buffer contract')
 else:
  try:j=json.loads(p.read_text())
  except Exception as e:raise Reject('invalid glTF JSON') from e
  bins=[]
  for b in j.get('buffers',[]):
   uri=b.get('uri','');require(uri and not uri.startswith(('/', '\\','data:')) and ':' not in uri and '..' not in Path(uri).parts and Path(uri).name==uri,'unsafe/unsupported buffer URI')
   f=p.parent/uri;require(f.exists(),'buffer missing');bins.append(f.read_bytes())
 require(j.get('asset',{}).get('version')=='2.0','asset version')
 require(not j.get('extensionsRequired') and not any(j.get(k) for k in ('skins','animations','images','textures','cameras')),'unsupported glTF feature')
 require(len(j.get('buffers',[]))==len(bins),'buffer count')
 for m,b in zip(j['buffers'],bins):
  n=m['byteLength'];require(type(n)==int and n>=0 and n<=len(b)<=n+3,'buffer length')
 return j,bins
def read_accessor(j,bins,i):
 require(type(i)==int and 0<=i<len(j['accessors']),'accessor index')
 a=j['accessors'][i];require('sparse' not in a and not a.get('normalized',False),'unsupported sparse/normalized')
 vi=a['bufferView'];require(type(vi)==int and 0<=vi<len(j['bufferViews']),'bufferView index');v=j['bufferViews'][vi];typ=a['componentType'];shape=a['type'];require(typ in CT and shape in NC,'accessor type')
 dt,size=CT[typ];k=NC[shape];n=a['count'];require(type(n)==int and n>0,'accessor count')
 bi=v['buffer'];require(type(bi)==int and 0<=bi<len(bins),'buffer index')
 start=v.get('byteOffset',0);vlen=v['byteLength'];off=a.get('byteOffset',0);stride=v.get('byteStride',size*k)
 require(all(type(q)==int for q in (start,vlen,off,stride)) and min(start,vlen,off)>=0 and stride>=size*k and stride%size==0 and (start+off)%size==0 and off+(n-1)*stride+size*k<=vlen and start+vlen<=j['buffers'][bi]['byteLength'],'accessor/view range')
 arr=np.ndarray((n,k),dtype=np.dtype(dt),buffer=bins[bi],offset=start+off,strides=(stride,size)).copy()
 require(np.all(np.isfinite(arr)),'nonfinite accessor')
 for kx,fn in [('min',np.min),('max',np.max)]:
  if kx in a:require(np.max(abs(np.asarray(a[kx])-fn(arr,axis=0)))<=1e-6,'accessor declared bounds')
 return arr
def matrix(node):
 if 'matrix' in node:
  require(not any(k in node for k in ('translation','rotation','scale')) and len(node['matrix'])==16,'matrix/TRS conflict')
  M=np.array(node['matrix'],float).reshape(4,4,order='F');require(np.all(np.isfinite(M)) and err(M[3],np.array([0,0,0,1]))<1e-8 and np.linalg.det(M[:3,:3])>0,'invalid affine matrix');return M
 t=np.array(node.get('translation',[0,0,0]),float);s=np.array(node.get('scale',[1,1,1]),float);q=np.array(node.get('rotation',[0,0,0,1]),float)
 require(t.shape==(3,) and s.shape==(3,) and q.shape==(4,) and np.all(np.isfinite(np.r_[t,s,q])) and np.all(s>0) and abs(np.linalg.norm(q)-1)<1e-5,'invalid TRS')
 x,y,z,w=q/np.linalg.norm(q)
 R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
 M=np.eye(4);M[:3,:3]=R@np.diag(s);M[:3,3]=t;return M
def points(p,M):return (np.c_[p,np.ones(len(p))]@M.T)[:,:3]
def err(a,b):return float(np.max(abs(a-b)))
def verify(path,truth_path):
 j,bins=load(path);truth=json.loads(Path(truth_path).read_text());tn=truth['nodes'];tm=truth['materials']
 require(truth['unit']=='m' and truth['source_axis']=='Z_UP','source truth units')
 nodes=j['nodes'];ids=[n.get('extras',{}).get('livs_id') for n in nodes]
 require(len(ids)==len(set(ids)) and set(ids)==set(tn),'node identity/count mismatch')
 mats=j['materials'];mid=[];merr=0
 for n in mats:
  id=n.get('extras',{}).get('livs_material_id');require(id in tm and id not in mid,'material ID invalid/duplicate');mid.append(id)
  vals=n.get('pbrMetallicRoughness',{})
  for k,d in [('baseColorFactor',[1,1,1,1]),('metallicFactor',1),('roughnessFactor',1)]:
   e=err(np.asarray(vals.get(k,d)),np.asarray(tm[id][k]));merr=max(merr,e);require(e<=G['material_abs'],'PBR material property mismatch')
 # Blender may omit unused material; require all used materials exact as triangle checks.
 expected_materials={t['material'] for n in tn.values() for t in n.get('triangles',[])}
 require(set(mid)==expected_materials,'material set mismatch')
 si=j.get('scene',0);require(type(si)==int and 0<=si<len(j['scenes']),'scene index');root=j['scenes'][si]['nodes'];visited={};parent={};mmerr=0
 def visit(i,M,par):
  require(type(i)==int and 0<=i<len(nodes) and i not in visited,'cycle/shared child/invalid node')
  n=nodes[i];id=ids[i];ex=n.get('extras',{})
  require(ex.get('livs_schema')=='M25-static-v1' and ex.get('livs_unit')=='m' and ex.get('livs_kind')==tn[id]['kind'],'metadata unit/schema/kind')
  require(par==tn[id]['parent'],'parent hierarchy mismatch')
  W=M@matrix(n);require(np.all(np.isfinite(W)),'nonfinite matrix')
  target=C@np.asarray(tn[id]['world_matrix'])@C.T
  e=err(W,target);require(e<=G['node_matrix_abs'],'world matrix/axis mismatch')
  visited[i]=W;parent[i]=par
  for k in n.get('children',[]):visit(k,W,id)
 for i in root:visit(i,np.eye(4),None)
 require(len(visited)==len(nodes),'unreachable node')
 mmerr=max(err(W,C@np.array(tn[ids[i]]['world_matrix'])@C.T) for i,W in visited.items())
 meshes=j['meshes'];le=we=ne=ue=0;nt=0;records=[]
 for i,W in visited.items():
  n=nodes[i];id=ids[i];expected=tn[id].get('triangles',[])
  if not expected:require('mesh' not in n,'assembly changed to mesh');continue
  mi=n['mesh'];require(type(mi)==int and 0<=mi<len(meshes),'mesh index');m=meshes[mi];actual=[]
  for p in m['primitives']:
   require(p.get('mode',4)==4 and 'indices' in p and type(p.get('material'))==int and 0<=p['material']<len(mid),'unsupported topology')
   idx=read_accessor(j,bins,p['indices']);require(idx.shape[1]==1 and np.issubdtype(idx.dtype,np.unsignedinteger) and len(idx)%3==0,'bad triangle indices')
   at=p['attributes'];require(set(at)=={'POSITION','NORMAL','TEXCOORD_0'},'attribute contract')
   pos=read_accessor(j,bins,at['POSITION']);norm=read_accessor(j,bins,at['NORMAL']);uv=read_accessor(j,bins,at['TEXCOORD_0'])
   require(pos.shape==norm.shape and pos.shape[1]==3 and uv.shape==(len(pos),2) and pos.dtype==np.float32 and norm.dtype==np.float32 and uv.dtype==np.float32 and np.max(idx)<len(pos),'attribute/index bounds')
   require(np.max(abs(np.linalg.norm(norm,axis=1)-1))<1e-5,'normal not normalized')
   for t in idx.reshape(-1,3):
    local=pos[t];world=points(local,W);require(np.linalg.norm(np.cross(local[1]-local[0],local[2]-local[0]))>1e-10,'degenerate triangle')
    actual.append(dict(local=local,world=world,norm=norm[t],uv=uv[t],mat=mid[p['material']]))
  require(len(actual)==len(expected),'triangle count mismatch')
  remaining=list(range(len(expected)))
  for a in actual:
   best=None
   for k in remaining:
    e=expected[k]
    if e['material']!=a['mat']:continue
    loc=points(np.array(e['local']),C)
    for shift in range(3):
     ce=err(np.roll(loc,shift,axis=0),a['local'])
     if best is None or ce<best[0]:best=(ce,k,shift)
   require(best is not None and best[0]<=G['local_vertex_abs_m'],'oriented local triangle or material assignment mismatch')
   ce,k,shift=best;e=expected[k];remaining.remove(k)
   world=np.roll(points(np.array(e['world']),C),shift,axis=0)
   norm=np.roll(np.array(e['normals'])@C[:3,:3].T,shift,axis=0)
   uv=np.array(e['uv']);uv[:,1]=1-uv[:,1];uv=np.roll(uv,shift,axis=0)
   w=err(world,a['world']);ne0=err(norm,a['norm']);ue0=err(uv,a['uv'])
   require(w<=G['world_vertex_abs_m'],'world position mismatch');require(ne0<=G['normal_abs'],'corner normal mismatch '+id+' '+str(ne0)+' '+str(norm)+' '+str(a['norm']));require(ue0<=G['uv_abs'],'UV mismatch')
   le=max(le,ce);we=max(we,w);ne=max(ne,ne0);ue=max(ue,ue0);nt+=1
  require(not remaining,'missing triangle')
  records.append(dict(node=id,triangles=len(actual),world_bounds_min=np.min([t['world'] for t in actual],axis=(0,1)).tolist(),world_bounds_max=np.max([t['world'] for t in actual],axis=(0,1)).tolist()))
 return dict(pass_=True,case=truth['case'],file=str(Path(path).name),node_count=len(nodes),material_count=len(mid),triangles=nt,max_local_abs_m=le,max_world_abs_m=we,max_node_matrix_abs=mmerr,max_material_abs=merr,max_normal_abs=ne,max_uv_abs=ue,node_records=records)
if __name__=='__main__':
 try:print(json.dumps(verify(sys.argv[1],sys.argv[2]),indent=2))
 except (Reject,ValueError,KeyError,IndexError,TypeError,OverflowError,struct.error) as e:
  print(json.dumps(dict(pass_=False,reason=str(e))));sys.exit(1)
