from pathlib import Path
import gzip,csv,collections,hashlib,json
P=Path(__file__).resolve().parent;D=Path(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else P.parent/'w139-district-pre-fix';out={}
s={'protein_chilled_g':3,'pulse_dry_g':28,'veg_fresh_g':5,'veg_preserved_g':28,'fruit_fresh_g':5,'fruit_preserved_g':28,'oil_g':28}
for fn in ['ledger','regional-ledger']:
 fp=D/(fn+'.csv.gz');c=collections.Counter();bad=[];grams=0;lots=set()
 for r in csv.DictReader(gzip.open(fp,'rt')):
  if r['action']=='individual-consume' and r['status']=='ok' and r['unit'] in s:
   for a in r['lot_ids'].split(';'):
    if a.startswith(('init:FOOD_FUTURE:','init:FOOD_RESERVE:')) and int(r['day'])-int(a.split(':')[2])>=s[r['unit']]:
     c[r['scenario']+' '+r['unit']]+=1;lots.add((r['scenario'],a.split('=')[0]));grams+=int(a.split('=')[1]);bad.append({'row':r,'offending_lot_piece':a,'days_since_origin':int(r['day'])-int(a.split(':')[2]),'allowed_age':s[r['unit']]})
 out[fn]={'source_sha256':hashlib.sha256(fp.read_bytes()).hexdigest(),'occurrences':sum(c.values()),'distinct_lots':len(lots),'grams':grams,'by':dict(c),'offending_rows':bad}
(P/('expiry-final.json' if D.name=='w139-district' else 'expiry-pre-fix.json')).write_text(json.dumps(out,indent=2)+'\n')
