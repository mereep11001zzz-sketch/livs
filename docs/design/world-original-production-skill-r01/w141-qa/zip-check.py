import tempfile,zipfile,copy,warnings,struct
D=W140/'w140-qualification';c=D/'contract.json';cli=D/'verify_bundle.py';cp='a6b4ec55500219496decd8c05dae6577bb022612fb1fd81cb990a37f8f477497';ck('P03 exact reused frozen verifier/contract',sha(c)==cp and sha(cli)=='acf1cca6137d97b249de3d0350e4e57a839b4c92f13e2b456bcb72b428350741')
# Predeclared independent source bytes, not derived from archive; store expected source fixture separately.
S={'qa/零-length':b'','qa/étude.bin':bytes([0,255,17,29,43])*181,'pose-A/door-state.json':b'{"fixture":"FX01","pose":"closed","hinge":[0,0,0],"latch":[0.95,0,0]}','pose-B/door-state.json':b'{"fixture":"FX01","pose":"open","hinge":[0,0,0],"latch":[0,0,-0.95]}'}
manifest={'schema':'livs.bundle.sha256.v1','files':[{'path':k,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for k,v in sorted(S.items())]}
(P/'P03-independent-source.json').write_text(json.dumps({k:v.hex() for k,v in S.items()},ensure_ascii=False,indent=2));(P/'P03-independent-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
with tempfile.TemporaryDirectory(prefix='w141-zip-qa-') as td:
 p=Path(td);a=p/'new.zip';m=p/'manifest.json';m.write_bytes((P/'P03-independent-manifest.json').read_bytes());pin=sha(m)
 def zfile(x,compression=zipfile.ZIP_STORED):
  with warnings.catch_warnings():
   warnings.simplefilter('ignore')
   with zipfile.ZipFile(a,'w',compression=compression) as z:
    for k,v in (x.items() if isinstance(x,dict) else x):z.writestr(k,v)
 def call(name,expected,mpin=pin):
  r=subprocess.run(['python',str(cli),str(a),str(m),mpin,str(c),cp],capture_output=True,text=True,timeout=25)
  try:o=json.loads(r.stdout)
  except Exception:o={}
  ck('P03 independent reuse '+name,(r.returncode==0)==expected and o.get('eligible_by_bundle_content') is expected and (expected or bool(o.get('error'))),{'returncode':r.returncode,'output':o if not expected else {k:o.get(k) for k in ('file_count','uncompressed_bytes','scope')}})
  return o
 for compression in [zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED]:
  zfile(S,compression);o=call('actual new file group type '+str(compression),True);ck('P03 independent new file group digest '+str(compression),o.get('members')==manifest['files'])
 zfile({**S,'pose-B/door-state.json':S['pose-A/door-state.json']});call('accidental endpoint replacement',False)
 zfile(list(S.items())+[('pose-A/door-state.json',S['pose-A/door-state.json'])]);call('duplicate actual ZIP',False)
 zfile({**S,'../unexpected':b'no'});call('unsafe parent path',False)
 zfile(S);call('mismatched trusted expected pin',False,'0'*64)
 # Corrupt raw-deflate member, historical rejected R0 failure must stay rejected with structured output.
 zfile(S,zipfile.ZIP_DEFLATED);raw=bytearray(a.read_bytes());z=zipfile.ZipFile(a);info=next(x for x in z.infolist() if x.file_size>0);z.close();local=struct.unpack_from('<4s5H3I2H',raw,info.header_offset);start=info.header_offset+30+local[-2]+local[-1];raw[start:start+3]=b'\xff\xff\xff';a.write_bytes(raw);call('corrupted deflate bitstream structured non-success',False)
