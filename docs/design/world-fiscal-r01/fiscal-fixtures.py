from pathlib import Path
import json
from fractions import Fraction
D=Path(__file__).resolve().parent
H={r['id']:r['baseline'] for r in json.loads((D.parent/'world-living-costs-r01/household-review.json').read_text())}
R=json.loads((D.parent/'world-public-services-r01/service-fixture-results.json').read_text())
tests=[]
def ck(name,condition,**items):
 assert condition,name
 tests.append(dict(name=name,passed=True,**items))
def pit(gross):
 if gross<0: raise ValueError('negative taxable gross')
 return (max(0,min(gross,96000)-32000)*800+max(0,gross-96000)*1600)//10000
def payroll(gross):
 return dict(gross=gross,income_tax=pit(gross),health=gross*4//100,pension=gross*5//100,unemployment=gross//100,net=gross-pit(gross)-gross*4//100-gross*5//100-gross//100)
wages=[payroll(x) for x in (32000,64000,96000,128000,192000,256000)]
h=payroll(H['H02']['gross'])
ck('H02 same prior net',h['net']==H['H02']['net_income']==104960 and h['income_tax']==10240,**h)
ck('H02 dedicated contributions preserved',h['health']==5120 and h['pension']==6400 and h['unemployment']==1280)
ck('marginal threshold continuity',pit(32000)==0 and pit(96000)==5120 and pit(96001)>=pit(96000))
ck('monotonic net',all(a['net']<=b['net'] for a,b in zip(wages,wages[1:])))
ck('lower taxable amounts not subject to highest rate',pit(64000)==2560 and pit(128000)==10240)
# priced offer remains VAT-inclusive, no added duplicate consumption tax; receipt no net fractional minor units
def inside(price,bp):return price*bp//(10000+bp)
vat=inside(800,1000)
ck('WORLD76 meal inclusive',vat==72 and (800-vat)+vat==800,displayed=800,net=728,tax=72)
ck('exempt item',inside(800,0)==0)
# B2B: input-credit offset only with eligible invoice and tax actually recorded.
def vat_net(output,credit,valid): return output-(credit if valid else 0)
ck('input credit respected',vat_net(1000,600,True)==400)
ck('unverified invoice cannot credit',vat_net(1000,600,False)==1000)
ck('refund is separate payable',vat_net(600,1000,True)==-400)
# Resource income cannot materialize when no verified production or contract.
def royalty(value,rights,production):
 return value*5//100 if rights and production else 0
ck('no ghost resource royalties',royalty(100000,True,False)==royalty(100000,False,True)==0)
ck('authorized resource royalties case',royalty(100000,True,True)==5000)
# Fiscal need vs local resource comparison, local receipts are real source candidates, not grants counted twice.
areas=[dict(name='千凪・仮比較',population=1000,own=80000,need=100000),dict(name='北凪・仮比較',population=1000,own=40000,need=100000)]
pool=60000
def distribute(areas,pool):
 if pool<0:raise ValueError('negative pool')
 gaps=[max(0,a['need']-a['own']) for a in areas]
 amount=min(pool,sum(gaps))
 if not sum(gaps):return [0]*len(areas)
 quota=[Fraction(amount*g,sum(gaps)) for g in gaps];ret=[int(v) for v in quota]
 for i in sorted(range(len(areas)),key=lambda i:(-(quota[i]-ret[i]),i))[:amount-sum(ret)]:ret[i]+=1
 return ret
for a,g in zip(areas,distribute(areas,pool)):
 a.update(grant=g,available=a['own']+g,paid=min(a['need'],a['own']+g),unfunded=max(0,a['need']-a['own']-g))
ck('gap-based grants',[(a['grant'],a['unfunded']) for a in areas]==[(15000,5000),(45000,15000)],areas=areas)
ck('grants capped by gaps',distribute(areas,100000)==[20000,60000])
ck('zero pool',distribute(areas,0)==[0,0])
ck('reproducible exact remainder',sum(distribute(areas,59999))==59999)
# General budget: actual cash, accrual and spending authority separate.
national={'opening_cash':25000,'collected_own_tax':120000,'authorized_own_spending':40000,'transfer':sum(a['grant'] for a in areas)}
national['closing_cash']=national['opening_cash']+national['collected_own_tax']-national['authorized_own_spending']-national['transfer']
ck('national cash conservation',national['closing_cash']==45000,**national)
consol={'opening_cash':25000,'external_revenues':120000+sum(a['own'] for a in areas),'external_paid':40000+sum(a['paid'] for a in areas),'closing_cash':national['closing_cash'],'unfunded_planning_need':sum(a['unfunded'] for a in areas)}
ck('internal transfers eliminated',consol['external_revenues']==240000 and consol['external_paid']==220000 and consol['opening_cash']+consol['external_revenues']-consol['external_paid']==consol['closing_cash'],**consol)
# unfilled need is not a payable unless expense incurred or a legal obligation exists.
ck('unfunded plan separately classified',consol['unfunded_planning_need']==20000)
ledger={'cash':45000,'liability':20000,'expense':0,'revenue':0}
# borrowing changes assets and liabilities but not tax receipt; repayment principal not expense
ledger['cash']+=30000;ledger['liability']+=30000
ck('borrowing not revenue',ledger['cash']==75000 and ledger['liability']==50000 and ledger['revenue']==0)
ledger['cash']-=10000;ledger['liability']-=10000
ck('principal not operating expense',ledger['cash']==65000 and ledger['liability']==40000 and ledger['expense']==0)
ledger['cash']-=1000;ledger['expense']+=1000
ck('interest counts as expense',ledger['cash']==64000 and ledger['expense']==1000)
# spending only approved and actual budget + cash; distinct accrued liabilities
cash=30000; cap=20000; events={}
def pay(tx,amount,approved,version,actual_done):
 global cash,cap
 signature=(amount,approved,version,actual_done)
 if tx in events:return 'duplicate' if events[tx]==signature else 'conflict'
 if not approved or version!='W82-R01':return 'authority'
 if amount<0 or amount>cap:return 'budget'
 if not actual_done:return 'not delivered'
 if amount>cash:return 'liquidity'
 cash-=amount;cap-=amount;events[tx]=signature;return 'paid'
ck('no expenditure over voted appropriation',pay('A',21000,True,'W82-R01',True)=='budget')
ck('unapproved expenditure denied',pay('B',1000,False,'W82-R01',True)=='authority')
ck('old rule invalid',pay('C',1000,True,'old',True)=='authority')
ck('no phantom delivery',pay('D',1000,True,'W82-R01',False)=='not delivered')
ck('authorized delivery paid',pay('E',12000,True,'W82-R01',True)=='paid' and cash==18000 and cap==8000)
ck('same tx replay denied',pay('E',12000,True,'W82-R01',True)=='duplicate' and cash==18000)
ck('changed tx intent conflict',pay('E',11000,True,'W82-R01',True)=='conflict' and cash==18000)
# separate scenario: appropriated cash not yet collected.
cash=2000;cap=8000
ck('appropriation without liquidity is not payment',pay('F',4000,True,'W82-R01',True)=='liquidity' and cash==2000)
out={'status':'synthetic design fixtures, not actual tax law or engine','passed':len(tests),'failed':0,'tests':tests,'wage_examples':wages,'national':national,'local':areas,'consolidated':consol,'actual_revenue_verified':False}
(D/'fiscal-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS',len(tests))
