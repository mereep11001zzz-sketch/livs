from pathlib import Path
import hashlib,json,csv,glob,zipfile
P=Path(__file__).resolve().parent
tree={l.split('\t',1)[1]:l.split()[2] for l in Path('w142-remote-tree.txt').read_text().splitlines() if '\t' in l and l.startswith('100644 blob ')}
def hashes(p):
 b=Path(p).read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
W='recovered/w139/docs/design/world-local-surface-moist-dynamics-r01/w139-food/'
inputs={}
for p in [W+x for x in ['daily.csv.gz','README.md','assumptions.json','primary-sources.csv','quality-gate.json','thermal-input.csv','harvest-events.csv']]:
 h=hashes(p);matches=[k for k,v in tree.items() if v==h['git_blob'] and k.endswith(p.split('/docs/design/')[-1])];assert len(matches)==1
 inputs[p]={**h,'commit':'3fadb6a0b528159322c16410ca8af8971d62d94c','repo_path':matches[0],'verification':'exact git blob'}
for p in sorted(glob.glob('livs-country-specific-r01/population-sensitivity-*.tsv')):
 inputs[p]={**hashes(p),'commit':'791155d27fc33d5ef00e42570c2f77435dd5136b','repo_path':'docs/design/world-177-country-setting-r01/'+Path(p).name,'verification':'prior fixed diff verified'}
a={r['path']:r for r in csv.DictReader(open('livs-foundations-audit-r01/source-manifest.tsv'),delimiter='\t')}
for k in ('source/f05-f06-f10/f05-life.md','source/f05-f06-f10/f06-nature.md','source/f01-f02/reference/world-contract.schema.json','source/f01-f02/requirements.tsv'):
 p='livs-foundations-audit-r01/'+k;h=hashes(p);assert h['sha256']==a[k]['sha256'] and h['git_blob']==a[k]['git_blob']
 inputs[p]={**h,'commit':'0f35b822f35175f9df60f2f538e6560a990ed49f','repo_path':'audit source-manifest.tsv '+k,'verification':'prior pinned source-manifest exact; original package commits retained'}
for p in ['livs-56day-supply-r01/README.md','livs-56day-supply-r01/cycles.csv','livs-56day-supply-r01/water-lp.csv']:
 inputs[p]={**hashes(p),'commit':'a4ab57447f1a6300355b35c5057fd75b7bd37b6f','repo_path':'docs/design/world-56day-natural-supply-r01/'+Path(p).name,'verification':'prior fixed diff verified'}
(P/'source-manifest.json').write_text(json.dumps(inputs,indent=2,ensure_ascii=False))
# verify generated result boundaries, not a new complete runtime test
def read(p):return list(csv.DictReader(open(P/p)))
C=read('crop-summary.csv');L=read('food-logistics-summary.csv');A=read('food-logistics-audit.csv')
assert len(C)==11 and float(C[0]['harvest_t'])>15249
assert max(float(r['harvest_t']) for r in C if r['case']!='old_replay' and r['repeat_outage']=='False')==float(next(r['harvest_t'] for r in C if r['case']=='P1_3_base'))
assert max(float(r['harvest_t']) for r in C if r['repeat_outage']=='True')==float(next(r['harvest_t'] for r in C if r['case']=='P1_3_repeat_dry'))
assert len(A)==6 and len(L)==18
assert all(float(r['after_warmup_unmet_t'])==0 for r in L if r['case']=='E_160_21')
assert all(float(r['first56_unmet_t'])>0 for r in L if r['case']=='E_160_21')
assert all(float(r['after_warmup_unmet_t'])>0 for r in L if r['case']!='E_160_21')
assert len(json.loads((P/'clock-tests.json').read_text()))==14
assert len(read('refill-control.csv'))==6
outlist=[f for f in P.iterdir() if f.is_file() and f.name!='results-manifest.json']
(P/'results-manifest.json').write_text(json.dumps({str(f.relative_to(Path.cwd())):hashes(f) for f in outlist},indent=2))
print('inputs',len(inputs),'outputs',len(outlist),'old W139 8400 field comparisons; 11 crop cases; six logistics cases; 14 clock/demand controls')
with zipfile.ZipFile('LIVS-生物農業食料R01.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in [*P.iterdir(),*(Path(f) for f in inputs)]:
  if p.is_file():z.write(p,str(p.relative_to(Path.cwd()) if p.is_absolute() else p))
with zipfile.ZipFile('LIVS-生物農業食料R01.zip') as z:
 assert z.testzip() is None
 for f in z.namelist():assert z.read(f)==Path(f).read_bytes()
 print('ZIP exact',len(z.namelist()),Path('LIVS-生物農業食料R01.zip').stat().st_size)
Path('LIVS-生物農業食料R01.txt').write_text((P/'README.md').read_text()+'\n\n【作物比較】\n'+(P/'crop-summary.csv').read_text()+'\n\n【物流比較】\n'+(P/'food-logistics-summary.csv').read_text()+'\n\n【補充の対照】\n'+(P/'refill-control.csv').read_text())
