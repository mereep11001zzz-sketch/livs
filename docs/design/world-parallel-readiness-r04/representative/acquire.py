import pathlib,hashlib,json,subprocess
D=pathlib.Path(__file__).resolve().parent
for r in json.loads((D/'NHANES-SOURCE-LOCK.json').read_text()):
 p=D/r['path'];p.parent.mkdir(exist_ok=True)
 if not p.exists():subprocess.run(['curl','-fsSL','--retry','3',r['url'],'-o',str(p)],check=True)
 assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 print(r['path'],'exact')
