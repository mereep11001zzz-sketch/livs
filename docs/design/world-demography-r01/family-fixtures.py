"""Synthetic family/life chronology fixtures. Not actual Liv identities or legal rules."""
from pathlib import Path
from copy import deepcopy
import json
O=Path(__file__).parent;tests=[]
def ck(n,ok):assert ok,n;tests.append({'name':n,'passed':True})
s={'people':{'G':{'born':-67,'died':None,'place':'N08','household':'H1'},'A':{'born':-38,'died':None,'place':'N08','household':'H1'},'B':{'born':-36,'died':None,'place':'N08','household':'H1'},'X':{'born':-33,'died':None,'place':'N08','household':'H2'}},'ancestry':{'A':['G'],'B':[],'X':[],'G':[]},'legal_parent':{},'guardians':{},'households':{'H1':['G','A','B'],'H2':['X']},'events':{}}
def event(s,e,intent,fn):
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 candidate=deepcopy(s)
 if not fn(candidate):return 'denied'
 candidate['events'][e]=intent;s.clear();s.update(candidate);return 'committed'
def born(s,e,child,year,parents,house,country):
 intent=['birth',child,year,list(parents),house,country]
 def f(a):
  if child in a['people'] or year>0 or house not in a['households'] or len(set(parents))!=len(parents):return False
  # Fixture only: prior-born biological contributors; unknown parent is allowed, not reconstructed.
  if any(p not in a['people'] or a['people'][p]['born']>=year or (a['people'][p]['died'] is not None and a['people'][p]['died']<year-1) for p in parents):return False
  a['people'][child]={'born':year,'died':None,'place':country,'household':house};a['ancestry'][child]=list(parents);a['households'][house].append(child);return True
 return event(s,e,intent,f)
def move(s,e,p,year,place,house,permit=True):
 intent=['move',p,year,place,house,permit]
 def f(a):
  if p not in a['people'] or a['people'][p]['died'] is not None or year<a['people'][p]['born'] or year>0 or not permit:return False
  v=a['people'][p];a['households'][v['household']].remove(p);a['households'].setdefault(house,[]).append(p);v['place']=place;v['household']=house;return True
 return event(s,e,intent,f)
def care(s,e,child,p,year,consent=True,authorized=True,adopt=False):
 intent=['care',child,p,year,consent,authorized,adopt]
 def f(a):
  if child==p or child not in a['people'] or p not in a['people'] or not consent or not authorized:return False
  if a['people'][p]['died'] is not None or a['people'][child]['died'] is not None or year<a['people'][child]['born'] or year<a['people'][p]['born'] or year>0:return False
  # Illustrative fixture: care legal paths distinct. No universal real-world legal age threshold.
  if adopt:
   seen={child};q=[p]
   while q:
    x=q.pop()
    if x in seen:return False
    q.extend(a['legal_parent'].get(x,[]));q.extend(a['ancestry'].get(x,[]))
   a['legal_parent'].setdefault(child,[]).append(p)
  a['guardians'].setdefault(child,[]).append({'guardian':p,'from':year,'active':True});return True
 return event(s,e,intent,f)
def die(s,e,p,year):
 intent=['death',p,year]
 def f(a):
  if p not in a['people'] or a['people'][p]['died'] is not None or year<a['people'][p]['born'] or year>0:return False
  v=a['people'][p];v['died']=year;a['households'][v['household']].remove(p);v['household']=None
  for g in a['guardians'].values():
   for link in g:
    if link['guardian']==p:link['active']=False;link['to']=year
  return True
 return event(s,e,intent,f)
orig=deepcopy(s)
ck('未来の出生を拒否',born(s,'E0','C',1,['A','B'],'H1','N08')=='denied' and s==orig)
ck('出生前の親との矛盾を拒否',born(s,'E0','C',-40,['A'],'H1','N08')=='denied' and s==orig)
ck('不明な親を架空で補わない',born(s,'E1','C',-8,['A'],'H1','N08')=='committed' and s['ancestry']['C']==['A'])
ck('三世代の血縁参照',s['ancestry']['C']==['A'] and s['ancestry']['A']==['G'])
ck('同じ出生イベント再送は1人',born(s,'E1','C',-8,['A'],'H1','N08')=='replay' and len(s['people'])==5)
ck('同一出生ID内容変更拒否',born(s,'E1','C',-7,['A'],'H1','N08')=='conflict')
ck('別イベントで同一個体の出生拒否',born(s,'E2','C',-8,['A'],'H1','N08')=='denied')
ck('生物学的親と同居は別', 'B' in s['households']['H1'] and 'B' not in s['ancestry']['C'])
ck('法的手続未成立の養親は拒否',care(s,'K1','C','X',-6,authorized=False,adopt=True)=='denied')
ck('本人/関係者の同意条件を確認',care(s,'K1','C','X',-6,consent=False,adopt=True)=='denied')
ck('養親の関係を別記録',care(s,'K1','C','X',-6,adopt=True)=='committed' and s['legal_parent']['C']==['X'])
ck('養親成立後も生物学的親を維持',s['ancestry']['C']==['A'])
ck('養親と同居を強制しない',s['people']['C']['household']=='H1' and s['people']['X']['household']=='H2')
ck('養親イベント再送で重複なし',care(s,'K1','C','X',-6,adopt=True)=='replay' and s['legal_parent']['C']==['X'])
ck('循環家系拒否',care(s,'K2','A','C',-5,adopt=True)=='denied')
ck('自分自身を後見人にしない',care(s,'K2','C','C',-5)=='denied')
ck('移住許可なし',move(s,'M1','A',-3,'N06','H3',False)=='denied')
ck('移住・世帯移動を一度だけ',move(s,'M1','A',-3,'N06','H3')=='committed' and 'A' not in s['households']['H1'] and s['households']['H3']==['A'])
ck('移住後も親のID維持',s['ancestry']['C']==['A'] and s['people']['A']['born']==-38)
ck('移住再送で世帯重複なし',move(s,'M1','A',-3,'N06','H3')=='replay' and s['households']['H3']==['A'])
ck('移住の意図変更拒否',move(s,'M1','A',-3,'N07','H3')=='conflict')
ck('死亡前後の年齢矛盾拒否',die(s,'D1','G',-68)=='denied')
ck('死亡後も個体IDと系譜を保持',die(s,'D1','G',-2)=='committed' and s['people']['G']['died']==-2 and s['ancestry']['A']==['G'])
ck('死亡した人を現住人口から除外','G' not in s['households']['H1'])
ck('死亡後の移住拒否',move(s,'M2','G',-1,'N06','H3')=='denied')
ck('死亡イベント再送',die(s,'D1','G',-2)=='replay')
ck('後見者の死亡は関係と履歴の変化',die(s,'D2','X',-1)=='committed' and not s['guardians']['C'][0]['active'])
ck('法的親の過去記録は保持',s['legal_parent']['C']==['X'])
alive={k for k,v in s['people'].items() if v['died'] is None};occupants=[x for h in s['households'].values() for x in h]
ck('世帯現住者は生存IDと1対1',len(occupants)==len(set(occupants)) and set(occupants)==alive)
ck('人口収支 4+1-2=3',len(alive)==3 and len(s['people'])==5)
ck('国際移動で世界人口を増減させない',s['people']['A']['place']=='N06' and len(alive)==3)
ck('成人・子の世代間年齢の整合',s['people']['G']['born']<s['people']['A']['born']<s['people']['C']['born'])
(O/'family-fixture-results.json').write_text(json.dumps({'status':'synthetic life history tests only','count':len(tests),'passed':sum(t['passed'] for t in tests),'tests':tests,'family_fixture':s},ensure_ascii=False,indent=2)+'\n')
print(len(tests),'PASS')
