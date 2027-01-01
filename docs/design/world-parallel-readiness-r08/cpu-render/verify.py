#!/usr/bin/env python3
"""Compare separated replay output with original candidate evidence; exclude timings."""
import argparse,csv,hashlib,json,pathlib,statistics
P=pathlib.Path
R=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--replay',type=P,required=True)
 p.add_argument('--contract',type=P,required=True);p.add_argument('--oss',type=P,required=True);p.add_argument('--out',type=P,required=True)
 a=p.parse_args();lock=json.loads((R/'INPUT-LOCK.json').read_text())
 old={i['path']:i['sha256'] for i in json.loads((a.contract/'TRACK-MANIFEST.json').read_text())['files']}
 oss={i[0]:i[3] for i in (s.split('\t') for s in (a.oss/'metadata/zeux__meshoptimizer.files.tsv').read_text().splitlines())}
 source_checks=[]
 for k,d in [('contract',old),('meshoptimizer',oss)]:
  for i in lock[k]:
   ok=i['sha256']==d.get(i['path'])
   source_checks.append({'group':k,'path':i['path'],'prior_manifest_match':ok})
   assert ok,(k,i['path'])
 checks=[];results=[]
 for l in ['A-alt78','B-full-test-room']:
  b=R/'results'/l;n=a.replay/l
  for f in ['frames.csv','first-native.ppm','last-native.ppm','first-cached.ppm','last-cached.ppm']:
   h=sha(b/f);ok=h==sha(n/f)
   checks.append({'layout':l,'file':f,'sha256':h,'match':ok});assert ok
  x=json.loads((b/'metrics.json').read_text());y=json.loads((n/'metrics.json').read_text())
  keys=[k for k in x if k not in ('remap_ms','cache_setup_ms')]
  for k in keys:
   ok=x[k]==y[k];checks.append({'layout':l,'metric':k,'match':ok});assert ok
  rows=list(csv.DictReader((b/'benchmark.csv').open()))
  t={v:{k:statistics.median(float(row[k]) for row in rows if row['variant']==v) for k in ['cpu_ms_per_frame','wall_ms_per_frame']} for v in ['native','cache']}
  results.append({'layout':l,'metrics':x,'timing_median':t,'cpu_speedup':t['native']['cpu_ms_per_frame']/t['cache']['cpu_ms_per_frame']})
 receipt={'scope':'R07 previous manifests and separated local rebuild/replay, no remote claim','input_checks':source_checks,'deterministic_checks':checks,'initial_results':results,'replay_summary':json.loads((a.replay/'summary.json').read_text()),'timing_excluded_from_exact_replay':True,'all_pass':True}
 a.out.write_text(json.dumps(receipt,indent=2)+'\n')
 print('prior pin checks',len(source_checks),'replay checks',len(checks),'all pass')
if __name__=='__main__':main()
