from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
import csv,json,hashlib,math,collections
R=Path(__file__).parent; S=R/'source'
def read(name,delim=','):
 with (S/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=delim))
def unique(rs,k):
 x={r[k]:r for r in rs};assert len(x)==len(rs);return x
def write(name,rows):
 with (R/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def split(name,rows,n):
 for i in range(0,len(rows),n):write(f'{name}-{i//n+1:02}.tsv',rows[i:i+n])
def share(weights,total):
 assert all(x>=0 for x in weights.values()) and sum(weights.values())>0
 q={k:F(v)*total/sum(weights.values()) for k,v in weights.items()}
 b={k:int(v) for k,v in q.items()}
 left=total-sum(b.values())
 for k in sorted(q,key=lambda k:(-(q[k]-b[k]),k))[:left]:b[k]+=1
 assert sum(b.values())==total
 return b
C=unique(read('conditions.csv'),'country_id');W=unique(read('w104pop.csv'),'raw_id');P=unique(read('prior/country.csv'),'country_id');A=unique(read('prior/content-country.csv'),'country_id');SOC=unique(read('prior/social.csv'),'country_id');H=unique(read('prior/hub.csv'),'hub_id')
E=unique(read('prior/expansion.csv'),'country_id');PRO=unique(read('prior/prototypes.tsv','\t'),'id');RE=read('prior/references.csv')
assert len(C)==len(P)==len(A)==len(SOC)==177 and set(C)==set(P)==set(A)==set(SOC)
assert len(W)==len(E)==172 and len(H)==397
new=set(C)-set(W);assert new=={f'P{i}' for i in range(143,148)}
nx=json.loads((S/'w107countries.json').read_text());bycode={x['reference']:x for x in nx}
assert len(bycode)==5
refs={k:F(x['benchmark_proxy_population_raw']) for k,x in W.items() if x['benchmark_proxy_population_raw']}
fallback={k:int(W[k]['baseline_population']) for k in W if k not in refs}
assert len(refs)==165 and len(fallback)==7 and sum(fallback.values())==2621320
assert round(sum(refs.values()))==8075800222
for k in new:
 refs[k]=F(bycode[P[k]['reference_codes']]['world_bank_2024_population'])
assert len(refs)==170 and round(sum(refs.values()))==8075800222+29597844
# Historical W104 reference-only fallback policy preserved in reference pool, not a population approval.
refbase=share(refs,500_000_000-sum(fallback.values()))|fallback
ref75=share(refbase,375_000_000)
BASE={k:int(x['migration_candidate_total']) for k,x in C.items()}
BU={k:int(x['migration_candidate_urban']) for k,x in C.items()}
BR={k:int(x['migration_candidate_rural']) for k,x in C.items()}
assert sum(BASE.values())==500000000 and sum(BU.values())==350000000 and sum(BR.values())==150000000
assert all(BASE[k]==BU[k]+BR[k] and BASE[k]==int(P[k]['migration_candidate_total']) for k in C)
nat6=share({k:int(x['Hstrict_screen6_cells']) for k,x in C.items()},125_000_000)
nat2=share({k:int(x['Hstrict_screen2_cells']) for k,x in C.items()},125_000_000)
nat12=share({k:int(x['Hstrict_screen12_cells']) for k,x in C.items()},125_000_000)
assert all(x>0 for x in nat6.values())
def urban(total):
 odds={k:BU[k]/BR[k] for k in C}
 lo,hi=0.,1.
 def v(t):return sum(total[k]*(odds[k]*t)/(1+odds[k]*t) for k in C)
 while v(hi)<350_000_000:hi*=2
 for _ in range(100):
  mid=(lo+hi)/2
  if v(mid)<350_000_000:lo=mid
  else:hi=mid
 t=(lo+hi)/2; raw={k:total[k]*(odds[k]*t)/(1+odds[k]*t) for k in C};b={k:math.floor(x) for k,x in raw.items()}
 left=350_000_000-sum(b.values());assert 0<=left<len(C)
 for k in sorted(raw,key=lambda k:(-(raw[k]-b[k]),k))[:left]:b[k]+=1
 assert sum(b.values())==350_000_000 and all(0<=b[k]<=total[k] for k in C)
 return b,t
N={'P0_W130_retained':(BASE,BU,None)}
for label,na in [('P1_screen6',nat6),('P2_screen2',nat2),('P3_screen12',nat12)]:
 t={k:ref75[k]+na[k] for k in C};assert sum(t.values())==500000000
 u,m=urban(t);N[label]=(t,u,m)
def fmt(v):return round(v,5)
hubs=collections.defaultdict(list)
for k,x in H.items():assert x['country_id'] in C;hubs[x['country_id']].append(x)
assert all(len(hubs[k])==int(x['W130_candidate_hubs']) for k,x in C.items())
links=collections.defaultdict(list)
for x in RE:links[x['country_id']].append(x)
rows=[];sens=[];city=[];priority=[]
p1=N['P1_screen6'][0];u1=N['P1_screen6'][1]
for k,x in C.items():
 b=P[k];a=A[k];u=SOC[k];assert x['livs_name']==b['name_ja_candidate']==a['LIVS_country']==u['livs_name']
 assert int(x['total_design_land_cells'])==int(b['w108_land_cells_candidate'])
 assert int(x['stable_grid_index'])==int(b['stable_grid_index'])
 assert not x['actual_population'] and not x['actual_capacity'] and not x['actual_water_supply'] and not x['actual_road_capacity']
 ucount=u1[k];tcount=p1[k];rural=tcount-ucount
 area=float(x['screened_land_km2']);required=(ucount*120+rural*250)/1e6
 cap10=area*.10; highreq=(ucount*60+rural*180)/1e6
 h=len(hubs[k]);coast=int(x['Hstrict_coastal_cells']);wf=[]
 if required>cap10:wf.append('住宅用地10%比較超過')
 if required>area*.6:wf.append('住宅用地60%比較も超過')
 if h==0:wf.append('既存拠点なし')
 if coast==0:wf.append('国内候補海岸なし（貿易不可とは限らない）')
 if k in fallback:wf.append('独立人口参考欠落')
 if max(N[y][0][k] for y in N)/min(N[y][0][k] for y in N)>=2:wf.append('配分感度2倍以上')
 if h and ucount/h>1_000_000:wf.append('既存1拠点平均100万人超の診断')
 if k in new:wf.append('新5国:供給・社会・都市原本未確定')
 if required>cap10:priority.append(dict(country_id=k,name=b['name_ja_candidate'],P1_population=tcount,P1_urban=ucount,P1_rural=rural,screened_km2=area,required_housing_km2=fmt(required),screened_fraction_pct=fmt(required/area*100),compact_fraction_pct=fmt(highreq/area*100),comparison='数学上の用地仮定。実収容判定なし'))
 rows.append(dict(country_id=k,name_candidate=b['name_ja_candidate'],continent_old=E.get(k,{}).get('continent_source','') or '未確定',grid_version='W108',grid_index=x['stable_grid_index'],earth_geography_reference=x['real_model'] or '不足:独自地理の根拠',design_land_km2=x['design_land_km2'],Hstrict_median_height_m=x['Hstrict_median_height_m'],Hstrict_p95_height_m=x['Hstrict_p95_height_m'],screen6_cells=x['Hstrict_screen6_cells'],screen2_cells=x['Hstrict_screen2_cells'],screen6_km2=x['screened_land_km2'],coastal_cells=coast,existing_hubs=h,old_major_city_name=a['major_city_candidate'],old_government_seat_name=a['government_seat_candidate'],new_capital_name=b['capital_candidate'],city_names_status='名称候補/位置・役割未確定',W130_population=BASE[k],P1_reference75=ref75[k],P1_screen6_proxy25=nat6[k],P1_total=tcount,P1_urban=ucount,P1_rural=rural,P1_housing_fraction_pct=fmt(required/area*100),P1_water_L_14d=(ucount*120+rural*80)*14,P1_power_Wh_14d=(ucount*3500+rural*2000)*14,P1_meal_eq_14d=tcount*42,P1_ride_eq_14d=ucount*10+rural*3,history_candidate=W.get(k,{}).get('W69_history_candidate','') or PRO.get(k,{}).get('history_context','') or '未確定',economy_candidate=W.get(k,{}).get('W69_economy_direction_candidate','') or PRO.get(k,{}).get('economic_direction','') or '未確定',flags=';'.join(wf) or '個別成立未確認',actual_population='',actual_supply='',actual_city_capacity='',formal_country='未採用'))
 for label,(t,ur,_) in N.items():
  pop=t[k];urbanp=ur[k];rp=pop-urbanp
  req=(urbanp*120+rp*250)/1e6;hi=(urbanp*60+rp*180)/1e6
  sens.append(dict(country_id=k,scenario=label,total=pop,urban=urbanp,rural=rp,urban_pct=fmt(100*urbanp/pop),delta_vs_W130=pop-BASE[k],area_screen6_km2=area,housing_need_pct=fmt(req/area*100),compact_need_pct=fmt(hi/area*100),house_10pct_math='不足' if req>area*.1 else '面積算術内',compact_10pct_math='不足' if hi>area*.1 else '面積算術内',status='診断比較のみ・実容量なし'))
 city.append(dict(country_id=k,name_candidate=b['name_ja_candidate'],existing_hubs=h,major_role_name=a['major_city_candidate'],administrative_role_name=a['government_seat_candidate'] or b['capital_candidate'],P1_urban=ucount,P1_rural=rural,old_hub_avg_P1_urban=fmt(ucount/h) if h else '',urban_equivalent_250k=math.ceil(ucount/250000),urban_equivalent_500k=math.ceil(ucount/500000),urban_equivalent_1000k=math.ceil(ucount/1000000),reference_role_count=len(links[k]),role_notes='首都/商業/工業/交通/観光・町村は分離。比較単位は都市数/容量ではない。',unassigned_city_capacity='unknown',state='既存の都市ID維持・具体役割/新拠点位置/実人口は未採用'))
split('country-setting',rows,40);split('population-sensitivity',sens,100);split('city-workload',city,60)
priority.sort(key=lambda x:-float(x['screened_fraction_pct']));write('housing-priority.tsv',priority)
hubrows=[]
for k,hs in hubs.items():
 if not hs:continue
 for x in hs:
  evidence=[z['reference_role']+':'+z['model'] for z in links[k] if z['target_id']==x['hub_id']]
  hubrows.append(dict(hub_id=x['hub_id'],country_id=k,longitude=x['longitude'],latitude=x['latitude'],legacy_assigned_candidate=x['W105_assigned_urban_candidate'],network_status=x['W120_network_status'],reference_role=';'.join(evidence),role_status='既存IDと位置候補保持、役割と実市街・新人口は未配分',actual_population='',actual_capacity=''))
split('hub-role-source',hubrows,80)
assert len(rows)==len(city)==177 and len(sens)==708 and len(hubrows)==397
summary={'country_count':177,'old_hubs':397,'fallback_reference_ids':sorted(fallback),'world_total':500000000,'target_urban':350000000,'target_rural':150000000,'actual_country_population_accepted':0,'scenarios':{},'source_blob_matches':len(json.loads((R/'source-index.json').read_text())),'new_product_tests':0}
for label,(t,ur,m) in N.items():
 ss=[x for x in sens if x['scenario']==label];assert sum(t.values())==500000000 and sum(ur.values())==350000000
 summary['scenarios'][label]={'population':sum(t.values()),'urban':sum(ur.values()),'rural':sum(t[k]-ur[k] for k in t),'odds_multiplier':m,'housing_10pct_shortfall_country_count':sum(x['house_10pct_math']=='不足' for x in ss),'compact_10pct_shortfall_country_count':sum(x['compact_10pct_math']=='不足' for x in ss),'water_L_14d':sum((ur[k]*120+(t[k]-ur[k])*80)*14 for k in C),'power_Wh_14d':sum((ur[k]*3500+(t[k]-ur[k])*2000)*14 for k in C)}
summary['population_sensitivity_2x_or_more']=sum(max(N[y][0][k] for y in N)/min(N[y][0][k] for y in N)>=2 for k in C)
summary['P1_hub_avg_over_1m']=sum(len(hubs[k])>0 and u1[k]/len(hubs[k])>1e6 for k in C)
summary['P1_workload_equivalent']={f'{n}':sum(math.ceil(u1[k]/n) for k in C) for n in (250000,500000,1000000)}
summary['new_five']={k:{label:{'total':t[k],'urban':u[k],'rural':t[k]-u[k]} for label,(t,u,_) in N.items()} for k in sorted(new)}
summary['P1_delta_top']=[dict(country_id=k,name=P[k]['name_ja_candidate'],before=BASE[k],after=p1[k],delta=p1[k]-BASE[k]) for k in sorted(C,key=lambda k:-abs(p1[k]-BASE[k]))[:8]]
for x in json.loads((R/'source-index.json').read_text()):assert hashlib.sha256((R/x['file']).read_bytes()).hexdigest()==x['sha256']
for x in json.loads((R/'prior-manifest.json').read_text()):assert hashlib.sha256((R/x['file']).read_bytes()).hexdigest()==x['sha256']
(R/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
