import pathlib,hashlib,json,shutil,sys
E=pathlib.Path(sys.argv[1]);R=pathlib.Path('results');spec=json.loads(pathlib.Path('NATIVE-PROFILES.json').read_text());records=[]
for row in spec:
 n=row['name']
 if not n.endswith('26'):continue
 k=n[:-2];p=E/n/'render-ledger.tsv';q=E/('third-'+n)/'render-ledger.tsv';old=R/'third-failed'/('native-'+k);dest=R/('native-'+k)
 if not p.exists()or not q.exists():continue
 h=hashlib.sha256(p.read_bytes()).hexdigest();h0=hashlib.sha256(q.read_bytes()).hexdigest();same=h==h0
 reuse=same and (old/'checks.json').exists() and json.loads((old/'checks.json').read_text())['errors']==0
 if reuse:
  shutil.copytree(old,dest,dirs_exist_ok=True)
  # PPMs verified third before deletion, final exact only if durable source PPM bytes equal.
  for end in ('first','last'):assert (E/n/f'render-{end}.ppm').read_bytes()==(E/('third-'+n)/f'render-{end}.ppm').read_bytes()
 records.append({'case':n,'third':h0,'final':h,'same_ledger':same,'reused_exact_full_render':reuse})
(R/'third-final-ledger-verification.json').write_text(json.dumps(records,indent=2)+'\n');print([(x['case'],x['reused_exact_full_render'])for x in records])
