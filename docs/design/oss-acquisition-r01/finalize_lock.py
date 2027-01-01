from pathlib import Path
import json,hashlib,gzip,collections,subprocess,tarfile
P=Path(__file__).resolve().parent
targets=json.loads((P/'TARGETS.json').read_text())
def H(b):return hashlib.sha256(b).hexdigest()
rows=[];selection={}
for t in targets:
 k=t['repo'].replace('/','__')
 r=json.loads((P/'metadata'/(k+'.json')).read_text())
 assert r['repo']==t['repo']
 if r['state']=='SOURCE_SDIST_ACQUIRED':
  f=P/r['archive_path'];assert H(f.read_bytes())==r['archive_sha256']
  with tarfile.open(f) as z:
   bad=[n.name for n in z.getmembers() if Path(n.name).suffix.lower() in ('.mp3','.wav','.flac','.ogg','.aac','.m4a','.mp4','.mov','.mid','.midi')]
  assert not bad,bad
 else:
  f=P/r['source_manifest_path'];x=f.read_bytes();assert H(x)==r['source_manifest_sha256']
  paths=[l.split('\t')[0] for l in x.decode().splitlines()]
  assert len(paths)==r['acquired_files']
  selection[r['repo']]=paths
 rows.append(r)
lock={'scope':'99 candidate sources across F01-F18, not 99 gap closure. Source-only checkout and distinct reference holds. No GPU service, no production adoption.','target_count':len(rows),'state_counts':dict(collections.Counter(x['state'] for x in rows)),'rows':rows,'production_authorization':False,'external_compute_services_used':False,'actual_gpu_verified':False}
(P/'SOURCE-LOCK.json').write_text(json.dumps(lock,ensure_ascii=False,indent=2)+'\n')
raw=json.dumps(selection,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode();b=gzip.compress(raw,compresslevel=9,mtime=0)
(P/'SELECTIONS.json.gz').write_bytes(b)
print('selection gzip bytes',len(b),'source file count',sum(r['acquired_files'] for r in rows),'state counts',lock['state_counts'])
