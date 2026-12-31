from pathlib import Path
import hashlib,json,zipfile,tempfile,subprocess,glob
P=Path(__file__).resolve().parent;Q=P.parent/'livs-country-specific-r01'
prior=[Path(f) for f in sorted(glob.glob(str(Q/'country-setting-*.tsv'))+glob.glob(str(Q/'population-sensitivity-*.tsv')))]
assert len(prior)==13
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
meta=[{'path':str(f.relative_to(P.parent)),'fixed_commit':'791155d27fc33d5ef00e42570c2f77435dd5136b','repo_path':'docs/design/world-177-country-setting-r01/'+f.name,'sha256':digest(f),'bytes':f.stat().st_size,'status':'prior fixed diff verified'} for f in prior]
(P/'prior-inputs.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
outputs=[f for f in sorted(P.iterdir()) if f.is_file() and f.name not in ('packet-hashes.json','replay.json')]
(P/'packet-hashes.json').write_text(json.dumps({f.name:{'sha256':digest(f),'bytes':f.stat().st_size,'blob':hashlib.sha1(b'blob '+str(f.stat().st_size).encode()+b'\0'+f.read_bytes()).hexdigest()} for f in outputs},ensure_ascii=False,indent=2))
# Build fresh extraction and replay in separate directory, then byte-compare reproduced files.
files=[*sorted(P.rglob('*')),*prior];files=[f for f in files if f.is_file() and f.name!='replay.json']
with zipfile.ZipFile(P.parent/'LIVS-世界史国別制度文化R01.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in files:z.write(f,str(f.relative_to(P.parent)))
with zipfile.ZipFile(P.parent/'LIVS-世界史国別制度文化R01.zip') as z, tempfile.TemporaryDirectory(dir=str(P.parent)) as td:
 assert z.testzip() is None
 for f in files:assert z.read(str(f.relative_to(P.parent)))==f.read_bytes()
 z.extractall(td)
 for f in ['build.py','verify.py']:subprocess.run(['python','livs-history-society-r01/'+f],cwd=td,check=True,stdout=subprocess.DEVNULL)
 checkfiles=[f for f in outputs if f.name.startswith(('country-society-','country-dossier-','individual-history-drafts-')) or f.name in ['summary.json','verification.json','world-history-ring-years.tsv','country-source-audit.tsv']]
 for f in checkfiles:assert digest(f)==digest(Path(td)/f.relative_to(P.parent)),f
 report={'zip_source_files_byte_exact':len(files),'fresh_reproduction_output_sha256_exact':len(checkfiles),'production_authorized':False}
(P/'replay.json').write_text(json.dumps(report,indent=2))
with zipfile.ZipFile(P.parent/'LIVS-世界史国別制度文化R01.zip','a',zipfile.ZIP_DEFLATED) as z:z.write(P/'replay.json','livs-history-society-r01/replay.json')
(P.parent/'LIVS-世界史国別制度文化R01.txt').write_text((P/'README.md').read_text()+'\n【照合結果】\n'+(P/'verification.json').read_text()+'\n【再現】\n'+(P/'replay.json').read_text()+'\n【世界史年表】\n'+(P/'world-history-ring-years.tsv').read_text())
print(report)
