"""Synthetic design fixtures, independent of the game runtime and actual law."""
from copy import deepcopy
from pathlib import Path
import json
from collections import Counter
OUT=Path(__file__).parent
tests=[]
def check(name, test):
    assert test, name
    tests.append({'test':name,'passed':True})
def valid_shares(shares): return all(0 < v <= 10000 for v in shares.values()) and sum(shares.values())==10000
def inside(p,c):
    x,y,w,h=p; a,b,u,v=c
    return a>=x and b>=y and u>0 and v>0 and a+u<=x+w and b+v<=y+h
def overlap(a,b): return max(a[0],b[0])<min(a[0]+a[2],b[0]+b[2]) and max(a[1],b[1])<min(a[1]+a[3],b[1]+b[3])
def area(r): return r[2]*r[3]
def split_valid(p,cs): return all(inside(p,c) for c in cs) and sum(map(area,cs))==area(p) and not any(overlap(a,b) for i,a in enumerate(cs) for b in cs[i+1:])
check('共同持分100%',valid_shares({'A':6000,'B':4000}))
check('持分超過拒否',not valid_shares({'A':6000,'B':5000}))
check('持分不足拒否',not valid_shares({'A':5000,'B':4000}))
check('負持分拒否',not valid_shares({'A':11000,'B':-1000}))
p=(0,0,50,20); good=[(0,0,30,20),(30,0,20,20)]
check('1000m²分筆→600+400',split_valid(p,good))
check('同面積でも重複分筆拒否',not split_valid(p,[(0,0,30,20),(25,0,20,20)]))
check('外部境界越え拒否',not split_valid(p,[(0,0,30,20),(35,0,20,20)]))
check('欠損面積拒否',not split_valid(p,[(0,0,30,20),(30,0,19,20)]))
state={'parcel_id':'FIX-P01','title':'LIV-A','operator':'LIV-T','lease':{'tenant':'LIV-T','from_day':1,'to_day':14,'rent':39200},'restriction':'conservation-v1','easement':'public-path-v1','lien':None,'revision':1,'wallet':{'LIV-A':50000,'LIV-B':900000,'LIV-T':104960},'events':{}}
def sale(s,event,seller,buyer,price,expected_revision,consent=True,transfer_eligible=True):
    intent=(seller,buyer,price,expected_revision)
    if event in s['events']: return 'replay' if s['events'][event]==intent else 'conflict'
    if s['revision']!=expected_revision or s['title']!=seller or not consent or not transfer_eligible or s['lien'] or price<=0 or seller==buyer or s['wallet'].get(buyer,0)<price:return 'denied'
    s['wallet'][buyer]-=price;s['wallet'][seller]+=price;s['title']=buyer;s['revision']+=1;s['events'][event]=intent
    return 'committed'
orig=deepcopy(state)
check('無権利者売却拒否',sale(state,'E0','LIV-T','LIV-B',400000,1)=='denied' and state==orig)
check('条件不成立・変更なし',sale(state,'E0','LIV-A','LIV-B',400000,1,transfer_eligible=False)=='denied' and state==orig)
check('資金不足・変更なし',sale(state,'E0','LIV-A','LIV-B',1000000,1)=='denied' and state==orig)
check('同意なし拒否',sale(state,'E0','LIV-A','LIV-B',400000,1,consent=False)=='denied' and state==orig)
state['lien']='FIX-LIEN';lien=deepcopy(state)
check('担保未処理拒否',sale(state,'E0','LIV-A','LIV-B',400000,1)=='denied' and state==lien)
state['lien']=None
check('所有権と資金同時移転',sale(state,'E1','LIV-A','LIV-B',400000,1)=='committed' and state['title']=='LIV-B' and state['wallet']['LIV-A']==450000 and state['wallet']['LIV-B']==500000)
check('現利用者・賃借権維持',state['operator']==orig['operator'] and state['lease']==orig['lease'])
check('保護・通行権維持',state['restriction']==orig['restriction'] and state['easement']==orig['easement'])
check('資金総額保存',sum(state['wallet'].values())==sum(orig['wallet'].values()))
post=deepcopy(state)
check('再送で二重支払なし',sale(state,'E1','LIV-A','LIV-B',400000,1)=='replay' and state==post)
check('同一ID内容変更拒否',sale(state,'E1','LIV-A','LIV-B',400001,1)=='conflict' and state==post)
check('旧版による競合売買拒否',sale(state,'E2','LIV-A','LIV-T',40000,1)=='denied' and state==post)
def access(physical,permission,open_time): return physical and permission and open_time
check('物理的通過と権利は別',not access(True,False,True))
check('権利があっても閉鎖時は不可',not access(True,True,False))
check('許可・物理・時間成立',access(True,True,True))
def build(owner_or_lease, permit, conservation_allows, engineering): return all([owner_or_lease,permit,conservation_allows,engineering])
check('所有のみで建設不可',not build(True,False,True,True))
check('許可のみでも保護に抵触不可',not build(True,True,False,True))
check('建築許可と構造成立は別',not build(True,True,True,False))
check('全部成立なら施工候補',build(True,True,True,True))
# Lease payment, deposit and household operating budget are distinct.
house={'gross':128000,'deductions':23040,'net':104960,'rent_14d':39200,'other_costs':38860}
house['remaining']=house['net']-house['rent_14d']-house['other_costs']
house['hypothetical_refundable_deposit']=20000
house['cash_remaining_with_new_deposit']=house['remaining']-house['hypothetical_refundable_deposit']
check('WORLD76 H02家計維持',house['gross']-house['deductions']==house['net'] and house['remaining']==26900)
check('敷金は支出と別の返還請求残高',house['cash_remaining_with_new_deposit']==6900)
check('賃貸期間の満了',not (state['lease']['from_day']<=15<=state['lease']['to_day']))
check('賃借終了は所有権変更ではない',state['title']=='LIV-B')
result={'status':'synthetic design fixtures only','count':len(tests),'passed':sum(t['passed'] for t in tests),'tests':tests,'fixture_parcel':{'area_m2':area(p),'split_m2':list(map(area,good))},'sale_before':orig,'sale_after':state,'household_comparison':house}
(OUT/'land-rights-fixture-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(len(tests),'pass')
