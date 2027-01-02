"""Reclaim duplicate storage within frozen recovered archive trees, preserving paths/modes/bytes; never source originals."""
import pathlib,json,hashlib,os,stat
P=pathlib.Path(__file__).resolve().parent;B=P.parents[1]
seen={};rows=[];counts=0;nominal=0
for w in range(1,25):
 d=B/f'parallel-r{w:02}';m=d/'PUBLICATION-MANIFEST.json';r=d/'readback/restored'
 if not m.is_file() or not r.is_dir():continue
 for a in json.loads(m.read_text())['files']:
  f=r/a['path']
  if not f.is_file() or f.is_symlink():continue
  st=f.stat();k=(a['sha256'],a['bytes'],stat.S_IMODE(st.st_mode))
  old=seen.get(k)
  if old is None:seen[k]=f;continue
  t=old.stat()
  if st.st_ino==t.st_ino and st.st_dev==t.st_dev:continue
  # Never link to mutable work or merely trust manifest: actual both files match hash and byte count.
  b=f.read_bytes();o=old.read_bytes()
  if len(b)!=a['bytes'] or b!=o or hashlib.sha256(b).hexdigest()!=a['sha256']:raise ValueError(str(f))
  tmp=f.with_name(f.name+'.dedup-tmp')
  if tmp.exists():raise ValueError(str(tmp))
  os.link(old,tmp);os.replace(tmp,f)
  assert f.read_bytes()==b and stat.S_IMODE(f.stat().st_mode)==k[2]
  rows.append(dict(path=str(f.relative_to(B)),identical_recovered_path=str(old.relative_to(B)),sha256=k[0],bytes=k[1],mode=k[2]));nominal+=len(b);counts+=1
  if counts%1000==0:print(counts,nominal,flush=True)
(P/'RECOVERED-STORAGE-DEDUP.json').write_text(json.dumps(dict(files=counts,nominal_bytes=nominal,original_work_paths_modified=0,all_existing_recovered_paths_preserved=True,records=rows),indent=2)+'\n');print('complete',counts,nominal)
