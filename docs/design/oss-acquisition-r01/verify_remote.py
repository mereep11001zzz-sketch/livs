from pathlib import Path
import sys,subprocess,json,hashlib,base64,gzip,concurrent.futures
P=Path(__file__).resolve().parent;local=P/'publication';dst=P/'readback';sha=sys.argv[1]
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{sha}/docs/design/'
m=json.loads((local/'PUBLICATION-MANIFEST.json').read_text())
names=[r['path'] for r in m['files']]+['PUBLICATION-MANIFEST.json','design-index.md']
def get(n):
 f=dst/n;f.parent.mkdir(parents=True,exist_ok=True);url=base+('README.md' if n=='design-index.md' else 'oss-acquisition-r01/'+n)
 subprocess.run(['curl','-fLsS','--retry','3','--max-time','25',url,'-o',str(f)],check=True)
 assert f.read_bytes()==(local/n).read_bytes(),n
 return n
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
 for n in ex.map(get,names):print('exact',n,flush=True)
a=json.loads((dst/'SELECTIONS-ARCHIVE.json').read_text());b=b''
for r in a['parts']:
 q=base64.b64decode((dst/r['path']).read_bytes(),validate=True);assert len(q)==r['bytes'] and hashlib.sha256(q).hexdigest()==r['sha256'];b+=q
assert hashlib.sha256(b).hexdigest()==a['sha256'];sel=json.loads(gzip.decompress(b));L=json.loads((dst/'SOURCE-LOCK.json').read_text())
for r in L['rows']:
 if r['state']!='SOURCE_SDIST_ACQUIRED':assert len(sel[r['repo']])==r['acquired_files']
# Use exactly the remote-published rehydrator and split-path manifest, not locally generated gzip.
x=subprocess.check_output([sys.executable,str(dst/'rehydrate.py'),'--repo','na-bey/gait-motion-lab','--destination',str(dst/'source-replay')],text=True)
assert 'exact 33' in x;x=x.strip();print(x,flush=True)
ind=json.loads((dst/'INDEPENDENT-LOCAL-VERIFICATION.json').read_text())
result={'fixed_commit':sha,'direct_paths_exact':len(names),'publication_originals':len(m['files']),'source_targets':len(L['rows']),'source_state_counts':L['state_counts'],'selected_path_sets':len(sel),'source_selection_sha256':a['sha256'],'independent_local_objects':ind['checked_objects'],'independent_local_bytes':ind['checked_bytes'],'remote_source_replay':x,'actual_gpu':False,'external_compute_used':False,'production_authorization':False,'note':'Published artifacts and all source selections exact; independent new source checkout is one representative, not every source re-fetched.'}
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result)
