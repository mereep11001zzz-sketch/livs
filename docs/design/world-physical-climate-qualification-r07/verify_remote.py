"""Fetch the fixed publication from GitHub, compare exact bytes, restore every archive member."""
import sys,pathlib,json,hashlib,subprocess,concurrent.futures
commit=sys.argv[1];root=pathlib.Path(__file__).resolve().parent
path='docs/design/world-physical-climate-qualification-r07'
base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{commit}/{path}/'
dest=root/'remote-readback';dest.mkdir(exist_ok=True)
def fetch(name):
 out=dest/name;out.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['curl','--fail','--silent','--show-error','--location','--max-time','90',base+name,'-o',str(out)],check=True)
 assert out.read_bytes()==(root/name).read_bytes(),name
 return name
man=json.loads((root/'PUBLICATION-MANIFEST.json').read_text());am=json.loads((root/'ARCHIVE-MANIFEST.json').read_text())
names=[x['path'] for x in am['parts']]+[x['path'] for x in man['files'] if not x['path'].endswith(('.npz','.png'))]+['restore_archive.py','PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
 for f in pool.map(fetch,names):print('exact',f)
r=subprocess.run([sys.executable,str(dest/'restore_archive.py')],check=True,capture_output=True,text=True)
print(r.stdout)
out={'fixed_commit':commit,'direct_text_files_and_parts':len(names),'archive_parts':len(am['parts']),'restored_exact_files':len(man['files']),'archive_sha256':am['archive_sha256'],'raw_predictions_sha256':next(x['sha256'] for x in man['files'] if x['path']=='radiation-full-predictions.npz'),'result':'EXACT_ALL'}
(root/'FINAL-VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
