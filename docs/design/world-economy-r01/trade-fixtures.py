"""Nonproduction ELC/ELC and MNR/ELC fixture; original intent matters, not only rounded postings."""
from fractions import Fraction
from collections import defaultdict
import json
from pathlib import Path
P=Path(__file__).resolve().parent
class Ledger:
 def __init__(self,b):self.balance=b.copy();self.events={}
 def totals(self):
  c=defaultdict(int)
  for (o,k),v in self.balance.items():c[k]+=v
  return dict(c)
 def commit(self,id,intent,lines):
  canonical=json.dumps(intent,sort_keys=True,separators=(',',':'))
  if id in self.events:return 'idempotent' if self.events[id]==(canonical,tuple(lines)) else 'conflict'
  d=defaultdict(int);sumcur=defaultdict(int)
  for a,c,v in lines:d[a,c]+=v;sumcur[c]+=v
  if any(sumcur.values()):return 'unbalanced'
  if any(self.balance.get(k,0)+v<0 for k,v in d.items()):return 'insufficient'
  for k,v in d.items():self.balance[k]=self.balance.get(k,0)+v
  self.events[id]=(canonical,tuple(lines));return 'committed'
def fxlines(quote,principal,fee):
 f=Fraction(quote['rate']);v=principal*f;minor=v.numerator//v.denominator
 return [('N08-buyer','MNR',-principal-fee),('FX','MNR',principal),('fee','MNR',fee),('FX','ELC',-minor),('N08-buyer','ELC',minor)]
def intent(q,principal,fee):
 return dict(type='FX',buyer='N08-buyer',source_currency='MNR',destination_currency='ELC',principal=principal,fee=fee,quote=q)
l=Ledger({('P032-buyer','ELC'):2000,('N10-seller','ELC'):0,('carrier','ELC'):0,('store','ELC'):0,('N08-buyer','MNR'):4000,('N08-buyer','ELC'):0,('FX','ELC'):10000,('FX','MNR'):10000,('fee','MNR'):0})
total=l.totals();cases=[]
def run(label,expected,call):
 old=l.balance.copy();events=l.events.copy();result=call();assert result==expected,(label,result,expected)
 if result!='committed':assert old==l.balance and events==l.events
 assert l.totals()==total
 cases.append(dict(test=label,result=result,each_currency_conserved=True))
lines=[('P032-buyer','ELC',-1250),('N10-seller','ELC',1000),('carrier','ELC',150),('store','ELC',100)]
run('N10_to_P032_in_ELC_no_FX','committed',lambda:l.commit('s1',dict(type='sale',invoice_currency='ELC',amount=1250,fx=False),lines))
q={'quote_id':'FIX-EX-1','version':1,'rate':'5/4'}
run('MNR_to_ELC_quote','committed',lambda:l.commit('x1',intent(q,1000,30),fxlines(q,1000,30)))
run('MNR_to_ELC_purchase','committed',lambda:l.commit('s2',dict(type='sale',invoice_currency='ELC',amount=1250,previous_fx_event='x1'),[('N08-buyer','ELC',-1250),('N10-seller','ELC',1000),('carrier','ELC',150),('store','ELC',100)]))
qa={'quote_id':'FIX-ROUND','version':1,'rate':'7/10'};qb={'quote_id':'FIX-ROUND','version':2,'rate':'8/10'}
assert fxlines(qa,3,0)==fxlines(qb,3,0) # two different rates round to same posted lines.
run('rounding_first_quote','committed',lambda:l.commit('x2',intent(qa,3,0),fxlines(qa,3,0)))
run('identical_retry','idempotent',lambda:l.commit('x2',intent(qa,3,0),fxlines(qa,3,0)))
run('different_quote_same_postings','conflict',lambda:l.commit('x2',intent(qb,3,0),fxlines(qb,3,0)))
run('insufficient_funds','insufficient',lambda:l.commit('x3',intent(q,999999,0),fxlines(q,999999,0)))
(P/'trade-fixture-results.json').write_text(json.dumps(dict(status='synthetic test only; no calibrated rate or actual trade',test_count=len(cases),tests=cases,opening_totals=total,final_totals=l.totals(),quote_version_conflict_verified=True),indent=2)+'\n')
print('passed',len(cases),l.totals())
