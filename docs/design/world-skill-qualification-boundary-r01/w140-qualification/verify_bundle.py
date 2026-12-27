"""Scope-limited, non-extracting content verification for ZIP review bundles.
CLI: verify_bundle.py ARCHIVE MANIFEST EXPECTED_MANIFEST_SHA256 CONTRACT EXPECTED_CONTRACT_SHA256
No arbitrary executable inputs. Pins must come from independent trusted storage.
"""
from pathlib import Path, PurePosixPath
import sys, json, hashlib, re, unicodedata, zipfile, stat, math, struct, binascii, zlib
HASH=re.compile(r'^[0-9a-f]{64}$')
LIMITS={'manifest_bytes':16777216,'archive_bytes':536870912,'member_bytes':268435456,'total_uncompressed_bytes':536870912,'entry_count':20000}
RESERVED={'CON','PRN','AUX','NUL',*(f'COM{x}' for x in range(1,10)),*(f'LPT{x}' for x in range(1,10))}
class Reject(Exception):pass
def need(ok,msg):
 if not ok:raise Reject(msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def read_strict(data):
 def pairs(seq):
  out={}
  for k,v in seq:
   need(k not in out,'duplicate JSON key')
   out[k]=v
  return out
 def constant(v):raise Reject('nonfinite numeric')
 def integer(s):
  need(len(s.lstrip('-'))<=19,'integer out of scope')
  return int(s)
 def float_reject(s):raise Reject('floating point out of scope')
 return json.loads(data.decode('utf-8'),object_pairs_hook=pairs,parse_constant=constant,parse_int=integer,parse_float=float_reject)
def checked_json(p,pin):
 need(p.is_file() and p.stat().st_size<=LIMITS['manifest_bytes'],'JSON file missing/too large')
 data=p.read_bytes();need(isinstance(pin,str) and HASH.fullmatch(pin) and digest(data)==pin,'pin mismatch')
 return read_strict(data)
def pathkey(p):
 need(isinstance(p,str) and bool(p) and len(p)<=4096,'invalid path')
 need(p==unicodedata.normalize('NFC',p),'non-NFC path')
 need(not ('\\' in p or ':' in p or p.startswith('/') or p.endswith('/')),'absolute/ambiguous path')
 need(all(unicodedata.category(x)[0]!='C' for x in p),'control/format path')
 for part in p.split('/'):
  need(part not in ('','.','..') and not part.endswith(('.', ' ')),'ambiguous path component')
  need(part.split('.')[0].upper() not in RESERVED,'reserved path component')
  need(not any(x in part for x in '<>:"|?*'),'unsupported path character')
 return unicodedata.normalize('NFC',p.casefold())
def path_set(paths):
 seen=set();fold=set()
 for p in paths:
  q=pathkey(p)
  need(p not in seen and q not in fold,'duplicate or casefold collision')
  seen.add(p);fold.add(q)
 # file paths may not also be implicit parent directories (casefold checked)
 for q in fold:
  bits=q.split('/')
  for i in range(1,len(bits)):
   need('/'.join(bits[:i]) not in fold,'file/directory collision')
 return seen
def validate_manifest(m):
 need(isinstance(m,dict) and set(m)=={'schema','files'},'manifest schema')
 need(m['schema']=='livs.bundle.sha256.v1' and isinstance(m['files'],list) and 0<len(m['files'])<=LIMITS['entry_count'],'manifest file count/schema')
 expect={}
 for f in m['files']:
  need(isinstance(f,dict) and set(f)=={'path','bytes','sha256'},'entry schema')
  size=f['bytes'];need(type(size) is int and 0<=size<=LIMITS['member_bytes'],'member size')
  need(isinstance(f['sha256'],str) and HASH.fullmatch(f['sha256']),'invalid digest')
  # validate before converting to dict
  pathkey(f['path'])
  need(f['path'] not in expect,'duplicate manifest path')
  expect[f['path']]=f
 path_set(expect)
 need(sum(f['bytes'] for f in expect.values())<=LIMITS['total_uncompressed_bytes'],'declared total exceeds bound')
 return expect
def validate_container(a):
 need(a.is_file() and 22<=a.stat().st_size<=LIMITS['archive_bytes'],'archive missing/too large')
 # Scope: ordinary single-disk ZIP, no prefix, suffix, archive comment or ZIP64 EOCD.
 with a.open('rb') as f:
  need(f.read(4)==b'PK\x03\x04','unsupported prefix/empty ZIP')
  f.seek(-22,2);tail=f.read(22)
  need(tail[:4]==b'PK\x05\x06','missing terminal EOCD/no-comment ZIP required')
  _,disk,cdisk,count1,count2,cdsize,cdoff,comment=struct.unpack('<4s4H2LH',tail)
  need(disk==cdisk==0 and count1==count2 and 0<count2<=LIMITS['entry_count'] and comment==0,'unsupported multi-disk/ZIP64/comment/count')
  need(cdoff+cdsize==a.stat().st_size-22,'central directory boundary mismatch')
  return count2,cdoff
def verify(archive,manifest,mpin,contract,cpin):
 C=checked_json(contract,cpin)
 need(isinstance(C,dict) and C.get('id')=='P03-ZIP-VERIFY-R01' and C.get('limits')==LIMITS,'contract scope/limits mismatch')
 m=validate_manifest(checked_json(manifest,mpin));n,central_offset=validate_container(archive)
 seen=[]
 with zipfile.ZipFile(archive,'r') as z:
  infos=z.infolist()
  need(len(infos)==n and len(infos)<=LIMITS['entry_count'],'directory count mismatch')
  names=path_set([i.orig_filename for i in infos])
  need(names==set(m),'ZIP file set differs from manifest')
  total=0; offsets=set()
  for i in infos:
   need(i.orig_filename==i.filename and not i.is_dir(),'ambiguous filename/directory')
   mode=i.external_attr>>16;kind=stat.S_IFMT(mode)
   need(kind in (0,stat.S_IFREG) and not (i.external_attr&0x10),'nonregular ZIP entry')
   need(i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and not (i.flag_bits&1),'unsupported compression/encryption')
   need(i.header_offset not in offsets,'alias local header');offsets.add(i.header_offset)
   e=m[i.filename];need(i.file_size==e['bytes'] and i.file_size<=LIMITS['member_bytes'],'metadata size mismatch')
   total+=i.file_size
  need(total<=LIMITS['total_uncompressed_bytes'],'actual total exceeds bound')
  # Require every local member and compressed byte to be covered; streaming descriptors,
  # local extras, ZIP comments and hidden/aliased local records are outside this narrow bundle format.
  with archive.open('rb') as raw:
   cursor=0
   for i in sorted(infos,key=lambda x:x.header_offset):
    need(i.header_offset==cursor,'unlisted local record or gap')
    raw.seek(cursor);hdr=raw.read(30)
    need(len(hdr)==30 and hdr[:4]==b'PK\x03\x04','invalid local header')
    sig,version,flags,method,mtime,mdate,crc,cs,us,nlen,elen=struct.unpack('<4s5H3L2H',hdr)
    need(flags==i.flag_bits and not flags&8 and method==i.compress_type and crc==i.CRC and cs==i.compress_size and us==i.file_size,'local/central metadata mismatch')
    need(elen==0 and not i.extra and not i.comment,'unsupported per-entry extra/comment')
    nm=raw.read(nlen).decode('utf-8' if flags&0x800 else 'cp437')
    need(nm==i.orig_filename,'local filename mismatch')
    cursor+=30+nlen+elen+cs
   need(cursor==central_offset,'local payload does not end at central directory')

  for i in infos:
   h=hashlib.sha256();num=0;crc=0
   with z.open(i,'r') as f:
    while True:
     b=f.read(1<<20)
     if not b:break
     num+=len(b);need(num<=m[i.filename]['bytes'],'expanded member exceeds manifest')
     h.update(b);crc=binascii.crc32(b,crc)
   need(num==m[i.filename]['bytes'] and h.hexdigest()==m[i.filename]['sha256'] and crc==i.CRC,'member content mismatch:'+i.filename)
   seen.append({'path':i.filename,'bytes':num,'sha256':h.hexdigest()})
 return {'eligible_by_bundle_content':True,'file_count':len(seen),'uncompressed_bytes':sum(x['bytes'] for x in seen),'manifest_sha256':mpin,'contract_sha256':cpin,'members':sorted(seen,key=lambda x:x['path']),'scope':'member paths, bytes, digest only; not artifact quality, software safety, authenticity, or user approval'}
def main():
 if len(sys.argv)!=6:
  print(json.dumps({'eligible_by_bundle_content':False,'error':'invalid arguments'}));return 2
 try:
  a,m,mp,c,cp=sys.argv[1:];out=verify(Path(a),Path(m),mp,Path(c),cp)
  print(json.dumps(out,ensure_ascii=False,indent=2));return 0
 except (Reject,OSError,ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,RuntimeError,NotImplementedError,zipfile.BadZipFile,struct.error,zlib.error) as e:
  print(json.dumps({'eligible_by_bundle_content':False,'error':str(e)[:500]},ensure_ascii=False));return 1
if __name__=='__main__':raise SystemExit(main())
