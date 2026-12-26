from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
tests=[]
def ck(name,condition,**info):
 assert condition,name
 tests.append(dict(name=name,passed=True,**info))
pairs={r['id']:r for r in json.loads((D/'bilateral-discussion-candidates.json').read_text())}
p=pairs['BI-N10-P032']
ck('candidate pair only',not p['ratified'] and not p['signed'] and p['effective_date'] is None and p['route_verified']==False)
# Synthetic treaty, not the proposed countries' actual law. Both countries must approve same text/edition.
T={'id':'TEST-BI01','version':1,'parties':['N10','P032'],'scope':['trade_goods'],'effective':10,'notice_period':3,'terms':{'tariff_bp':300,'goods':['TEST-PART']}}
def digest(t):return hashlib.sha256(json.dumps(t,sort_keys=True).encode()).hexdigest()
signed={};ratified={};withdrawals={}
def approve(country,which,auth,kind):
 if country not in T['parties'] or not auth:return 'authority'
 if which!=digest(T):return 'version conflict'
 if kind=='sign':signed[country]=which
 elif kind=='ratify':
  if signed.get(country)!=which:return 'not signed'
  if ratified.get(country)==which:return 'duplicate'
  ratified[country]=which
 else:return 'unknown'
 return 'recorded'
def active(day,party,domain):
 return (party in T['parties'] and domain in T['scope'] and day>=T['effective'] and all(ratified.get(c)==digest(T) for c in T['parties']) and not any(day>=d for d in withdrawals.values()))
ck('outsider cannot ratify',approve('N08',digest(T),True,'ratify')=='authority')
ck('wrong text version',approve('N10','old',True,'sign')=='version conflict')
ck('unauthorized signature',approve('N10',digest(T),False,'sign')=='authority')
ck('ratification without signature refused',approve('N10',digest(T),True,'ratify')=='not signed')
ck('both signatures not sufficient',approve('N10',digest(T),True,'sign')=='recorded' and approve('P032',digest(T),True,'sign')=='recorded' and not active(10,'N10','trade_goods'))
ck('one ratification insufficient',approve('N10',digest(T),True,'ratify')=='recorded' and not active(10,'N10','trade_goods'))
ck('duplicate ratification',approve('N10',digest(T),True,'ratify')=='duplicate')
ck('two ratifications still wait effective date',approve('P032',digest(T),True,'ratify')=='recorded' and not active(9,'N10','trade_goods'))
ck('effective treaty',active(10,'N10','trade_goods'))
ck('nonmember and domain not implied',not active(10,'N08','trade_goods') and not active(10,'N10','education'))
def tariff(goods,day,verified_origin,principal):
 rate=T['terms']['tariff_bp'] if goods in T['terms']['goods'] and verified_origin and active(day,'N10','trade_goods') else 1000
 return principal*rate//10000
ck('listed origin-verified product rate',tariff('TEST-PART',10,True,10000)==300)
ck('other product regular rate',tariff('TEST-OTHER',10,True,10000)==1000)
ck('unverified origin not eligible',tariff('TEST-PART',10,False,10000)==1000)
ck('before effective ordinary rate',tariff('TEST-PART',9,True,10000)==1000)
# Different legal texts cannot silently activate.
amended={**T,'version':2,'terms':{'tariff_bp':200,'goods':['TEST-PART']}}
ck('changed text requires new approvals',all(v!=digest(amended) for v in ratified.values()))
def withdraw(country,day,auth):
 if country not in T['parties'] or not auth:return 'authority'
 if country in withdrawals:return 'duplicate'
 withdrawals[country]=day+T['notice_period'];return 'recorded'
ck('withdrawal notice preserves original effective period',withdraw('P032',12,True)=='recorded' and active(14,'N10','trade_goods') and not active(15,'N10','trade_goods'))
ck('withdrawal duplicate',withdraw('P032',12,True)=='duplicate')
ck('postwithdrawal new transaction base rate',tariff('TEST-PART',15,True,10000)==1000)
# Education/housing/job: organization membership, qualification recognition, entry, admission and actual services are separate.
def study(education_agreement,qualification_recognized,permission,admitted,slot,route,funding):
 if not education_agreement:return 'individual recognition review'
 if not qualification_recognized:return 'qualification review'
 if not permission:return 'entry permission pending'
 if not admitted or not slot:return 'admission/seat pending'
 if not route:return 'travel unavailable'
 if not funding:return 'funding pending'
 return 'study arrangement possible'
for name,args,expected in [
 ('global membership not recognition',(False,True,True,True,True,True,True),'individual recognition review'),
 ('recognition not automatic',(True,False,True,True,True,True,True),'qualification review'),
 ('entry distinct',(True,True,False,True,True,True,True),'entry permission pending'),
 ('seat distinct',(True,True,True,True,False,True,True),'admission/seat pending'),
 ('route distinct',(True,True,True,True,True,False,True),'travel unavailable'),
 ('funding distinct',(True,True,True,True,True,True,False),'funding pending'),
 ('all conditions',(True,True,True,True,True,True,True),'study arrangement possible')]:
 ck('study '+name,study(*args)==expected)
# Real resources and accepted aid request, no duplicate.
stocks={'donor':120,'recipient':0};sent={}
def aid(tx,n,accepted,allocated,transport):
 intent=(n,accepted,allocated,transport)
 if tx in sent:return 'duplicate' if sent[tx]==intent else 'conflict'
 if not accepted:return 'request/consent pending'
 if not allocated or n<=0 or n>stocks['donor']:return 'resources unavailable'
 if not transport:return 'transport pending'
 stocks['donor']-=n;stocks['recipient']+=n;sent[tx]=intent;return 'delivered'
ck('aid consent required',aid('R1',80,False,True,True)=='request/consent pending')
ck('aid cannot create stock',aid('R2',130,True,True,True)=='resources unavailable')
ck('aid not delivered without route',aid('R3',80,True,True,False)=='transport pending' and stocks['recipient']==0)
ck('aid delivered conserved',aid('R4',80,True,True,True)=='delivered' and stocks=={'donor':40,'recipient':80})
ck('aid same event replay',aid('R4',80,True,True,True)=='duplicate' and stocks['recipient']==80)
ck('aid changed intent rejected',aid('R4',60,True,True,True)=='conflict')
out={'status':'synthetic treaty and service fixtures only','passed':len(tests),'failed':0,'tests':tests,'trade_comparison':{'invoice_minor':10000,'before_effective':1000,'effective_eligible':300,'after_withdrawal':1000,'currency_code':'ELC','actual_rate':False},'actual_treaties_verified':False}
(D/'international-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS',len(tests))
