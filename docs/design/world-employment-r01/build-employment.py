"""WORLD91 comparison envelopes. No individual Livs, jobs, facilities or labor law generated."""
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
import json,hashlib
O=Path(__file__).parent
src=json.loads((O/'employment-input.json').read_text())
I={x['country_id']:x for x in src['industry']}
Z=src['zones']
roles={
 'F':{'ja':'食料・一次産業','examples':['栽培・収穫','農産加工','漁業・養殖'],'survey':['B03'],'skill_evidence':['生産・衛生・道具操作','現場経験']},
 'M':{'ja':'製造・素材','examples':['機械組立','繊維加工','加工設備担当','品質検査'],'survey':['B01','B02','B04','B05','M01'],'skill_evidence':['工程・部材・設備の理解','検査・安全教育']},
 'T':{'ja':'交通・物流','examples':['配送担当','鉄道運行補助','倉庫管理'],'survey':['B02'],'skill_evidence':['経路・積載・設備操作','必要時の資格']},
 'C':{'ja':'建築・設備','examples':['建築設計','設備施工','維持管理'],'survey':['B05','B07'],'skill_evidence':['図面・接続・実物の制約','安全・経験']},
 'S':{'ja':'商業・飲食・接客','examples':['販売員','調理担当','宿泊受付'],'survey':['B03','B04'],'skill_evidence':['取引・接客','調理・衛生などの個別能力']},
 'H':{'ja':'医療・福祉','examples':['医療職','ケア職','補助職'],'survey':['B06'],'skill_evidence':['職域別教育・資格・権限','実習・監督']},
 'E':{'ja':'教育・研究','examples':['教員','研修担当','研究職'],'survey':['B06','B08'],'skill_evidence':['教科知識・指導・研究能力','必要時の資格']},
 'D':{'ja':'情報・創作・通信','examples':['開発者','デザイナー','制作・運営'],'survey':['B01','B08'],'skill_evidence':['知識・実作品・道具','協働経験']},
 'A':{'ja':'行政・金融・組織運営','examples':['事務','会計','地域行政担当'],'survey':[],'skill_evidence':['制度・記録・権限','専門知識']},
 'R':{'ja':'修理・手入れ・再利用','examples':['整備','衣類補修','家電修理','回収'],'survey':['R01'],'skill_evidence':['診断・適合・部品交換','安全・道具操作']},
}
keys=list(roles)
# Independent test inputs; not real age distribution or legal working ages.
scenarios={'younger':([26,19,41,14], [0,60,78,15]),'base':([21,17,45,17],[0,65,80,20]),'older':([16,14,43,27],[0,64,78,24])}
age_keys=['0_17','18_29','30_64','65_plus']
# Demand mix by broad zone, not measured job demand or capacity.
demand_base={'urban':[6,14,10,10,20,10,8,8,8,6],'rural':[25,10,9,10,15,8,7,3,5,8]}
# Separate skill/preference profiles; not inferred from national wealth nor assigned to individuals.
supply_base={'urban':[7,11,10,9,22,8,8,7,10,8],'rural':[28,9,9,9,14,6,6,3,7,9]}
def split(n,ws):
 den=sum(ws); q=[n*w//den for w in ws];r=[n*w%den for w in ws]
 for i in sorted(range(len(q)),key=lambda i:(-r[i],i))[:n-sum(q)]:q[i]+=1
 assert sum(q)==n
 return q
def rounded(n,num,den):return (n*num+den//2)//den
def make(z,sc):
 cid=z['country_id'];i=I[cid];pop=z['population'];k='urban' if z['kind']=='urban_catchment' else 'rural'
 age,part=scenarios[sc];ages=split(pop,age);particip=[rounded(a,p,100) for a,p in zip(ages,part)]
 workers=sum(particip)
 # Planned slots separate from actual businesses, use 46%/37% as editable comparison assumption.
 # 2 percentage points for relevant industrial survey categories, applied as weight, not realized jobs.
 slots=rounded(pop,46 if k=='urban' else 37,100)
 tags=set(i['sector_survey_ids']); weights=[w+(2 if set(roles[r]['survey'])&tags and r!='R' else 0) for w,r in zip(demand_base[k],keys)]
 # Prior skill/training is a W77 comparison value only; explicitly sensitivity, not individual capability.
 training=i['skill_capital_prior']['training']
 adjustment=round((training-.5)*6)
 sup=[max(1,w+(adjustment if r in ('H','E','D') else 0)) for w,r in zip(supply_base[k],keys)]
 dd=split(slots,weights);ss=split(workers,sup); matches=[min(a,b) for a,b in zip(dd,ss)]
 return {'zone_id':z['zone_id'],'country_id':cid,'hub_id':z['hub_id'],'kind':k,'population':pop,'age_cohorts':dict(zip(age_keys,ages)),'available_candidate_by_age':dict(zip(age_keys,particip)),'available_people':workers,'planned_slots':slots,'skill_interest_envelope':dict(zip(keys,ss)),'work_demand_envelope':dict(zip(keys,dd)),'local_group_match_ceiling':dict(zip(keys,matches)),'unmatched_available_at_group_ceiling':workers-sum(matches),'unfilled_slots_at_group_ceiling':slots-sum(matches),'training_prior':training,'actual_employment_count':None,'actual_job_vacancies':None,'actual_individuals_generated':False}
def sumrows(rows):
 a=Counter();s=Counter();d=Counter();m=Counter()
 for x in rows:
  for k in ['population','available_people','planned_slots','unmatched_available_at_group_ceiling','unfilled_slots_at_group_ceiling']:a[k]+=x[k]
  s.update(x['skill_interest_envelope']);d.update(x['work_demand_envelope']);m.update(x['local_group_match_ceiling'])
 a['group_match_ceiling']=sum(m.values())
 return dict(a,skill_interest_envelope=dict(s),work_demand_envelope=dict(d),local_group_match_ceiling=dict(m))
assert len(I)==172 and len(Z)==528 and len({z['zone_id'] for z in Z})==528
assert sum(z['population'] for z in Z)==500000000
all_s={k:[make(z,k) for z in Z] for k in scenarios}
base=all_s['base']
group=defaultdict(list)
for r in base:group[r['country_id']].append(r)
countries=[]
for cid,rows in group.items():
 v=sumrows(rows);p=I[cid]
 assert v['population']==p['population'] and sum(x['population'] for x in rows if x['kind']=='urban')==p['urban_population']
 countries.append(dict(country_id=cid,country_ja=p['country_ja'],existing_industry_direction=p['existing_industry_direction'],brand_candidate_ids=p['brand_candidate_ids'],**v,actual_employment_count=None,actual_job_vacancies=None))
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
save('occupation-family-candidates.json',roles);save('zone-employment-envelopes.json',base);save('country-employment-envelopes.json',countries)
summary={k:sumrows(v) for k,v in all_s.items()}
for k,v in summary.items():assert v['group_match_ceiling']+v['unmatched_available_at_group_ceiling']==v['available_people'] and v['group_match_ceiling']+v['unfilled_slots_at_group_ceiling']==v['planned_slots']
# Within-category capacity ceiling, not actual job acceptance/matching.
save('employment-comparison.json',{'status':'scenario envelope comparison only: no employment/age statistics observed, no actual registered jobs or individual assignment','scenarios':scenarios,'demand_slot_population_percent':{'urban':46,'rural':37},'base_demand_weights':demand_base,'base_skill_interest_weights':supply_base,'comparisons':summary,'input_sha256':hashlib.sha256((O/'employment-input.json').read_bytes()).hexdigest()})
for sc,r in summary.items():print(sc,{k:r[k] for k in ('population','available_people','planned_slots','group_match_ceiling','unmatched_available_at_group_ceiling','unfilled_slots_at_group_ceiling')})
