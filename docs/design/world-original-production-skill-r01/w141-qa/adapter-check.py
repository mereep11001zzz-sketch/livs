from importlib.util import spec_from_file_location,module_from_spec
from scipy.spatial.transform import Rotation
import tempfile,struct,copy
D=ROOT/'w141-root';L=ROOT/'w141-ledger';spec=spec_from_file_location('qa141adapterledger',L/'door_ledger.py');m=module_from_spec(spec);spec.loader.exec_module(m);A,B=m.A,m.B;aya=m.SEED['actors'][0]
def decode(f):
 b=f.read_bytes();n,k=struct.unpack_from('<II',b,12);j=json.loads(b[20:20+n]);q=20+n;n2,k2=struct.unpack_from('<II',b,q);return j,b[q+8:q+8+n2]
def mat(n):
 M=np.eye(4)
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 M[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
def access(j,b,k):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];assert a['componentType']==5126 and a['type']=='VEC3';st=v.get('byteOffset',0)+a.get('byteOffset',0);return np.ndarray((a['count'],3),dtype='<f4',buffer=b,offset=st,strides=(v.get('byteStride',12),4)).copy()
def world(j):
 w={};nodes=j['nodes']
 def vis(i,A):
  n=nodes[i];M=A@mat(n);w[n['extras']['assetId']]=(n,M)
  for k in n.get('children',[]):vis(k,M)
 for i in j['scenes'][j.get('scene',0)]['nodes']:vis(i,np.eye(4))
 return w
def localfoot(j,b,id):
 n=next(n for n in j['nodes'] if n['extras']['assetId']==id+'-leaf');return np.concatenate([access(j,b,p['attributes']['POSITION']) for p in j['meshes'][n['mesh']]['primitives']])
old=ROOT/'w141-asset/FX01/asset.glb';new=ROOT/'w141-asset-aligned/FX01/asset.glb';j0,b0=decode(old);jn,bn=decode(new)
for id in ['FX01-A','FX01-B']:
 for key,j,b,align in [('old',j0,b0,False),('new',jn,bn,True)]:
  v=localfoot(j,b,id);bounds=np.array([v.min(0),v.max(0)]);target=np.array([[0,0,-.02],[.95,2.05,.02]]);ok=np.max(abs(bounds-target))<=1e-6;ck('FX01 '+key+' actual horizontal rectangle alignment '+id,ok==align,{'local_native_bounds_m':bounds.tolist(),'aligned':bool(ok),'scope':'2D horizontal footprint only; visual and W131 height distinct'})
with tempfile.TemporaryDirectory(prefix='qa141-bind-') as td:
 p=Path(td)/'ledger.db';m.create(p);cc=m.cmd('qa141-own-state',aya,'set_door_angle',{'door_id':A,'target_deg':37,'expected_revision':0},17);r=m.submit(p,cc);s=m.verify(p);ck('FX01 independent ledger state fresh accepted',r['status']=='accepted' and s['state']['doors'][A]['angle_deg']==37 and s['state']['doors'][B]['angle_deg']==0)
 state={'asset_sha256':sha(new),'instances':[{'id':k,'angle_deg':s['state']['doors'][k]['angle_deg'],'revision':s['state']['doors'][k]['revision']} for k in [A,B]]};st=P/'adapter-heldout-state.json';st.write_text(json.dumps(state,indent=2));(P/'adapter-heldout-ledger-verification.json').write_text(json.dumps(s,indent=2));out=P/'adapter-heldout-37-0.glb';report=P/'adapter-heldout-report.json';cp=subprocess.run(['python',str(D/'bind-static-state-r1.py'),str(new),str(st),str(out),str(report)],capture_output=True,text=True);ck('FX01 R1 adapter actual CLI on own persisted state',cp.returncode==0,cp.stderr[:500]);j,b=decode(out);w=world(j);angle=np.deg2rad(37);rot=np.array([[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]])
 ck('FX01 independent GLB geometry binary exact and nonhinge JSON unchanged',b==bn and all(x==y for x,y in zip(j['nodes'],jn['nodes']) if not x['extras']['assetId'].endswith('-hinge')))
 for k,id in [(A,'FX01-A'),(B,'FX01-B')]:
  deg=s['state']['doors'][k]['angle_deg'];a=np.deg2rad(deg);root=w[id][1][:3,3];latch=w[id+'-latch'][1][:3,3];want=np.array([.95*np.cos(a),1,-.95*np.sin(a)]);ck('FX01 actual R1 decoded world latch '+id,np.max(abs(latch-root-want))<1e-6)
  v=localfoot(j,b,id);M=w[id+'-leaf'][1];worldv=np.c_[v,np.ones(len(v))]@M.T[:,:3];R0=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]);ref=v@R0.T+root;ck('FX01 actual R1 decoded leaf world geometry '+id,np.max(abs(worldv-ref))<1e-6)
 bad=copy.deepcopy(state);bad['instances'][1]['id']=A;bf=Path(td)/'bad.json';bf.write_text(json.dumps(bad));cp=subprocess.run(['python',str(D/'bind-static-state-r1.py'),str(new),str(bf),str(Path(td)/'bad.glb'),str(Path(td)/'bad-result.json')],capture_output=True);ck('FX01 R1 adapter duplicate instance rejects actual call',cp.returncode!=0 and not (Path(td)/'bad.glb').exists())
pending('FX01 actual game render, physical frame/handle/height and live state collision integration','aligned static rectangle + persisted ledger projection only; no runtime, no continuous moving mesh proof, W131 height not same')
