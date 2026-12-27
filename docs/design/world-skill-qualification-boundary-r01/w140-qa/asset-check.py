D=ROOT/'w140-asset';import struct,tempfile,copy
from scipy.spatial.transform import Rotation
G=read(D/'gates.json');C=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],float)
def decode(p):
 b=p.read_bytes();magic,version,n=struct.unpack_from('<4sII',b);assert magic==b'glTF' and version==2 and n==len(b);n0,k0=struct.unpack_from('<II',b,12);assert k0==0x4e4f534a;j=json.loads(b[20:20+n0]);q=20+n0;n1,k1=struct.unpack_from('<II',b,q);assert k1==0x004e4942 and q+8+n1==len(b);return j,b[q+8:]
def access(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]);N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',N*dt.itemsize);assert start+max(0,a['count']-1)*stride+N*dt.itemsize<=v.get('byteOffset',0)+v['byteLength']<=len(b)
 return np.ndarray((a['count'],N),dtype=dt,buffer=b,offset=start,strides=(stride,dt.itemsize)).copy()
def matrix(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 v=np.eye(4);v[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));v[:3,3]=n.get('translation',[0,0,0]);return v
def tf(p,M):return np.c_[p,np.ones(len(p))]@M.T[:,:3]
for folder in [D/'fixtures/A',D/'fixtures/B',D/'fixtures/H',P/'asset-holdout']:
 f=folder/'asset.glb';truth=read(folder/'source-truth.json');j,b=decode(f);name='asset '+folder.name;N=j['nodes'];nodes={};mi={i:r['extras']['livs_material_id'] for i,r in enumerate(j['materials'])}
 def visit(i,W,parent):
  n=N[i];id=n['extras']['livs_id'];A=W@matrix(n);nodes[id]=(i,A,parent);r=truth['nodes'][id];ck(name+' '+id+' actual independent world matrix and metadata',np.max(abs(A-C@np.array(r['world_matrix'])@C.T))<=1e-6 and r['parent']==parent and n['extras']['livs_unit']=='m')
  for k in n.get('children',[]):visit(k,A,id)
 for i in j['scenes'][j.get('scene',0)]['nodes']:visit(i,np.eye(4),None)
 ck(name+' exact identity graph',set(nodes)==set(truth['nodes']))
 for id,(i,M,par) in nodes.items():
  exp=truth['nodes'][id].get('triangles',[]);actual=[]
  if not exp:continue
  for prim in j['meshes'][N[i]['mesh']]['primitives']:
   ix=access(j,b,prim['indices']).reshape(-1,3);pos=access(j,b,prim['attributes']['POSITION']);norm=access(j,b,prim['attributes']['NORMAL']);uv=access(j,b,prim['attributes']['TEXCOORD_0']);
   for t in ix:actual.append((mi[prim['material']],pos[t],tf(pos[t],M),norm[t],uv[t]))
  remain=list(range(len(exp)));bad=[];maxerr=np.zeros(4)
  for mat,lc,wc,nc,uc in actual:
   match=[]
   for k in remain:
    x=exp[k]
    if mat!=x['material']:continue
    orig=tf(np.array(x['local']),C)
    for s in range(3):match.append((float(np.max(abs(lc-np.roll(orig,s,axis=0)))),k,s))
   if not match:bad.append('missing material/oriented tri');continue
   e,k,s=min(match);x=exp[k];remain.remove(k);u=np.array(x['uv']);u[:,1]=1-u[:,1];err=[e,np.max(abs(wc-np.roll(tf(np.array(x['world']),C),s,axis=0))),np.max(abs(nc-np.roll(np.array(x['normals'])@C[:3,:3].T,s,axis=0))),np.max(abs(uc-np.roll(u,s,axis=0)))];maxerr=np.maximum(maxerr,err)
  ck(name+' '+id+' independent oriented triangle, UV/normal and material assignment',not bad and not remain and len(exp)==len(actual) and np.all(maxerr<=[1e-6,1e-5,1e-4,1e-6]),{'maxerror':maxerr.tolist(),'triangles':len(actual)})
 for i,id in mi.items():
  a=j['materials'][i].get('pbrMetallicRoughness',{});s=truth['materials'][id];ck(name+' '+id+' independent PBR exact',all(np.max(abs(np.array(a.get(k,d))-np.array(s[k])))<=1e-6 for k,d in [('baseColorFactor',[1,1,1,1]),('metallicFactor',1),('roughnessFactor',1)]))
 # actual candidate callable on own new tetra fixture
 if folder==P/'asset-holdout':
  cli=D/'verify.py';p=subprocess.run(['python',str(cli),str(f),str(folder/'source-truth.json')],capture_output=True,text=True);res=json.loads(p.stdout);ck('asset QA independent Blender authored tetra GLB verifier CLI',p.returncode==0 and res['pass_'] and res['triangles']==8,res)
  with tempfile.TemporaryDirectory(prefix='qa-asset-') as t:
   dest=Path(t)/'bad.glb'
   def enc(j,b):
    a=json.dumps(j,separators=(',',':')).encode();a+=b' '*((-len(a))%4);b+=b'\0'*((-len(b))%4);return struct.pack('<4sII',b'glTF',2,12+8+len(a)+8+len(b))+struct.pack('<II',len(a),0x4e4f534a)+a+struct.pack('<II',len(b),0x004e4942)+b
   for k in ['units','axis','index']:
    z=copy.deepcopy(j);bb=bytearray(b)
    if k=='units':z['nodes'][0]['extras']['livs_unit']='cm'
    elif k=='axis':z['nodes'][0]['translation']=[0,0,0]
    else:
     p0=z['meshes'][0]['primitives'][0];a=z['accessors'][p0['indices']];v=z['bufferViews'][a['bufferView']];start=v.get('byteOffset',0)+a.get('byteOffset',0);dt={5123:'<H',5125:'<I',5121:'<B'}[a['componentType']];struct.pack_into(dt,bb,start,(1<<({'<H':16,'<I':32,'<B':8}[dt]))-1)
    dest.write_bytes(enc(z,bytes(bb)));p=subprocess.run(['python',str(cli),str(dest),str(folder/'source-truth.json')],capture_output=True,text=True);res=json.loads(p.stdout);ck('asset QA independent '+k+' mutant refused',p.returncode!=0 and res['pass_'] is False,res)
pending('asset rigged/animated, arbitrary format/runtime, materials/rendering aesthetics','restricted original static triangles, exact geometry and source metadata; no engine or human quality acceptance')
