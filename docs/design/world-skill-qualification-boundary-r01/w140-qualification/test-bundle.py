"""Author tests, fixed contract prior to candidate implementation. Independent reviewer uses separate tests."""
from pathlib import Path
import tempfile, subprocess,sys,json,hashlib,zipfile,warnings,stat,struct
P=Path(__file__).resolve().parent;C=P/'contract.json'
CP=hashlib.sha256(C.read_bytes()).hexdigest()
def h(b):return hashlib.sha256(b).hexdigest()
def manifest(rows):return {'schema':'livs.bundle.sha256.v1','files':[{'path':k,'bytes':len(v),'sha256':h(v)} for k,v in rows]}
with tempfile.TemporaryDirectory() as d:
 r=Path(d);m=r/'manifest.json';a=r/'bundle.zip'
 base=[('a/空.txt',b''),('b/abc.bin',bytes(range(256))),('c/d.txt',b'review\n')]
 cases=[]
 def write_zip(rows, compress=zipfile.ZIP_DEFLATED):
  with warnings.catch_warnings():
   warnings.simplefilter('ignore')
   with zipfile.ZipFile(a,'w',compression=compress) as z:
    for k,v in rows:z.writestr(k,v)
 def run(name,rows=None,man=None,expected=False,cp=CP,mp=None,raw=None,mutate=None):
  if rows is not None:write_zip(rows)
  data=json.dumps(manifest(base) if man is None else man,ensure_ascii=False).encode() if raw is None else raw
  m.write_bytes(data)
  if mutate:mutate(a)
  p=subprocess.run([sys.executable,str(P/'verify_bundle.py'),str(a),str(m),h(data) if mp is None else mp,str(C),cp],capture_output=True,text=True)
  out=json.loads(p.stdout);good=p.returncode==0 and out.get('eligible_by_bundle_content') is True
  assert good==expected,(name,p.returncode,out,p.stderr)
  assert not p.stderr,(name,p.stderr)
  cases.append({'case':name,'expected':expected,'actual':good,'exit':p.returncode,'error':out.get('error'),'pass':True})
 run('normal mixed binary NFC and empty',base,expected=True)
 write_zip(base,zipfile.ZIP_STORED);run('stored normal',expected=True)
 run('missing',base[:-1]);run('additional',base+[('surplus',b'x')]);run('changed content',[(k,b'X'+v[1:] if v else v) for k,v in base])
 wrong=manifest(base);wrong['files'][1]['bytes']+=1;run('wrong size',base,wrong)
 wrong=manifest(base);wrong['files'][1]['sha256']='f'*64;run('wrong digest',base,wrong)
 run('wrong manifest pin',base,mp='f'*64);run('wrong contract pin',base,cp='f'*64)
 for name,path in [('traversal','a/../bad'),('absolute','/bad'),('backslash','a\\b'),('unicode decomposed','e\u0301.txt'),('reserved Windows name','AUX.txt'),('trailing dot','x.'),('control names','x\u0001'),('file directory collision','a/空.txt/x'),('casefold file path collision','A/空.txt')]:
  rows=base+[(path,b'x')];run(name,rows,manifest(rows))
 run('duplicate ZIP',base+[base[-1]])
 wrong=manifest(base);wrong['files'].append(wrong['files'][0]);run('duplicate manifest path',base,wrong)
 for name,data in [('duplicate JSON key',b'{"schema":"livs.bundle.sha256.v1","schema":"livs.bundle.sha256.v1","files":[]}'),('nan',b'{"schema":"livs.bundle.sha256.v1","files":[{"path":"x","bytes":NaN,"sha256":"0"}]}'),('huge integer',b'{"schema":"livs.bundle.sha256.v1","files":[{"path":"x","bytes":'+b'9'*401+b',"sha256":"0"}]}'),('float',b'{"schema":"livs.bundle.sha256.v1","files":[{"path":"x","bytes":1.0,"sha256":"0"}]}'),('wrong JSON type',b'{"schema":"livs.bundle.sha256.v1","files":"x"}')]:
  run(name,base,raw=data)
 wrong=manifest(base);wrong['files'][0]['bytes']=True;run('boolean size',base,wrong)
 wrong=manifest(base);wrong['files'][0]['bytes']=268435457;run('oversized member metadata',base,wrong)
 # symlink entry
 with zipfile.ZipFile(a,'w') as z:
  for k,v in base:
   if k==base[-1][0]:
    i=zipfile.ZipInfo(k);i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(i,v)
   else:z.writestr(k,v)
 run('symlink')
 write_zip(base,zipfile.ZIP_BZIP2);run('unsupported compression')
 run('corrupt header',base,mutate=lambda p:p.write_bytes(b'BAAD'+p.read_bytes()[4:]))
 run('trailing bytes',base,mutate=lambda p:p.write_bytes(p.read_bytes()+b'extra'))
 run('truncated',base,mutate=lambda p:p.write_bytes(p.read_bytes()[:-8]))
 def corrupt(p):
  x=bytearray(p.read_bytes());withopen=zipfile.ZipFile(p);i=withopen.infolist()[1];withopen.close()
  f=i.header_offset+30+len(i.filename.encode());x[f+5]^=3;p.write_bytes(x)
 run('corrupt compressed payload',base,mutate=corrupt)
 def invalid_deflate(p):
  x=bytearray(p.read_bytes());z=zipfile.ZipFile(p);i=z.infolist()[1];z.close()
  f=i.header_offset+30+len(i.orig_filename.encode());x[f]=0x07 # invalid reserved DEFLATE block type
  p.write_bytes(x)
 run('invalid DEFLATE bitstream structured rejection',base,mutate=invalid_deflate)
 (P/'author-test-results.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
 print(len(cases),'author tests passed')
