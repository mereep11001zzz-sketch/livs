import csv, hashlib, pathlib, json, subprocess, urllib.parse, concurrent.futures
D=pathlib.Path(__file__).parent; R=D.parent.parent/'parallel-r01/supply'; C='de9d5abefe5c826a77a650713f81b01b5f7d2c7e'
B='https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/'+C+'/docs/design/world-design-recovery-2027-01-01/'
rows={r['original_name']:r for r in csv.DictReader((R/'manifest-original.tsv').open(),delimiter='\t')}
p='livs-priority-protein-r01/'
F='case-PRIORITY_TRADE_NO_NEW_SOURCE/'
paths=[p+x for x in ['priority-geographic-field-envelope.tsv','priority-hub-cold-targets.tsv','priority-local-route-shapes.tsv','priority-feed-crop-planting.tsv','priority-feed-material-inventory.tsv','priority-monthly-land-water-animal.tsv','regional-feed-export-field-plan.tsv','regional-feed-source-path-candidates.tsv','regional-feed-source-stock-ledger.tsv','regional-feed-target-arrivals.tsv','daily-regional-feed-target-recheck.tsv','daily-regional-feed-mass-audit.tsv','priority-world-animal-replay-input.tsv','N03-conditional-coastal-water-targets.tsv','monthly-animal-cold-routes.tsv','monthly-animal-cold-plan.tsv','trade-investment-target/priority-monthly-land-water-animal.tsv','trade-investment-target/priority-feed-material-inventory.tsv','trade-investment-target/priority-country-scenario-summary.tsv','trade-investment-target/priority-feed-crop-planting.tsv','regional-target/priority-monthly-land-water-animal.tsv',F+'shortest-route-dispatch.tsv',F+'seasonal-warehouse-capacity.tsv',F+'processing-and-energy-plan.tsv',F+'cold-equipment-and-energy-targets.tsv','priority-country-scenario-summary.tsv','priority-water-source-candidates.tsv','regional-feed-shipments.tsv',F+'country-daily-food-outcomes.tsv','world-comparison.tsv']]
paths += ['livs-agri-redesign-r01/monthly-fresh-optimized/monthly-land-water-feed-plan.tsv','livs-agri-redesign-r01/monthly-fresh-optimized/fixed-normal-plan-dry-water.tsv','livs-agri-redesign-r01/monthly-fresh-optimized/country-crop-sowing-plan.tsv','livs-climate-food-365-r01/national-water-infrastructure-targets.tsv','livs-climate-food-365-r01/country-annual-integration.tsv','livs-climate-food-365-r01/country-month-climate.tsv','livs-economy-r01/177-country-economy-candidates.tsv','livs-protein-supply-r01/177-country-remaining-protein-supply-targets.tsv']
def get(p):
 r=rows[p]; dst=D/'sources'/p; dst.parent.mkdir(parents=True,exist_ok=True)
 old=R/'sources'/p
 if not dst.exists():
  subprocess.run(['curl','-fsSL','--retry','2',B+urllib.parse.quote(r['repository_path']),'-o',str(dst)],check=True)
 b=dst.read_bytes(); h=hashlib.sha256(b).hexdigest(); assert h==r['sha256'] and len(b)==int(r['bytes']),p
 if old.exists(): assert b==old.read_bytes(),p
 return {'path':p,'source_commit':C,'source_repository_path':r['repository_path'],'sha256':h,'bytes':len(b),'matches_prior_local':old.exists()}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e: out=list(e.map(get,paths))
(D/'source-lock.json').write_text(json.dumps({'commit':C,'recovery_manifest_sha256':hashlib.sha256((R/'manifest-original.tsv').read_bytes()).hexdigest(),'records':out},indent=2,ensure_ascii=False)+'\n')
print(len(out),'exact sources')
