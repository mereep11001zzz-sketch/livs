import struct,tempfile
from scipy.spatial.transform import Rotation
D=ROOT/'w141-asset';cli=D/'verify.py';G=read(D/'contract.json');C=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],float)
def decode(f):
 b=f.read_bytes();magic,ver,n=struct.unpack_from('<4sII',b);assert magic==b'glTF' and ver==2 and n==len(b);n0,k=struct.unpack_from('<II',b,12);assert k==0x4e4f534a;j=json.loads(b[20:20+n0]);q=20+n0;n1,k=struct.unpack_from('<II',b,q);assert k==0x004e4942 and q+8+n1==len(b);return j,b[q+8:]
def enc(j,b):
 p=json.dumps(j,separators=(',',':')).encode();p+=b' '*((-len(p))%4);b+=b'\0'*((-len(b))%4);return struct.pack('<4sII',b'glTF',2,12+8+len(p)+8+len(b))+struct.pack('<II',len(p),0x4e4f534a)+p+struct.pack('<II',len(b),0x004e4942)+b
def access(j,b,k):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}[a['componentType']]);n={'SCALAR':1,'VEC3':3}[a['type']];p=v.get('byteOffset',0)+a.get('byteOffset',0);s=v.get('byteStride',n*dt.itemsize);assert p+(a['count']-1)*s+n*dt.itemsize<=v.get('byteOffset',0)+v['byteLength']<=len(b);return np.ndarray((a['count'],n),dtype=dt,buffer=b,offset=p,strides=(s,dt.itemsize)).copy()
def mat(n):
 if 'matrix' in n:return np.asarray(n['matrix']).reshape(4,4).T
 M=np.eye(4);M[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
def transform(x,M):return np.c_[x,np.ones(len(x))]@M.T[:,:3]
def call(name,path,truth,expect,cmd=cli,key='pass'):
 r=subprocess.run(['python',str(cmd),str(path),str(truth)],capture_output=True,text=True,timeout=25)
 try:o=json.loads(r.stdout)
 except Exception:o={}
 ck('M25 '+name,(r.returncode==0)==expect and o.get(key) is expect,{'reason':o.get('reason'),'returncode':r.returncode,'triangles':o.get('triangles')});return o
for folder in [D/'M',D/'H',D/'FX01',P/'asset-holdout']:
 path=folder/'asset.glb';truthfile=folder/'source-truth.json';t=read(truthfile);j,b=decode(path);n=j['nodes'];rec={};name=folder.name
 def visit(i,W,parent):
  ob=n[i];id=ob['extras']['assetId'];m=mat(ob);A=W@m;rec[id]=A;tr=t['nodes'][id];det=np.linalg.det(m[:3,:3]);glob=np.linalg.det(A[:3,:3]);ck('M25 '+name+' '+id+' independent signed local/world matrices and intent',np.max(abs(m-C@np.array(tr['local'])@C.T))<1e-6 and np.max(abs(A-C@np.array(tr['world'])@C.T))<1e-6 and parent==tr['parent'] and ((det<0)==bool(tr['mirrorIntent'])) and ob['extras']['mirrorIntent']==tr['mirrorIntent'] and ob['extras']['unit']=='m')
  if 'mesh' in ob:
   expected=tr['triangles'];remain=list(range(len(expected)));maxe=np.zeros(3);mindot=1.;bad=[];count=0
   for p in j['meshes'][ob['mesh']]['primitives']:
    ix=access(j,b,p['indices']).reshape(-1,3);v=access(j,b,p['attributes']['POSITION']);norm=access(j,b,p['attributes']['NORMAL']);mref=tr['material'];given=j['materials'][p['material']];ck('M25 '+name+' '+id+' independent PBR/ID',mref['name']==given['name'] and all(np.max(abs(np.array(given['pbrMetallicRoughness'].get(k,d))-np.array(mref[k])))<=1e-6 for k,d in [('baseColorFactor',[1,1,1,1]),('metallicFactor',1),('roughnessFactor',1)]))
    for ii in ix:
     x=v[ii];nv=norm[ii];cand=[(np.max(abs(x-np.roll(transform(np.array(expected[k]['xyz']),C),s,axis=0))),k,s) for k in remain for s in range(3)]
     if not cand:bad.append('extra triangle');continue
     e,k,s=min(cand);remain.remove(k);q=expected[k];target=np.roll(transform(np.array(q['xyz']),C),s,axis=0);aw=transform(x,A);tw=transform(target,C@np.array(tr['world'])@C.T);ref=np.array(q['normal'])@C[:3,:3].T;maxe=np.maximum(maxe,[e,np.max(abs(aw-tw)),np.max(abs(nv-ref))]);cross=np.cross(aw[1]-aw[0],aw[2]-aw[0]);cross/=np.linalg.norm(cross);cross*=np.sign(glob);nw=nv@np.linalg.inv(A[:3,:3]);nw/=np.linalg.norm(nw,axis=1)[:,None];mindot=min(mindot,float((nw@cross).min()));count+=1
   ck('M25 '+name+' '+id+' actual triangles orientation corrected by determinant',not remain and not bad and count==len(expected) and np.all(maxe<=[1e-6,1e-5,1e-4]) and mindot>=.999,{'triangle_count':count,'max_errors':maxe.tolist(),'normal_min_dot':mindot,'det_global':float(glob)})
  for child in ob.get('children',[]):visit(child,A,id)
 for i in j['scenes'][j.get('scene',0)]['nodes']:visit(i,np.eye(4),None)
 ck('M25 '+name+' complete exact IDs',set(rec)==set(t['nodes']))
 if name=='FX01':
  for label,vec in [('A',[.95,1,0]),('B',[0,1,-.95])]:
   p=rec[f'FX01-{label}-hinge'][:3,3];q=rec[f'FX01-{label}-latch'][:3,3];ck('FX01 '+label+' actual hinge-latch offset',np.max(abs(q-p-vec))<=G['latch_m'] and abs(np.linalg.norm((q-p)[[0,2]])-.95)<=G['latch_m'],{'offset':(q-p).tolist()})
  ck('FX01 same shape distinct IDs',t['nodes']['FX01-A-leaf']['triangles']==t['nodes']['FX01-B-leaf']['triangles'] and 'FX01-A-leaf' in rec and 'FX01-B-leaf' in rec)
 if name=='asset-holdout':
  call('independent newly authored intentional nested mirrors',path,truthfile,True)
  import copy
  with tempfile.TemporaryDirectory(prefix='qa141-m25-') as q:
   dst=Path(q)/'bad.glb'
   for typ in ['authorization','unit','ID','index','normal','winding']:
    x=copy.deepcopy(j);bb=bytearray(b);root=x['nodes'][x['scenes'][0]['nodes'][0]]
    if typ=='authorization':root['extras']['mirrorIntent']=0
    elif typ=='unit':root['extras']['unit']='mm'
    elif typ=='ID':root['extras']['assetId']='wrong'
    else:
     prim=x['meshes'][0]['primitives'][0];a=x['accessors'][prim['attributes']['NORMAL'] if typ=='normal' else prim['indices']];v=x['bufferViews'][a['bufferView']];st=v.get('byteOffset',0)+a.get('byteOffset',0);fmt={5123:'<H',5125:'<I',5121:'<B',5126:'<f'}[a['componentType']]
     if typ=='index':struct.pack_into(fmt,bb,st,2**(struct.calcsize(fmt)*8)-1)
     elif typ=='normal':
      for k in range(3):z=struct.unpack_from('<f',bb,st+k*4)[0];struct.pack_into('<f',bb,st+k*4,-z)
     else:
      k=struct.calcsize(fmt);a0=bb[st:st+k];bb[st:st+k]=bb[st+k:st+2*k];bb[st+k:st+2*k]=a0
    dst.write_bytes(enc(x,bytes(bb)));call('independent heldout mutant '+typ,dst,truthfile,False)
# Previous positive-only actual callable and its own prior positive evidence. Mirror mutant not allowed under W140 contract.
old=W140/'w140-qa/asset-holdout';oldcli=W140/'w140-asset/verify.py';call('W140 positive scope replay',old/'asset.glb',old/'source-truth.json',True,oldcli,'pass_')
with tempfile.TemporaryDirectory(prefix='qa141-oldmirror-') as q:
 j,b=decode(old/'asset.glb');root=j['nodes'][j['scenes'][0]['nodes'][0]];scale=root.get('scale',[1,1,1]);scale[0]*=-1;root['scale']=scale;f=Path(q)/'mirror.glb';f.write_bytes(enc(j,b));call('W140 unauthorized flip is not accepted',f,old/'source-truth.json',False,oldcli,'pass_')
pending('M25 engine culling/articulated continuous motion and arbitrary assets','known static source only; determinant checks do not validate rendering engine or door simulation')
