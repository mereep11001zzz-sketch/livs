# Independently frozen heldouts from P03-ZIP-VERIFY-R01 contract; no producer test results read.
import tempfile,zipfile,stat,warnings,struct,copy
D=ROOT/'w140-qualification';contract=D/'contract.json';cp=sha(contract);cli=D/'verify_bundle.py'
ck('P03 contract independently pinned',cp.startswith('a6b4ec55'))
with tempfile.TemporaryDirectory(prefix='w140-qa-zip-') as td:
 t=Path(td);a=t/'case.zip';mf=t/'manifest.json';counter=0
 def man(data):return {'schema':'livs.bundle.sha256.v1','files':[{'path':k,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for k,v in sorted(data.items())]}
 def setmanifest(m):mf.write_bytes(json.dumps(m,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode() if isinstance(m,dict) else m)
 def writezip(data,compression=zipfile.ZIP_DEFLATED):
  with warnings.catch_warnings():
   warnings.simplefilter('ignore');
   with zipfile.ZipFile(a,'w',compression=compression) as z:
    for k,v in (data.items() if isinstance(data,dict) else data):z.writestr(k,v)
 def run(name,expect,A=None,M=None,mp=None,cpin=None):
  A=A or a;M=M or mf;p=subprocess.run(['python',str(cli),str(A),str(M),mp or sha(M),str(contract),cpin or cp],capture_output=True,text=True,timeout=30)
  try:o=json.loads(p.stdout);structured=type(o.get('eligible_by_bundle_content')) is bool
  except Exception:o={};structured=False
  outcome=p.returncode==0 and o.get('eligible_by_bundle_content') is True
  ok=structured and outcome==expect and ((p.returncode==0)==expect) and (expect or bool(o.get('error')))
  ck('P03 '+name,ok,{'expected_accept':expect,'returncode':p.returncode,'structured':structured,'eligible':o.get('eligible_by_bundle_content'),'error':o.get('error'),'stderr_sample':p.stderr[:350]})
  return o
 # Git independent trusted manifest is not generated from ZIP, verify blob SHA1 and all 268 digests by Git show.
 entries={}
 for path,oid in sorted(T.items()):
  if path.startswith(PREFIX) or path=='docs/design/README.md':
   name=path[len(PREFIX):] if path.startswith(PREFIX) else ''; local=(P/'w139-fixed-readme.md') if name=='README.md' else ROOT/'w139-design-index.md' if not name else ROOT/name; b=local.read_bytes();assert blob(b)==oid;entries[path]=b
 gm=man(entries);gmfile=P/'w139-git-independent-manifest.json';gmfile.write_text(json.dumps(gm,ensure_ascii=False,sort_keys=True,separators=(',',':')))
 arc=ROOT/'LIVS-WORLD139-verified-evidence.zip';o=run('Q01 actual W139 zip independent Git manifest',True,arc,gmfile)
 ck('P03 Q01 exact returned 268 paths bytes digest from Git',len(entries)==268 and o.get('members')==gm['files'] and o.get('uncompressed_bytes')==sum(len(b) for b in entries.values()))
 # Own novel heldout set includes Unicode precomposed accents/CJK, zero and binary data, two directory names.
 fixture={'検査/零.dat':b'','données/échantillon.bin':bytes(range(256))*7+b'\x00\xff','a/leaf.dat':b'payload-140','b/leaf.dat':b'\r\n\x00'};truth=man(fixture)
 for kind in [zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED]:
  writezip(fixture,kind);setmanifest(truth);o=run('Q02/Q06 novel Unicode, nested and binary with compression '+str(kind),True);ck('P03 Q02 independently matched member digest '+str(kind),o.get('members')==truth['files'])
 writezip({k:v for i,(k,v) in enumerate(fixture.items()) if i});setmanifest(truth);run('Q03 omitted empty member',False)
 writezip({**fixture,'extra.dat':b'x'});run('Q03 extra member',False)
 alter=dict(fixture);alter['a/leaf.dat']=b'payload-141';writezip(alter);run('Q03 altered same-size member',False)
 writezip(fixture);m=copy.deepcopy(truth);m['files'][0]['bytes']+=1;setmanifest(m);run('Q03 incorrect manifest byte count',False)
 m=copy.deepcopy(truth);m['files'][0]['sha256']='b'*64;setmanifest(m);run('Q03 incorrect manifest SHA',False)
 setmanifest(truth);run('Q03 wrong manifest digest pin',False,mp='0'*64);run('Q03 wrong contract digest pin',False,cpin='0'*64)
 writezip(list(fixture.items())+[('a/leaf.dat',b'payload-140')]);run('Q04 duplicate member names',False)
 for n in ['../x','/x','a\\leaf.dat','de\u0301comp.dat','NUL.txt','a/../b','a/./b','a//b','space.','\x01invalid']:
  writezip({n:b'x'});setmanifest(man({n:b'x'}));run('Q04 invalid path '+repr(n),False)
 for pair in [('F.dat','f.dat'),('a','a/child'),('É.dat','é.dat')]:
  raw={pair[0]:b'a',pair[1]:b'b'};writezip(raw);setmanifest(man(raw));run('Q04 colliding paths '+str(pair),False)
 sy=zipfile.ZipInfo('link');sy.create_system=3;sy.external_attr=(stat.S_IFLNK|0o777)<<16;writezip([(sy,b'target')]);setmanifest(man({'link':b'target'}));run('Q04 symbolic link',False)
 pipe=zipfile.ZipInfo('fifo');pipe.create_system=3;pipe.external_attr=(stat.S_IFIFO|0o600)<<16;writezip([(pipe,b'')]);setmanifest(man({'fifo':b''}));run('Q04 FIFO entry',False)
 writezip({'ok':b'abc'});setmanifest(man({'ok':b'abc'}));normal=a.read_bytes();normalm=mf.read_bytes()
 for n,raw in [('nonfinite',b'{"schema":"livs.bundle.sha256.v1","files":[NaN]}'),('duplicated key',b'{"schema":"livs.bundle.sha256.v1","schema":"livs.bundle.sha256.v1","files":[]}'),('huge integer',b'{"schema":"livs.bundle.sha256.v1","files":[{"path":"ok","bytes":123456789012345678901,"sha256":"'+b'a'*64+b'"}]}')]:
  setmanifest(raw);run('Q05 '+n,False)
 for v in [True,1.0,'3',268435457,-1]:
  m=man({'ok':b'abc'});m['files'][0]['bytes']=v;setmanifest(m);run('Q05 invalid/out of scope declared size '+repr(v),False)
 setmanifest(normalm);a.write_bytes(normal[:-3]);run('Q05 truncated archive',False)
 # Tamper payload bytes of a genuine raw-deflate member and verify structured rejection.
 a.write_bytes(normal);local=struct.unpack_from('<4s5H3I2H',normal);start=30+local[-2]+local[-1];corrupt=bytearray(normal);corrupt[start:start+3]=b'\xff\xff\xff';a.write_bytes(corrupt);run('Q05 heldout invalid deflate bitstream structured rejection',False)
 a.write_bytes(normal+b'extension');run('Q05 appended bytes',False)
 with a.open('wb') as f:f.truncate(536870913)
 run('Q05 actual sparse ZIP archive oversize',False)
 writezip({'ok':b'abc'},zipfile.ZIP_BZIP2);run('Q05 unsupported BZIP2',False)
 writezip({'ok':b'abc'},zipfile.ZIP_STORED);setmanifest(normalm);o=run('Q07 actual same CLI independent other archive and pin',True);ck('P03 Q07 independent exact content scope',o.get('members')==man({'ok':b'abc'})['files'] and 'not artifact quality' in o.get('scope',''))
