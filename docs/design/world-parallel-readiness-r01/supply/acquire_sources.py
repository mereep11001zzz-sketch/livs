import csv, urllib.parse, subprocess, hashlib, pathlib,json,concurrent.futures
ROOT=pathlib.Path('.')
COMMIT='7c2d902be565b7992a6c62fa9ff64110903787d0'
BASE='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+COMMIT+'/docs/design/world-design-recovery-2027-01-01/'
# read fixed manifest and verify exact bytes on re-fetch
m=ROOT/'manifest-original.tsv'
if not m.exists():subprocess.run(['curl','-fsSL',BASE+'MANIFEST.tsv','-o',str(m)],check=True)
rows={r['repository_path']:r for r in csv.DictReader(m.open(),delimiter='\t')}
select={
'livs-country-specific-r01':['country-setting-01.tsv','country-setting-02.tsv','country-setting-03.tsv','country-setting-04.tsv','country-setting-05.tsv'],
'livs-economy-r01':['177-country-economy-candidates.tsv','177-food-yield-and-import-thresholds.tsv','531-supply-demand-diagnostics.tsv','audit.json','README.md','source-hashes.json'],
'livs-production-logistics-r01':['README.md','audit.json','708-country-production-summary.tsv','708-water-budget-sensitivities.tsv','food-technical-improvement-threshold.tsv','trade-commodity-summary.tsv','site-conditions-findings.tsv','source-hashes.json'],
'livs-minashiro-south-r02':['README.md','island-design.tsv','monthly-climate-design.tsv','island-cargo-targets.tsv','facility-and-supply-targets.tsv','water-resilience.tsv','audit.json','overlay-audit.json','177-country-overlay-food-outcomes.tsv'],
'livs-climate-food-365-r01':['README.md','country-annual-integration.tsv','country-month-climate.tsv','national-water-infrastructure-targets.tsv','scenario-audit.tsv','source-hashes.json','integration-audit.json','climate-audit.json'],
'livs-priority-protein-r01':['README.md','world-comparison.tsv','priority-country-scenario-summary.tsv','priority-water-source-candidates.tsv','regional-feed-trade-summary.tsv','regional-feed-shipments.tsv','priority-world-replay-input-summary.tsv','all-country-daily-food-outcomes.tsv','case-PRIORITY_TRADE_NO_NEW_SOURCE/daily-case-audit.tsv','case-PRIORITY_TRADE_NO_NEW_SOURCE/country-daily-food-outcomes.tsv','case-PRIORITY_TRADE_NO_NEW_SOURCE/weekly-food-outcomes.tsv','case-PRIORITY_TRADE_WATER25/daily-case-audit.tsv','source-hashes.json','audit.json','cold-planning-summary.tsv'],
'livs-agri-redesign-r01':['README.md','all-daily-scenario-comparison.tsv','monthly-fresh-recovery/daily-case-audit.tsv','monthly-fresh-recovery/country-daily-food-outcomes.tsv','monthly-fresh-optimized/annual-country-food-plan.tsv','source-hashes.json'],
'livs-protein-supply-r01':['README.md','all-cold-daily-comparison.tsv','177-country-remaining-protein-supply-targets.tsv','source-hashes.json','independent-cold-plan-audit.tsv'],
'livs-physical-climate-r02':['README.md','RADIATIVE75-country-annual.tsv','RADIATIVE75-island-month.tsv','RADIATIVE75-audit.json','final-audit.json'],
'livs-time-adopted-r01':['standard.json'],
'livs-eight-sites-minashiro-r01':['16-eight-country-food-recheck.tsv','8-site-proposals.tsv','README.md'],
}
paths=['workspace/'+d+'/'+s for d,fs in select.items() for s in fs]
def one(p):
 if p not in rows:return {'path':p,'status':'NOT_IN_MANIFEST'}
 r=rows[p]; dest=ROOT/'sources'/p.removeprefix('workspace/');dest.parent.mkdir(parents=True,exist_ok=True)
 if not dest.exists():subprocess.run(['curl','-fsSL','--retry','2',BASE+urllib.parse.quote(p),'-o',str(dest)],check=True)
 b=dest.read_bytes(); h=hashlib.sha256(b).hexdigest(); assert h==r['sha256'] and len(b)==int(r['bytes']),(p,h,r['sha256'])
 return {'path':p,'bytes':len(b),'sha256':h,'fixed_commit':COMMIT,'status':'exact'}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e:out=list(e.map(one,paths))
(ROOT/'source-lock.json').write_text(json.dumps({'manifest_sha256':hashlib.sha256(m.read_bytes()).hexdigest(),'commit':COMMIT,'records':out},indent=2,ensure_ascii=False)+'\n')
print('fetched',len(out),'missing', [r for r in out if r['status']!='exact'])
