from pathlib import Path
import hashlib,json,subprocess
import acquire
P=acquire.P
name='openai/skills';k=acquire.key(name);repo=acquire.ROOT/k
row=json.loads((P/'metadata'/(k+'.json')).read_text())
commit=row['source_commit']
tree=acquire.git(['-C',str(repo),'ls-tree','-r','-z','HEAD']).stdout
entries={}
for rec in tree.split(b'\0'):
 if not rec:continue
 meta,p=rec.split(b'\t',1);mode,typ,sha=meta.decode().split();p=p.decode()
 if typ=='blob' and mode in ('100644','100755'):entries[p]=sha
names=['define-goal','jupyter-notebook','pdf','playwright','playwright-interactive','gh-fix-ci','screenshot','openai-docs','speech','transcribe']
selected=[]; licenses=[]
for n in names:
 prefix=f'skills/.curated/{n}/'
 license=next((p for p in entries if p.startswith(prefix) and acquire.LIC.match(Path(p).name) and p.count('/')==prefix.count('/')),None)
 if not license:continue
 b=acquire.git(['-C',str(repo),'show',f'HEAD:{license}']).stdout;kind=acquire.license_kind(b)
 if not kind or kind=='RESTRICTED':continue
 f=P/'licenses'/k/n/Path(license).name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
 licenses.append({'skill':n,'path':license,'sha256':acquire.H(b),'kind':kind})
 for p in entries:
  if p.startswith(prefix) and acquire.choose(p.removeprefix(prefix)):selected.append(p)
selected=sorted(set(selected+['README.md']))
assert len(licenses)>0
acquire.git(['-C',str(repo),'sparse-checkout','set','--no-cone','--stdin'],input=('\n'.join(acquire.pattern(p) for p in selected)+'\n').encode())
acquire.git(['-C',str(repo),'checkout','--detach',commit],timeout=150)
manifest=[]
for p in selected:
 b=(repo/p).read_bytes();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
 if blob!=entries[p]:
  b=b.replace(b'\r\n',b'\n');blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
 assert blob==entries[p],p
 manifest.append((p,len(b),blob,acquire.H(b)))
content=''.join('\t'.join(map(str,x))+'\n' for x in manifest).encode()
f=P/'metadata'/(k+'.files.tsv');f.write_bytes(content)
row.update(state='SOURCE_SELECTIVE_SKILLS_ACQUIRED',selected_skill_licenses=licenses,source_manifest_sha256=acquire.H(content),source_manifest_path='metadata/'+f.name,acquired_files=len(manifest),acquired_bytes=sum(x[1] for x in manifest),reason='selected individually licensed public curated skills only; no repository-wide license assumed; no installation')
(P/'metadata'/(k+'.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n')
print(len(licenses),'individual license-checked skills',len(manifest),'source files')
