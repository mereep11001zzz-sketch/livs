from pathlib import Path
import json,struct,copy,hashlib
import strict
P=Path(__file__).resolve().parent;B=P.parent;N=P/'negative';N.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def assess(path,t,expected):
 try:strict.preflight(path,t);actual=True;reason='accepted'
 except Exception as e:actual=False;reason=str(e)
 return {'file':str(path.relative_to(B)),'expected_accept':expected,'actual_accept':actual,'pass':actual==expected,'reason':reason,'sha256':sha(path)}
rows=[]
for p in [B/'w141-asset'/c for c in ('M','H','FX01')]+[B/'w141-asset-aligned/FX01',B/'w141-qa/asset-holdout']:
 for e in ('glb','gltf'):
  if (p/('asset.'+e)).exists():rows.append(assess(p/('asset.'+e),p/'source-truth.json',True))
M=B/'w141-asset/M';t=M/'source-truth.json';j,bins=strict.r1.load(M/'asset.glb');raw=bins[0]
for p in sorted((B/'w141-asset/negative').glob('*.glb')):rows.append(assess(p,t,False))
for p in sorted((B/'w141-root/asset-negative-audit').glob('*.glb')):
 same=sha(p)==sha(M/'asset.glb');rows.append(assess(p,t,same))
def pack(text,b):
 z=text.encode();z+=b' '*((-len(z))%4);b+=b'\0'*((-len(b))%4);body=struct.pack('<II',len(z),0x4e4f534a)+z+struct.pack('<II',len(b),0x004e4942)+b
 return struct.pack('<4sII',b'glTF',2,len(body)+12)+body
def modify(name,fn=None,rawfn=None):
 x=copy.deepcopy(j)
 if fn:fn(x)
 text=json.dumps(x,separators=(',',':'))
 if rawfn:text=rawfn(text)
 p=N/(name+'.glb');p.write_bytes(pack(text,raw));rows.append(assess(p,t,False))
def fields(x):return x['materials'][0]['pbrMetallicRoughness']
modify('unknown-material',lambda x:x['materials'][0].update(foo=1))
modify('base-texture',lambda x:fields(x).update(baseColorTexture={'index':0}))
modify('normal-texture',lambda x:x['materials'][0].update(normalTexture={'index':0}))
modify('alpha-cutoff',lambda x:x['materials'][0].update(alphaCutoff=.5))
modify('alpha-factor',lambda x:fields(x)['baseColorFactor'].__setitem__(3,.5))
modify('omitted-sidedness',lambda x:x['materials'][0].pop('doubleSided'))
modify('extra-scene',lambda x:x['scenes'].append(copy.deepcopy(x['scenes'][0])))
modify('bool-scene',lambda x:x.update(scene=False))
modify('node-extension',lambda x:x['nodes'][0].update(extensions={'UNKNOWN':{}}))
modify('top-extension',lambda x:x.update(extensionsUsed=['UNKNOWN']))
modify('morph',lambda x:x['meshes'][0]['primitives'][0].update(targets=[{'POSITION':0}]))
modify('mesh-weights',lambda x:x['meshes'][0].update(weights=[1]))
modify('skin',lambda x:x.update(skins=[{'joints':[0]}]))
modify('missing-position-bounds',lambda x:x['accessors'][0].pop('min'))
modify('wrong-bound-dimension',lambda x:x['accessors'][0].update(max=[0]))
modify('bounds-order',lambda x:x['accessors'][0].update(min=[2,2,2]))
modify('boolean-index',lambda x:x['meshes'][0]['primitives'][0].update(indices=True))
modify('unused-material',lambda x:x['materials'].append(copy.deepcopy(x['materials'][0])))
modify('unused-mesh',lambda x:x['meshes'].append(copy.deepcopy(x['meshes'][0])))
modify('unused-accessor',lambda x:x['accessors'].append(copy.deepcopy(x['accessors'][0])))
modify('duplicate-key',rawfn=lambda s:s.replace('"scene":0','"scene":1,"scene":0',1))
modify('nested-duplicate-key',rawfn=lambda s:s.replace('"doubleSided":true','"doubleSided":false,"doubleSided":true',1))
modify('nan',lambda x:x['materials'][0].update(emissiveFactor=[float('nan'),0,0]))
modify('infinity',lambda x:x['materials'][0].update(emissiveFactor=[float('inf'),0,0]))
modify('overflow',rawfn=lambda s:s.replace('"scene":0','"scene":1e999',1))
assert all(r['pass'] for r in rows),[r for r in rows if not r['pass']]
out={'contract_sha256':sha(P/'contract.json'),'r2_verifier_sha256':sha(B/'w141-asset/verify.py'),'counts':{'valid_accepts':sum(r['expected_accept'] for r in rows),'negative_rejects':sum(not r['expected_accept'] for r in rows)},'results':rows}
(P/'result.json').write_text(json.dumps(out,indent=2));print(out['counts'])
