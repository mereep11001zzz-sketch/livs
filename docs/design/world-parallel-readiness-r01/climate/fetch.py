import json,hashlib, pathlib, concurrent.futures, subprocess, urllib.parse,csv
root=pathlib.Path('.'); sha='7c2d902be565b7992a6c62fa9ff64110903787d0'; base=f'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/{sha}/docs/design/'
# recovery manifest independently fetched too
basefiles=[('recovery-manifest.tsv','world-design-recovery-2027-01-01/MANIFEST.tsv',None)]
for n in range(6,22):
    d=f'world-physical-climate-coupled-r{n:02}' if n==6 else f'world-physical-climate-qualification-r{n:02}'
    basefiles.append((f'r{n:02}-README.md',f'{d}/README.md',None))
def get(item):
    name,url,known=item;p=root/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','2',base+urllib.parse.quote(url),'-o',str(p)],check=True)
    b=p.read_bytes(); h=hashlib.sha256(b).hexdigest()
    if known: assert h==known,(url,h,known)
    return {'local':str(p),'path':'docs/design/'+url,'commit':sha,'sha256':h,'bytes':len(b),'manifest_matched':known==h if known else None}
def fetch(its):
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:return list(pool.map(get,its))
done=fetch(basefiles)
rows=list(csv.DictReader(open(root/'source/recovery-manifest.tsv'), delimiter='\t'))
names=['BASE-country-annual.tsv','BASE-country-month.tsv','BASE-intake-month.tsv','BASE-island-month.tsv','BASE-audit.json','BASE-routing-audit.json','README.md','model.py','assess.py','qualification-plan.tsv','source-hashes.json','integration-audit.json']
wanted={'workspace/livs-physical-climate-r01/'+n for n in names}
names2=['README.md','model.py','source-hashes.json','GLOBAL-gates.json','qualification-plan.tsv']
wanted.update('workspace/livs-physical-climate-r02/'+n for n in names2)
for row in rows:
    if row['repository_path'] in wanted: basefiles.append((row['repository_path'].split('/')[1]+'/'+row['repository_path'].split('/')[-1],'world-design-recovery-2027-01-01/'+row['repository_path'],row['sha256']))
done+=fetch(basefiles[len(done):])
(root/'source-hashes.json').write_text(json.dumps(done,ensure_ascii=False,indent=2)+'\n')
print(len(done),sum(x['bytes'] for x in done))
