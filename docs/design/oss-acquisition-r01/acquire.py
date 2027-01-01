"""Acquire source-only Git snapshots. No package installation, hooks, builds, external GPU or model weights.
Use --lock to rehydrate exact previously recorded commits and verify selection/content digests."""
import argparse,concurrent.futures,hashlib,json,os,pathlib,re,subprocess,sys,time,shutil
P=pathlib.Path(__file__).resolve().parent
TARGETS=json.loads((P/'TARGETS.json').read_text())
ROOT=P/'git-metadata'
REG=P/'REPOSITORY-REGISTER.json'
CACHED={x['repo'].lower():x for x in json.loads(REG.read_text())} if REG.exists() else {}
MAX_FILES=5000
EXT=set('.c .cc .cpp .cxx .c++ .h .hh .hpp .hxx .inl .ipp .cu .cuh .cl .f .f90 .f95 .f03 .for .fpp .jl .py .pyi .rs .go .ts .tsx .js .jsx .mjs .cjs .cs .java .kt .glsl .hlsl .wgsl .vert .frag .comp .svelte .vue .cmake .make .mk .md .rst .adoc .toml .yaml .yml .json .sh .ps1 .in .proto .fbs .sql .xml .lisp .el .rb .lua .metal .m .mm .def .s .asm .pxd .pyx .pxi .cu .html .css .tex .bib .r .rmd .swift .dart .gradle .sln .vcxproj .props .targets .gliffy .natvis .bat .cmd'.split())
EXCL={'asset','assets','media','video','videos','audio','music','samples','sample_data','sample-data','sound','sounds','soundsamples','samplesounds','demo_assets','models','model_weights','weights','checkpoints','pretrained','dataset','datasets','raw_data','third_party','third-party','thirdparty','vendor','vendors','node_modules','externals','external','dist','build','builds','outputs','renders','images','textures','artwork','fonts','data','testdata','test_data','test-data','fixtures','examples_data','generated','target','test-assets','resources','res','docs_assets'}
LIC=re.compile(r'^(license|licence|copying|copyright|notice|unlicense)([._-].*)?$',re.I)
ROOTN={'readme','readme.md','readme.rst','readme.txt','authors','authors.md','contributing.md','changelog.md','news.md','cmakelists.txt','makefile','gnumakefile','dockerfile','package.json','pyproject.toml','setup.py','setup.cfg','requirements.txt','meson.build','meson_options.txt','cargo.toml','cargo.lock','project.toml','manifest.toml','go.mod','go.sum','cmakepresets.json','build.rs'}
CODE=set('.c .cc .cpp .cxx .h .hpp .inl .cu .f .f90 .f95 .jl .py .rs .go .ts .tsx .js .cs .java .cl .glsl .hlsl .wgsl'.split())
ENV=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_LFS_SKIP_SMUDGE='1')
def H(b):return hashlib.sha256(b).hexdigest()
def git(args,timeout=60,check=True,input=None):
 p=subprocess.run(['git','-c','core.autocrlf=false','-c','core.hooksPath=/dev/null',*args],input=input,capture_output=True,timeout=timeout,env=ENV)
 if check and p.returncode:raise RuntimeError(f'git exit {p.returncode}: {p.stderr.decode(errors="replace")[:500]}')
 return p
def key(n):return n.replace('/','__')
def license_kind(content):
 s=' '.join(content.decode(errors='replace').lower().split())
 if any(x in s for x in ['non-commercial use only','noncommercial use only','for non-commercial, research','solely for non-commercial','creative commons attribution-noncommercial','free for non-commercial']): return 'RESTRICTED'
 for k,terms in [
 ('MIT',['mit license','permission is hereby granted, free of charge']),
 ('Apache-2.0',['apache license','apache software license']),
 ('BSD',['redistribution and use in source and binary forms','bsd 2-clause license','bsd-2-clause license','bsd-3 license','bsd 3-clause license']),
 ('LGPL',['gnu lesser general public license']),
 ('GPL',['gnu general public license']),
 ('Zlib',['this software is provided \'as-is\'','the origin of this software must not be misrepresented']),
 ('Public-domain',['public domain','unlicense']),
 ('Boost',['boost software license']),
 ('MPL',['mozilla public license']),
 ('EPL',['eclipse public license']),
 ('ISC',['isc license','permission to use, copy, modify, and/or distribute']),
 ('CeCILL',['cecill-v2 license','cecill free software license','cecill-c free software license','licence cecill','cecill license']),
 ('Unicode',['unicode licence','unicode license','unicode, inc. license'])]:
  if any(t in s for t in terms):return k
 return None
def choose(path):
 pp=pathlib.PurePosixPath(path);parts=[k.lower() for k in pp.parts];name=parts[-1]
 if len(parts)==1 and (LIC.match(name) or name in ROOTN or name.startswith('readme.')):return True
 if any(k in EXCL and orig!='Build' for k,orig in zip(parts[:-1],pp.parts[:-1])):return False
 if any(k.startswith('.') and k!='.github' for k in parts[:-1]):return False
 if pp.suffix.lower() in EXT or name in ROOTN or LIC.match(name):return True
 return False
def rank(path):
 pp=pathlib.PurePosixPath(path); parts=[x.lower() for x in pp.parts];name=parts[-1]
 if len(parts)==1 and (LIC.match(name) or name in ROOTN or name.startswith('readme.')):return (0,len(parts),path)
 if name=='skill.md':return (1,len(parts),path)
 if pp.suffix.lower() in CODE and not any(x in ('test','tests','examples','docs','demo') for x in parts):return (2,len(parts),path)
 if pp.suffix.lower() in CODE:return (3,len(parts),path)
 return (4,len(parts),path)
def pattern(s):return '/'+re.sub(r'([\\\[\]\*\? #!])',r'\\\1',s)
def task(t,prev):
 name=t['repo'];k=key(name);repo=ROOT/k;log=P/'logs'/(k+'.log');receipt=P/'metadata'/(k+'.json');licdir=P/'licenses'/k;licdir.mkdir(parents=True,exist_ok=True)
 row={**t,'license_metadata':CACHED.get(name.lower(),{}).get('license'),'state':'UNVERIFIED','actual_build':False,'actual_execution':False,'production_authorization':False,'source_commit':None}
 try:
  if shutil.disk_usage(P).free < 3*1024**3:raise RuntimeError('disk safety threshold reached')
  if not repo.exists():
   if prev:
    repo.mkdir(parents=True);git(['-C',str(repo),'init','--quiet'])
    git(['-C',str(repo),'remote','add','origin','https://github.com/'+name+'.git'])
    git(['-C',str(repo),'config','remote.origin.promisor','true']);git(['-C',str(repo),'config','remote.origin.partialclonefilter','blob:none'])
    git(['-C',str(repo),'fetch','--filter=blob:none','--depth=1','origin',prev['source_commit']],timeout=90)
    git(['-C',str(repo),'update-ref','HEAD','FETCH_HEAD'])
   else:
    c=git(['clone','--filter=blob:none','--depth=1','--no-checkout','--single-branch','https://github.com/'+name+'.git',str(repo)],timeout=100)
    if 'filtering not recognized' in c.stderr.decode(errors='replace'):raise RuntimeError('source filter not supported')
  commit=git(['-C',str(repo),'rev-parse','HEAD']).stdout.decode().strip();row['source_commit']=commit
  if prev and commit!=prev['source_commit']:raise RuntimeError('existing checkout is wrong version; no overwrite')
  tree=git(['-C',str(repo),'ls-tree','-r','-z','HEAD'],timeout=60).stdout
  entries={}
  for rec in tree.split(b'\0'):
   if not rec:continue
   meta,path=rec.split(b'\t',1);mode,typ,sha=meta.decode().split();path=path.decode('utf8',errors='strict')
   if typ=='blob' and mode in ('100644','100755') and '\n' not in path and '\r' not in path:entries[path]=(mode,sha)
  license_paths=[n for n in entries if ('/' not in n and LIC.match(n)) or (n.lower().startswith('licenses/') and len(n.split('/'))==2 and n.lower().endswith('.txt'))]
  # GitHub may have a repo root LICENSE.md or COPYING; never infer absence is permission.
  if name=='openalea/lpy' and 'debian/copyright' in entries:license_paths.append('debian/copyright')
  checks=[]
  for n in license_paths[:12]:
   d=git(['-C',str(repo),'show',f'HEAD:{n}'],timeout=40).stdout
   if len(d)>1024*1024:continue
   (licdir/n).parent.mkdir(parents=True,exist_ok=True);(licdir/n).write_bytes(d)
   parse_data=d
   if n.lower().endswith('.pdf') and shutil.which('pdftotext'):
    cp=subprocess.run(['pdftotext','-','-'],input=d,capture_output=True,timeout=20)
    if cp.returncode==0:parse_data=cp.stdout
   checks.append({'path':n,'sha256':H(d),'kind':license_kind(parse_data)})
  row['license_files']=checks;row['tree_regular_files']=len(entries)
  recognized=[x['kind'] for x in checks if x['kind'] and x['kind']!='RESTRICTED']
  if not recognized or any(x['kind']=='RESTRICTED' for x in checks):
   row['state']='LICENSE_PENDING_REFERENCE_ONLY';row['reason']='exact root license missing, custom or restricted; do not use source'
   selected=[n for n in entries if '/' not in n and (LIC.match(n) or n.lower().startswith('readme'))][:16]
  else:
   selected=sorted([n for n in entries if choose(n)],key=rank)
   row['eligible_source_text_files']=len(selected)
   selected=selected[:MAX_FILES]
   row['state']='SOURCE_SUBSET_ACQUIRED' if row['eligible_source_text_files']>MAX_FILES else 'SOURCE_TEXT_ACQUIRED'
  if not selected:raise RuntimeError('no eligible text files')
  selected=sorted(selected)
  # exact non-cone sparse patterns. No blobs for audio, video, weights, character assets.
  spec=('\n'.join(pattern(n) for n in selected)+'\n').encode()
  git(['-C',str(repo),'sparse-checkout','set','--no-cone','--stdin'],input=spec,timeout=100)
  git(['-C',str(repo),'checkout','--detach',commit],timeout=150)
  # No repository hooks or external code execution; compare all Git object identities.
  manifest=[]
  normalized_count=0
  for f in sorted(repo.rglob('*'),key=lambda x:str(x.relative_to(repo))):
   if '.git' in f.parts or not f.is_file():continue
   n=str(f.relative_to(repo))
   if n not in selected:raise RuntimeError('unexpected checked out file: '+n)
   b=f.read_bytes();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
   if blob!=entries[n][1]:
    canonical=b.replace(b'\r\n',b'\n')
    normalized=hashlib.sha1(f'blob {len(canonical)}\0'.encode()+canonical).hexdigest()
    if normalized!=entries[n][1]:raise RuntimeError('blob mismatch: '+n)
    b=canonical;blob=normalized;normalized_count+=1
   manifest.append((n,len(b),blob,H(b)))
  if [x[0] for x in manifest]!=selected:raise RuntimeError('selected path mismatch')
  canon=''.join('\t'.join(map(str,x))+'\n' for x in manifest).encode()
  (P/'metadata'/(k+'.files.tsv')).write_bytes(canon)
  row.update(acquired_files=len(manifest),acquired_bytes=sum(x[1] for x in manifest),source_manifest_sha256=H(canon),source_manifest_path='metadata/'+k+'.files.tsv',checkout_eol_normalizations=normalized_count,selected_root_licenses=recognized,unfetched_regular_files=len(entries)-len(manifest))
  if prev and row['source_manifest_sha256']!=prev.get('source_manifest_sha256'):raise RuntimeError('prior source manifest mismatch')
 except Exception as e:
  row.update(state='ACQUISITION_INCOMPLETE',reason=str(e)[:900])
 receipt.write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n')
 print(name,row['state'],row.get('source_commit'),row.get('acquired_files'),row.get('reason',''),flush=True)
 return row
def main():
 a=argparse.ArgumentParser();a.add_argument('--lock');a.add_argument('--workers',type=int,default=6);a.add_argument('--reuse-complete',action='store_true');a.add_argument('--skip',action='append',default=[]);a.add_argument('--output',default='SOURCE-LOCK.json');args=a.parse_args()
 ROOT.mkdir(exist_ok=True);prev={x['repo']:x for x in json.load(open(args.lock))['rows']} if args.lock else {}
 def do(t):
  file=P/'metadata'/(key(t['repo'])+'.json')
  if args.reuse_complete and file.exists() and file.with_suffix('.files.tsv').exists():
   v=json.loads(file.read_text())
   if v['state'] in ('SOURCE_TEXT_ACQUIRED','SOURCE_SUBSET_ACQUIRED') and t['repo']!='jrouwe/JoltPhysics':return v
  return task(t,prev.get(t['repo']))
 with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex: rows=list(ex.map(do,[t for t in TARGETS if t['repo'] not in args.skip]))
 o={'scope':'source-only partial clone, no code execution, no assets/weights/models/audio/video; exact local Git blob audit','target_count':len(TARGETS),'rows':rows,'production_authorization':False}
 (P/args.output).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
 print('FINAL',len(rows),{s:sum(x['state']==s for x in rows) for s in sorted({x['state'] for x in rows})},flush=True)
if __name__=='__main__':main()
