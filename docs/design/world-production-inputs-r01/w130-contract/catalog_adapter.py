"""W108 exact country namespace join; validates W130 design candidate CSV, not
a runtime country map. All source rows are derived from pinned Git blob."""
import csv, hashlib, json, sys, copy, argparse
from pathlib import Path
P=Path(__file__).resolve().parent
W108_BLOB='0e91a1fc14c141340d842ae72e5e0a3b9b1e7b1d'
NS_BLOB='6587d21bda3153c55e9de9a631e90ffbffe6c78e'
def blob(path):
 b=path.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def need(v,msg):
 if not v:raise ValueError(msg)
def keyed(rows):
 out={}
 for r in rows:
  key=r['country_id'];need(key not in out,'duplicate country_id');out[key]=int(r['stable_grid_index'])
 return out
def check(rows,expected):
 actual=keyed(rows)
 need(len(actual)==177,'wrong country count')
 need(set(actual)==set(expected),'country ID set mismatch')
 need(actual==expected,'W108 stable numeric map mismatch')
 need(all(r['namespace']=='W108' for r in rows),'namespace version mismatch')
 need(set(actual.values())==set(range(1,173))|set(range(175,180)),'reserved numeric codes')
 for r in rows:
  need(r['actual_population']=='' and r['actual_capacity']=='','unexpected live population/capacity')
  if actual[r['country_id']]>=175:need(r['new_natural_25pct_input']=='' and r['population_status']=='blocked_unknown' and r['W101_source_row']=='','new country unsupported data')
  vals=[int(r['migration_candidate_'+x]) for x in ('total','urban','rural')]
  need(vals[0]==vals[1]+vals[2],'country candidate population mismatch')
 for k,target in [('total',500000000),('urban',350000000),('rural',150000000)]:
  need(sum(int(r['migration_candidate_'+k]) for r in rows)==target,'candidate global population mismatch')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('country_csv',type=Path);ap.add_argument('w108_csv',type=Path);ap.add_argument('namespace_json',type=Path);args=ap.parse_args()
 need(blob(args.w108_csv)==W108_BLOB,'W108 pinned source mismatch')
 need(blob(args.namespace_json)==NS_BLOB,'W108 namespace source mismatch')
 expected=keyed(read(args.w108_csv));rows=read(args.country_csv);check(rows,expected)
 tests=[]
 def neg(name,modify,msg):
  data=copy.deepcopy(rows);modify(data)
  try:check(data,expected)
  except ValueError as e:need(msg in str(e),name+' wrong failure');tests.append(dict(test=name,expected=msg,observed=str(e),pass_=True))
  else:raise AssertionError(name+' accepted')
 neg('fake id',lambda r:r[0].update(country_id='arbitrary-placeholder'),'country ID set mismatch')
 neg('numeric swap',lambda r:(r[0].update(stable_grid_index='2'),r[1].update(stable_grid_index='1')),'W108 stable numeric map mismatch')
 neg('historic namespace',lambda r:r[-1].update(namespace='W106'),'namespace version mismatch')
 neg('reserved special code',lambda r:r[-1].update(stable_grid_index='174'),'W108 stable numeric map mismatch')
 neg('duplicate id',lambda r:r[-1].update(country_id=r[0]['country_id']),'duplicate country_id')
 neg('new natural source fabricated',lambda r:r[-1].update(new_natural_25pct_input='0'),'new country unsupported data')
 neg('unsupported population',lambda r:r[-1].update(actual_population='0'),'unexpected live population/capacity')
 check(list(reversed(rows)),expected) # presentation row order irrelevant; ID->number association essential
 tests.extend([dict(test='actual W130 CSV candidate mapping',pass_=True),dict(test='row order permutation valid',pass_=True)])
 out=dict(scope='W130 candidate ledger identity and population comparison only; not live population',source_git_blob=W108_BLOB,namespace_git_blob=NS_BLOB,ledger_sha256=hashlib.sha256(args.country_csv.read_bytes()).hexdigest(),count=len(expected),expected_id_to_index=expected,tests=tests,passed=len(tests))
 (P/'catalog-adapter-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print(len(tests),'/',len(tests))
if __name__=='__main__':main()
