"""Design-only hypothetical ledger fixtures; deliberately no live monetary rates or engine integration."""
from fractions import Fraction
from collections import defaultdict
from pathlib import Path
import json
P=Path(__file__).resolve().parent
class Ledger:
 def __init__(self,balances): self.b=balances.copy(); self.events={}
 def sums(self):
  tot=defaultdict(int)
  for (owner,cur),v in self.b.items():tot[cur]+=v
  return dict(tot)
 def commit(self,eid,lines):
  lines=tuple(lines)
  if eid in self.events:return 'idempotent' if self.events[eid]==lines else 'conflict'
  d=defaultdict(int);curr=defaultdict(int)
  for owner,cur,amount in lines:
   if not isinstance(amount,int):return 'invalid_amount'
   d[owner,cur]+=amount;curr[cur]+=amount
  if any(curr.values()):return 'unbalanced'
  if any(self.b.get(key,0)+val<0 for key,val in d.items()):return 'insufficient'
  for key,val in d.items():self.b[key]=self.b.get(key,0)+val
  self.events[eid]=lines;return 'committed'
 def exchange(self,eid,quote,now,principal,fee):
  if eid in self.events:
   return self.commit(eid,self.fxlines(quote,principal,fee))
  if now>quote['expires']:return 'expired'
  return self.commit(eid,self.fxlines(quote,principal,fee))
 def fxlines(self,q,principal,fee):
  # floor to deliverable target minor units; fraction remains part of quoted conversion;
  # actual accounting never credits a fractional minor unit. No separate money generated.
  if principal<=0 or fee<0: raise ValueError('amount')
  target=principal*q['minor_per_minor'];deliver=target.numerator//target.denominator
  return [('liv','MNR',-principal-fee),('fx','MNR',principal),('fee','MNR',fee),('fx','AVR',-deliver),('liv','AVR',deliver)]
l=Ledger({('liv','MNR'):2000,('shop','MNR'):0,('fx','MNR'):10000,('fx','AVR'):10000,('liv','AVR'):0,('fee','MNR'):0,('foreign_shop','AVR'):0})
initial=l.sums();cases=[]
def run(label,want,call):
 before=l.b.copy();ev=l.events.copy();result=call();assert result==want,(label,want,result)
 if want!='committed':assert l.b==before and l.events==ev
 assert l.sums()==initial
 cases.append(dict(test=label,result=result,currency_totals_preserved=True))
run('local_purchase','committed',lambda:l.commit('buy1',[('liv','MNR',-300),('shop','MNR',300)]))
quote={'quote_id':'FIX-Q1','expires':10,'minor_per_minor':Fraction(7,10)}
run('fx_two_currency_purchase_with_fee','committed',lambda:l.exchange('fx1',quote,1,1000,20))
assert l.b['liv','AVR']==700 and l.b['fee','MNR']==20
run('duplicate_request_same_payload','idempotent',lambda:l.exchange('fx1',quote,11,1000,20))
run('duplicate_request_changed_payload','conflict',lambda:l.exchange('fx1',quote,1,1001,20))
run('expired_quote','expired',lambda:l.exchange('fx2',quote,11,100,0))
run('insufficient_buyer_balance','insufficient',lambda:l.exchange('fx3',quote,1,10000,0))
run('insufficient_fx_reserve','insufficient',lambda:l.commit('fx4',[('liv','MNR',-1),('fx','MNR',1),('fx','AVR',-20000),('liv','AVR',20000)]))
run('invalid_unbalanced_currency','unbalanced',lambda:l.commit('bad',[('liv','MNR',-1),('liv','AVR',1)]))
run('foreign_purchase','committed',lambda:l.commit('buy2',[('liv','AVR',-525),('foreign_shop','AVR',525)]))
run('refund_same_currency','committed',lambda:l.commit('refund',[('foreign_shop','AVR',-100),('liv','AVR',100)]))
run('fractional_minor_rounding','committed',lambda:l.exchange('round',quote,1,3,0))
assert l.b['liv','AVR']==277
(P/'ledger-fixture-results.json').write_text(json.dumps(dict(status='hypothetical design fixtures only',fictional_quote='7/10 AVR minor units per MNR; NOT a calibrated exchange rate',initial_currency_totals=initial,final_currency_totals=l.sums(),test_count=len(cases),tests=cases),indent=2)+'\n')
print(len(cases),'fixtures passed',l.sums())
