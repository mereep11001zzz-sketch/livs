import sys,pathlib,json,hashlib,subprocess,concurrent.futures
commit=sys.argv[1];root=pathlib.Path(__file__).resolve().parent
path='docs/design/world-physical-climate-qualification-r08';base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/{path}/'
dest=root/'remote-readback';dest.mkdir(exist_ok=True)
def fetch(name):
 out=dest/name;out.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','-fLsS','--max-time','120',base+name,'-o',str(out)],check=True)
 assert out.read_bytes()==(root/name).read_bytes(),name
 return name
man=json.loads((root/'PUBLICATION-MANIFEST.json').read_text());am=json.loads((root/'ARCHIVE-MANIFEST.json').read_text())
names=[x['path'] for x in am['parts']]+[x['path'] for x in man['files'] if x['path'].endswith(('.py','.md','.svg','.sh','.txt')) or (x['path'].endswith('.json') and not x['path'].startswith('run-'))]+['restore_archive.py','PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']
assert len(names)==77
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
 for f in pool.map(fetch,names):print('exact',f,flush=True)
r=subprocess.run([sys.executable,str(dest/'restore_archive.py')],check=True,capture_output=True,text=True);print(r.stdout)
a=subprocess.run([sys.executable,str(dest/'restored'/'audit.py')],check=True,capture_output=True,text=True);print(a.stdout)
out={'fixed_commit':commit,'direct_paths':len(names),'archive_parts':len(am['parts']),'restored_exact_files':len(man['files']),'original_flux_NPZ_count':len([f for f in man['files'] if f['path'].startswith('flux-') and f['path'].endswith('.npz')]),'archive_sha256':am['archive_sha256'],'audit_readback_checks':41,'result':'EXACT_ALL'}
(root/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
