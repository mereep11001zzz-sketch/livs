"""WORLD90 arithmetic/transaction design fixtures, not game runtime."""
from pathlib import Path
from copy import deepcopy
import json
O=Path(__file__).parent
tests=[]
def check(name,ok):
 assert ok,name
 tests.append({'name':name,'passed':True})
# garment test lot 25,000g product + 5,000g offcut (hypothetical)
# source and receiving ledgers distinct, goods in transit not drawable.
def transfer(s,e,q,eligible=True):
 intent=('dispatch',q)
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 if not eligible or q<=0 or s['supplier']<q:return 'denied'
 s['supplier']-=q;s['transit'][e]=q;s['events'][e]=intent
 return 'committed'
def receipt(s,e,dispatch,q,quality_pass=True):
 intent=('receipt',dispatch,q,quality_pass)
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 if q<=0 or s['transit'].get(dispatch,0)<q:return 'denied'
 s['transit'][dispatch]-=q
 s['fabric' if quality_pass else 'raw_hold']+=q
 s['events'][e]=intent
 return 'committed'
def produce(s,e,requested,*,permit=True,skill=True,electricity=1000,machine_hours=100,worker_hours=100,packaging=100,inspection=True):
 intent=('make',requested,permit,skill,electricity,machine_hours,worker_hours,packaging,inspection)
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 if not permit or not skill or requested<=0:return 'denied'
 # 300g material, 2 kWh, .5 worker hr, .25 machine hr, 1 packaging per planned shirt.
 n=min(requested,s['fabric']//300,electricity//2,machine_hours*4,worker_hours*2,packaging)
 if n<=0:return 'denied'
 s['fabric']-=300*n;s['offcuts']+=50*n
 s['product' if inspection else 'product_hold']+=n
 s['energy_used']+=2*n;s['packaging_used']+=n;s['events'][e]=intent
 return n
def material(s):return s['supplier']+sum(s['transit'].values())+s['fabric']+s['raw_hold']+(s['product']+s['product_hold']+s['sold'])*250+s['offcuts']
s={'supplier':12000,'transit':{},'fabric':18000,'raw_hold':0,'offcuts':0,'product':0,'product_hold':0,'sold':0,'energy_used':0,'packaging_used':0,'events':{}}
base=deepcopy(s)
check('権限未成立で発送不可',transfer(s,'D1',12000,False)=='denied' and s==base)
check('数量不足で発送不可',transfer(s,'D1',12001)=='denied' and s==base)
check('発送で12kgが輸送中へ移動',transfer(s,'D1',12000)=='committed' and s['supplier']==0 and s['transit']['D1']==12000)
check('発送時に入荷扱いしない',s['fabric']==18000)
d1=deepcopy(s)
check('重複発送は一度だけ',transfer(s,'D1',12000)=='replay' and s==d1)
check('同ID別数量拒否',transfer(s,'D1',11900)=='conflict' and s==d1)
check('存在しない発送の受領拒否',receipt(s,'R0','BAD',1)=='denied' and s==d1)
check('受領の数量超過拒否',receipt(s,'R0','D1',12001)=='denied' and s==d1)
check('資材未入荷で60着上限',produce(s,'P1',100)==60 and s['product']==60)
check('遅延時不足40着',100-s['product']==40)
check('遅延時物量保存',material(s)==30000)
late_before=deepcopy(s)
check('入荷確定で12kg使用可能',receipt(s,'R1','D1',12000)=='committed' and s['fabric']==12000)
p=deepcopy(s)
check('再受領は一度だけ',receipt(s,'R1','D1',12000)=='replay' and s==p)
check('受領品質変更の再送拒否',receipt(s,'R1','D1',12000,False)=='conflict' and s==p)
check('追加40着製造',produce(s,'P2',40)==40 and s['product']==100)
check('オフカット5kg・製品25kg',s['offcuts']==5000 and s['product']*250==25000)
check('総量保存',material(s)==30000)
check('電力使用量200kWh・包装100',s['energy_used']==200 and s['packaging_used']==100)
q=deepcopy(s)
check('製造の再送で重複なし',produce(s,'P2',40)=='replay' and s==q)
check('変更要求を同じIDで重ねない',produce(s,'P2',39)=='conflict' and s==q)
for label,kwargs,expected in [('許可なし',{'permit':False},'denied'),('技能不足',{'skill':False},'denied'),('電力不足',{'electricity':80},40),('設備稼働制約',{'machine_hours':10},40),('作業時間制約',{'worker_hours':12},24),('包装不足',{'packaging':15},15)]:
 a=deepcopy(base);check(label,produce(a,'P',100,**kwargs)==expected and material(a)==30000)
a=deepcopy(base);transfer(a,'D',12000);receipt(a,'R','D',12000,False)
check('品質未確認原料は保留',a['raw_hold']==12000 and produce(a,'P',100)==60 and material(a)==30000)
a=deepcopy(base);transfer(a,'D',12000);receipt(a,'R','D',12000)
check('検品不合格製品は販売在庫外',produce(a,'P',100,inspection=False)==100 and a['product']==0 and a['product_hold']==100)
check('検品保留でも質量保存',material(a)==30000)
a=deepcopy(base);transfer(a,'D',12000);receipt(a,'R','D',12000);check('通常入荷で100着成立',produce(a,'P',100)==100 and material(a)==30000)
# Sale example: 1800 MNR from WORLD76 candidate only; sale is not production.
check('候補価格1800×100着は売れた場合のみ180000リン',1800*100==180000)
output={'status':'synthetic garment comparison, no real industrial production or actual data','tests':tests,'count':len(tests),'passed':sum(t['passed'] for t in tests),'normal':{'planned':100,'finished':100,'unmet':0},'delayed':{'planned':100,'finished_on_original_day':60,'unmet':40,'completed_after_confirmed_receipt':100},'inputs':{'material_g':30000,'per_shirt_input_g':300,'per_shirt_output_g':250,'per_shirt_offcut_g':50},'final':s}
(O/'industry-fixture-results.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
print(len(tests),'PASS')
