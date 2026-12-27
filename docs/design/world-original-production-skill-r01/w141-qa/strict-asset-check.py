# W141 R2 independently challenged by static scope boundary, then strict successor retested.
import struct,tempfile,copy
D=ROOT/'w141-asset';S=ROOT/'w141-asset-r3-strict';f=P/'asset-holdout/asset.glb';truth=P/'asset-holdout/source-truth.json';raw=f.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=raw[28+n:]
def encode(data,buf=b):
 s=data if isinstance(data,bytes) else json.dumps(data,separators=(',',':')).encode();s+=b' '*((-len(s))%4);return struct.pack('<4sII',b'glTF',2,28+len(s)+len(buf))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(buf),0x004e4942)+buf
mut={}
for name in ['BLEND','emissive','sidedness','scene-index','unexpected-channel','texture','duplicate-JSON','float-overflow']:
 x=copy.deepcopy(j)
 if name=='BLEND':x['materials'][0]['alphaMode']='BLEND'
 elif name=='emissive':x['materials'][0]['emissiveFactor']=[.4,.1,.2]
 elif name=='sidedness':x['materials'][0]['doubleSided']=not bool(x['materials'][0].get('doubleSided',False));assert x['materials'][0]!=j['materials'][0]
 elif name=='scene-index':x['scene']=-1
 elif name=='unexpected-channel':x['materials'][0]['fooUnsupported']=True
 elif name=='texture':x['materials'][0]['pbrMetallicRoughness']['baseColorTexture']={'index':0}
 elif name=='duplicate-JSON':x=b'{"scene":-1,'+json.dumps(x,separators=(',',':')).encode()[1:]
 else:x=b'{"unusedOverflow":1e999,'+json.dumps(x,separators=(',',':')).encode()[1:]
 mut[name]=encode(x)
def call(cli,path):
 r=subprocess.run(['python',str(cli),str(path),str(truth)],capture_output=True,text=True,timeout=20)
 try:o=json.loads(r.stdout)
 except Exception:o={}
 key='strict_preflight' if 'strict_preflight' in o else 'pass';return r.returncode==0 and o.get(key) is True,{'returncode':r.returncode,'result':o.get(key),'reason':o.get('reason'),'structured':isinstance(o.get(key),bool)}
with tempfile.TemporaryDirectory(prefix='qa141-strict-') as td:
 q=Path(td);bad=[]
 r2=D/'verify.py';r3=S/'verify.py';r3alt=S/'strict.py';r3=r3 if r3.exists() else r3alt
 for name,data in mut.items():
  p=q/(name+'.glb');p.write_bytes(data);v,rec=call(r2,p);ck('M25 REJECTED R2 independent '+name+' unsupported input refused',not v,rec)
  if not v and not rec['structured']:pending('R2 '+name+' structured refusal','unstructured')
  if r3.exists():v,rec=call(r3,p);ck('M25 R3 independent '+name+' unsupported input structured refusal',not v and rec['structured'] and rec['returncode']!=0,rec)
 if r3.exists():v,rec=call(r3,f);ck('M25 R3 independent heldout positive actual CLI',v,rec)
 else:pending('M25 R3 independent strict rerun','new actual verifier not complete yet')
