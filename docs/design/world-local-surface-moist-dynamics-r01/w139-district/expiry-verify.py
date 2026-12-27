import csv,gzip,json,hashlib,importlib.util
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('d',P/'build.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
regression=d.expiry_regression()
out={'out_of_order_regression':regression,'corrected_ledgers':{}}
for fn in ('ledger.csv.gz','regional-ledger.csv.gz'):
 f=P/fn;consumed_pieces=0;grams=0;expired_pieces=0;expired_grams=0;discard=0;bad=[]
 with gzip.open(f,'rt') as fp:
  for r in csv.DictReader(fp):
   if r['status']!='ok' or r['unit'] not in d.GROUPS:continue
   if r['action'] in ('grocery-expiry','grocery-quarantine-cold'):discard+=int(r['quantity'])
   if r['action']!='individual-consume':continue
   for a in r['lot_ids'].split(';'):
    lid,n=a.split('=');n=int(n);age=int(r['day'])-int(lid.split(':')[2])
    consumed_pieces+=1;grams+=n
    if not 0<=age<d.SHELF[r['unit']]:
     expired_pieces+=1;expired_grams+=n;bad.append({'scenario':r['scenario'],'day':r['day'],'piece':a})
 out['corrected_ledgers'][fn]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'consumed_pieces':consumed_pieces,'grams':grams,'invalid_pieces':expired_pieces,'invalid_grams':expired_grams,'expiry_or_cold_quarantine_g':discard,'bad':bad};assert not bad,fn
(P/'expiry-verified-after-fix.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out)
