from pathlib import Path
import csv,json,collections as C,hashlib
from fractions import Fraction as F
P=Path(__file__).resolve().parent; B=P.parent
sources={}
def read(p):
 b=(B/p).read_bytes();sources[p]=hashlib.sha256(b).hexdigest();return b.decode('utf-8-sig')
def t(p):return list(csv.DictReader(read(p).splitlines(),delimiter='\t'))
def idx(r,k='country_id'):
 d={x[k]:x for x in r};assert len(d)==len(r);return d
def write(p,r):
 with (P/p).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
S=json.loads((P/'profiles.json').read_text())
G=idx(t('livs-institution-integration-r01/177-country-institution-ledger.tsv'))
CUR=idx(t('livs-institution-integration-r01/177-currency-ledger-corrected.tsv'))
GEO=idx(t('livs-history-society-r05/geo-177-crosswalk.tsv'))
CON=idx(list(csv.DictReader(read('livs-pre2-world-reference-r01/source/country.csv').splitlines())))
rules=json.loads(read('livs-institution-integration-r01/rules.json'))
OLD=idx(t('livs-history-society-r01/source/fiscal.tsv'))
time=json.loads(read('livs-time-adopted-r01/standard.json'))
assert (time['year_days'],time['months_per_year'],time['real_minutes_per_world_day'],time['age_rate_world_year_per_calendar_year'])==(365,12,185,1)
assert len(G)==len(CUR)==len(GEO)==len(CON)==177 and set(G)==set(CUR)==set(GEO)==set(CON)
assert sum(int(x['population_P0']) for x in G.values())==500_000_000
assert sum(int(x['urban_P0']) for x in G.values())==350_000_000
assert all(x['currency_id']==CUR[c]['currency_id'] and x['currency_code']==CUR[c]['code'] for c,x in G.items())
assert all(x['actual_legal_adoption']=='False' for x in G.values())
M=240000;A=M*12
def amount(m,bp):return (m*bp)//10000
def split(m,bp):return (m*bp)//10000,m-(m*bp)//10000
def income_tax(gross,rates,med=M,children=0,credit_bp=0):
 assert gross>=0 and 0<=children<=2
 a=med*12; thresholds=[0,a//2,a*5//4,a*5//2,a*5,10**30]
 tax=sum(amount(max(0,min(gross,hi)-lo),r) for lo,hi,r in zip(thresholds,thresholds[1:],rates))
 credit=amount(a,credit_bp)*children
 return max(0,tax-credit)
def health_eligible(h,res_days,insured_days,emergency=False):
 if emergency:return 'emergency_stabilization_separate_fund'
 if h['insured_days'] and insured_days>=h['insured_days']:return 'insured'
 if res_days>=h['residence_days']:return 'resident_public'
 return 'private_or_treaty_contract'
def health_cost(h,net,prev=0,eligible=True,med=M):
 if not eligible:return net,0
 payable=min(amount(net,h['copay']),max(0,amount(med,h['annual_cap_M_bp'])-prev))
 return payable,net-payable
def pension(p,age,res,months,last,med=M,means_ok=True):
 if age<p['retire_age'] or res<p['res_months']:return 0
 if p['contrib_months'] and months<p['contrib_months']:return amount(med,p['basic_M_bp']) if means_ok else 0
 earnings=0 if not p['full_contrib_months'] else amount(last,p['earnings_M_bp'])*min(months,p['full_contrib_months'])//p['full_contrib_months']
 return min(amount(med,p['cap_M_bp']),amount(med,p['basic_M_bp'])+earnings)
def unemp(u,kind,res,months,income,last,loss=True,search=True,elapsed=0,med=M):
 if not loss or not search or elapsed>=u['max_months']:return (0,'none')
 ins=bool(u['qual_contrib_months'] and months>=u['qual_contrib_months'])
 assist=u['income_M_bp']>0 and res>=u['res_days'] and income<=amount(med,u['income_M_bp'])
 if ins:return (min(amount(med,u['cap_M_bp']),max(amount(med,u['floor_M_bp']),amount(last,u['replacement_bp']))),'insurance')
 if assist:return (amount(med,u['floor_M_bp']),'assistance')
 return (0,'none')
def education(e,age,registered,months,income,public=True,med=M):
 if age<e['start_age'] or not registered:return ('not_eligible',0)
 if age<=e['last_compulsory_age'] and public:return ('basic',0)
 if months<1:return ('no_enrollment',0)
 fee=amount(med,e['nonbasic_fee_month_M_bp'])
 if income<=amount(med,e['aid_income_M_bp']):fee-=amount(fee,e['aid_rate'])
 return ('nonbasic_candidate',fee)
def tax_charge(net,bp):return amount(net,bp)
def roundf(v):return round(float(v),6)
profiles=[];acts=[];house=[];tests=[];stress=[]
def check(co,case,got,expect):
 tests.append(dict(country_id=co,test=case,observed=str(got),expected=str(expect),passed=got==expect))
for c,x in sorted(G.items()):
 tx=S['tax'][x['tax']];lo=S['local'][x['local']];h=S['health'][x['health']];ed=S['education'][x['education']];p=S['pension'][x['pension']];u=S['unemployment'][x['unemployment']];land=S['land'][x['land']];court=S['justice'][x['court']]
 # Numeric values selected from existing profile distinctions; no false country economic fact.
 employee=h['payroll_employee']+p['payroll_employee']+u['payroll_employee'];employer=h['payroll_employer']+p['payroll_employer']+u['payroll_employer']
 assert tx['rates']==sorted(tx['rates']) and tx['rates'][0]==0 and tx['rates'][-1]+employee<10000
 geo=GEO[c]; area=float(CON[c]['w108_area_km2_candidate']);population=int(x['population_P0']);urban=int(x['urban_P0']);density=population/area
 version='RE2301-'+c+'-DRAFT-R01'; common=dict(country_id=c,name=x['name'],version=version,effective_date_candidate='2301-01-01',prior_regime_year=x['version_year'],currency_code=x['currency_code'],currency_id=x['currency_id'],currency_minor_exponent=CUR[c]['minor_unit_exponent'],actual_effective=False)
 row={**common,'constitution':x['constitution'],'territory':x['territory'],'chambers':x['chambers'],'population_P0':population,'urban_P0':urban,'area_km2':round(area,3),'population_density_diagnostic':round(density,3),'site_status':x['site_status'],'tax_profile':x['tax'],'local_profile':x['local'],'health_profile':x['health'],'education_profile':x['education'],'pension_profile':x['pension'],'unemployment_profile':x['unemployment'],'safety_profile':x['safety'],'court_profile':x['court'],'land_profile':x['land'],'annual_income_tax_brackets_A':'0;0.5;1.25;2.5;5','marginal_rates_bp':';'.join(map(str,tx['rates'])),'VAT_bp':tx['vat'],'corporation_bp':tx['corporate'],'property_bp':tx['property'],'general_import_duty_bp':tx['tariff'],'dependent_credit_A_bp':tx['child_credit_A_bp'],'local_share_bp':lo['share_bp'],'equalization_share_of_local_bp':lo['equalization_bp'],'employee_total_bp':employee,'employer_total_bp':employer}
 for prefix,d in [('health',h),('education',ed),('pension',p),('unemployment',u),('land',land),('court',court)]:
  row.update({prefix+'_'+k:v for k,v in d.items()})
 profiles.append(row)
 def act(n,domain,legal,quant,condition,appeal,experience):
  acts.append({**common,'act_id':c+'-ACT-'+n,'domain':domain,'proposed_legal_text':legal,'numeric_rule':quant,'application_gate':condition,'review_remedy':appeal,'game_experience':experience,'source_profile':f"{x['constitution']}/{x['territory']}/{x['tax']}/{x['health']}/{x['education']}/{x['pension']}/{x['unemployment']}/{x['land']}/{x['court']}",'legal_adoption':False,'funding_verified':False})
 act('01','統治・施行',rules['governance'][x['constitution']]+' '+rules['territory'][x['territory']]+ ' 施行・公布以前の履歴は上書きしない。',f"議会 {x['chambers']}院・通常法律は各必要院の過半数候補、憲章改定は各必要院2/3候補。国政の選挙/選任見直し周期4世界年候補、有権者は18歳以上の該当国籍リヴ候補。", '権限・議事録・確定本文・施行日時、対象法域、有効版','独立した審査、公開訂正と新法版','政策立案・選挙・会議')
 act('02','個人・民事','成年・契約・身分・家族・財産の記録は個体IDと同意を基礎とする。親族や親密さを所有権とみなさない。','成年18歳、法定代理は成年前、就労開始16歳候補・就学義務年齢優先','当事者、本人意思・必要な代理権、有効契約、行為時点','取消・訂正・調停/裁判','家族・契約・相続')
 act('03','税',rules['tax'][x['tax']]+'。所得は超過累進。取引・所得の年締め、給与からの源泉は年税額と照合。',f"年所得0.5Aまで0%、以降バンド1.25A・2.5A・5A・超過の限界税率{[i/100 for i in tx['rates']]}%。給与の年末確定は月ごとの源泉との差額精算。VAT{tx['vat']/100}%・法人利益{tx['corporate']/100}%・評価資産年{tx['property']/100}%・一般関税{tx['tariff']/100}%。扶養控除は税額控除、子2人まで年Aの{tx['child_credit_A_bp']/100}%/人。",'課税居住候補は直近365日中183日以上又は恒常の生活本拠（重複する場合は適用協定/審査を要する）。国内源泉所得とは別。税込/税抜を分離、税率は税抜額に適用。法人は許容費用控除後利益、資産は年初の検証済み評価、一般関税は通関評価額。資源収益は確認契約のみ、未確認0。','異議・訂正・過納還付','給与・店・起業・輸入')
 act('04','財政・地方',rules['local'][x['local']]+'。共通税元帳から地方分を移転、国全体で二重計上しない。',f"一般税収の{lo['share_bp']/100}%を地方枠、そのうち{lo['equalization_bp']/100}%を調整枠。用途別財源・社会保険を混ぜない。",'議会予算・実収入・残額・地方配分・監査。国際拠出は別承認。','会計監査・次年度改定','公共サービス配分・街の整備')
 act('05','医療',rules['health'][x['health']]+'。傷病時の医師技能は回復速度へ作用し、詳細治療・リハビリ強制なし。',f"本人/雇用主{h['payroll_employee']/100}/{h['payroll_employer']/100}%。通常対象は居住{h['residence_days']}日"+(f"又は加入{h['insured_days']}日" if h['insured_days'] else '')+f"、自己負担{h['copay']/100}%、対象年上限{h['annual_cap_M_bp']/10000}M。救急安定化は別枠。",'資格・予約・設備・医師・予算。未資格は私費又は有効協定。','資格訂正・請求異議・別医療機関','受診・回復・復職')
 act('06','教育',rules['education'][x['education']]+'。公費基礎教育は授業料0、選択私学・上級課程は別契約。',f"{ed['start_age']}～{ed['last_compulsory_age']}歳の基礎公教育。公的上級課程月額上限{ed['nonbasic_fee_month_M_bp']/10000}M、世帯判定所得/月≦{ed['aid_income_M_bp']/10000}Mなら費用の{ed['aid_rate']/100}%助成候補。職業訓練助成上限{ed['training_month_M_bp']/10000}M/月。",'在籍・年齢・定員・学期・実施設。時間は一律世界時計、授業の強制ミニゲームなし。','不受理理由・転学・再入学','入学・学業・資格')
 act('07','年金',rules['pension'][x['pension']]+'。拠出記録・居住・年齢を個別に判定、他国加入は協定なしに加算しない。',f"{p['retire_age']}歳・居住{p['res_months']}月、最低拠出{p['contrib_months']}月。基礎{p['basic_M_bp']/10000}M/月、拠出比例係数{p['earnings_M_bp']/10000}、上限{p['cap_M_bp']/10000}M/月。本人/雇用主{p['payroll_employee']/100}/{p['payroll_employer']/100}%。",'対象資格・指定期間の拠出・平均参照賃金・実財源。積立資産は別元帳。','記録訂正・資格審査・未払い返済','退職・社会保障')
 act('08','失業・就業',rules['unemployment'][x['unemployment']]+'。失職記録と求職/訓練選択を判定、保険と所得審査を重複支給しない。',f"加入{u['qual_contrib_months']}月/直近12月、居住{u['res_days']}日・所得上限{u['income_M_bp']/10000}M（0は審査枠なし）。置換率{u['replacement_bp']/100}%、下限{u['floor_M_bp']/10000}M・上限{u['cap_M_bp']/10000}M、最長{u['max_months']}月。本人/雇用主{u['payroll_employee']/100}/{u['payroll_employer']/100}%。",'非自発的失職・現在無職・求職/訓練記録、資金。任意離職は個別審査候補。','再審査・記録訂正・再加入','キャリア・再就職')
 act('09','雇用・会社','雇用・独立事業・創業・承継を区別。就労契約に賃金・勤務時間・権限・雇用主を記録。法人と個人財産は分離。','成人基準週40世界時間、上限48時間候補、有給年15世界日候補、時間外割増25%、最低月額0.45M候補。自律勤務/学習・委任で、プレイヤーを現実時間の待機に拘束しない。','年齢・職務資格・雇用許可・本人同意・能力/設備と勤務枠。雇用主社会負担は給与と別。','賃金異議・退職・雇用紛争','仕事・経営・独立')
 act('10','土地・建築',rules['land'][x['land']]+'。区画ID・所有、利用権・許可・用途・施工状態を分離。',f"移転登録料{land['transfer_fee_bp']/100}%。賃貸/使用期間{land['lease_min_months']}〜{land['lease_max_months']}月候補。",'当事者所有/委任・必要な公有/共同管理承認・地形・水・敷地容量。','登記訂正・紛争解決・補償','購入・住宅・事業・工事')
 act('11','司法・治安',rules['safety'][x['safety']]+'。'+rules['court'][x['court']]+'。観測と事実を分け、独立審査と異議を経る。ゲーム内罰は永久プレイ不能にしない。',f"民事提訴費{court['civil_fee_M_bp']/10000}M、法律扶助の所得上限{court['legal_aid_income_M_bp']/10000}M/月、民事上訴{court['civil_appeal_days']}世界日候補。",'具体事件・管轄・証拠・法版・裁判官。処罰/補償は権限と決定記録。','異議・上訴・賠償・更生復帰','警察・裁判・法職・被害回復')
 act('12','越境・移住','国籍と移住資格・就労認可・輸入通関を区別。通貨共通・地域招待・接触面は越境資格を生まない。','短期訪問90世界日候補、居住資格申請の事務料0.05M、旅客/貨物の許可は別。','有効許可・本人/貨物記録・交通容量。条約の同一本文批准・発効を別確認。','異議・更新・資格再申請','旅行・移住・貿易')
 act('13','消費・金融・保険','契約・請求・現金・預金・保険・補償を別元帳にする。通貨発行権限を限定し、負の残高や資産複製を認めない。','未引渡しの取消・返金請求30世界日候補、契約の補償・免責は個別設定。','価格・在庫・支払可能額・契約・通貨適格。未成立の共通通貨を発行しない。','返金・補償請求・民事手続','買物・銀行・保険')
 act('14','公共サービス・履行','省庁・地方・施設の役割を分離。地理・経路・供給・業務枠が実際に成立する範囲のみ提供。','年365日、月12、7日週、1世界日185現実分。申請は非同期処理、個人の時刻飛ばしなし。主要窓口は即時受付、処理目標は簡易2世界日・複雑14世界日候補、物理処理完了/権限/予算が前提。','供給・予算・設備・職員・交通。8地点は未成立を保持。','受付状況・代替施設・再予約','公共施設・交通・災害・救援')
 # Three income levels plus dependent case; VAT is calculated on net basket, not double-counted.
 for scenario,wage,children,net_basket in [('low',M//2,0,M//4),('median',M,0,M//3),('high',3*M,0,M),('family_one_wage',M,2,M//2)]:
  annual_tax=income_tax(wage*12,tx['rates'],children=children,credit_bp=tx['child_credit_A_bp'])
  monthly_tax=annual_tax//12; employee_q=amount(wage,employee);employer_q=amount(wage,employer);vat=tax_charge(net_basket,tx['vat'])
  house.append(dict(country_id=c,name=x['name'],scenario=scenario,numeric_unit='illustration_Lyn_equivalent_not_actual_currency',monthly_gross=wage,children=children,annual_income_tax=annual_tax,monthly_income_tax_example=monthly_tax,employee_social=employee_q,employer_social=employer_q,net_wage=wage-monthly_tax-employee_q,pretax_consumption_basket=net_basket,VAT=vat,after_basket=wage-monthly_tax-employee_q-net_basket-vat,monthly_employee_and_consumption_burden=monthly_tax+employee_q+vat,health_bill_net=48000,health_eligible_copay=health_cost(h,48000)[0],health_annual_cap=amount(M,h['annual_cap_M_bp']),pension_full_month=pension(p,p['retire_age'],p['res_months'],max(p['full_contrib_months'],p['contrib_months']),M),unemp_month=unemp(u,x['unemployment'],max(u['res_days'],90),max(u['qual_contrib_months'],6),0,M)[0],nonbasic_school_fee_month=education(ed,18,True,1,M)[1],eligible_aided_school_fee_month=education(ed,18,True,1,0)[1],actual_currency_amount=False))
 # Independent boundary tests, not engine tests.
 check(c,'income_exempt_limit',income_tax(A//2,tx['rates']),0)
 check(c,'income_first_unit_rounding',income_tax(A//2+10000,tx['rates']),tx['rates'][1])
 check(c,'income_marginal_band2',income_tax(A*5//4+10000,tx['rates'])-income_tax(A*5//4,tx['rates']),tx['rates'][2])
 check(c,'income_marginal_band3',income_tax(A*5//2+10000,tx['rates'])-income_tax(A*5//2,tx['rates']),tx['rates'][3])
 check(c,'income_marginal_band4',income_tax(A*5+10000,tx['rates'])-income_tax(A*5,tx['rates']),tx['rates'][4])
 check(c,'income_credit_nonnegative',income_tax(A//2,tx['rates'],children=2,credit_bp=tx['child_credit_A_bp']),0)
 check(c,'payroll_split',amount(M,employee)+amount(M,employer),sum(amount(M,v) for v in [h['payroll_employee'],h['payroll_employer'],p['payroll_employee'],p['payroll_employer'],u['payroll_employee'],u['payroll_employer']]))
 check(c,'tax_split_conservation',sum(split(1234567,lo['share_bp'])),1234567)
 check(c,'medical_residency_below',health_eligible(h,h['residence_days']-1,0),'private_or_treaty_contract')
 check(c,'medical_residency_at',health_eligible(h,h['residence_days'],0),'resident_public')
 if h['insured_days']:check(c,'medical_insurance_at',health_eligible(h,0,h['insured_days']),'insured')
 check(c,'medical_emergency',health_eligible(h,0,0,True),'emergency_stabilization_separate_fund')
 cap=amount(M,h['annual_cap_M_bp']);check(c,'medical_cap_crossing',health_cost(h,48000,cap-1),(1,47999))
 check(c,'medical_cap_reached',health_cost(h,48000,cap),(0,48000))
 check(c,'medical_noneligible',health_cost(h,48000,0,False),(48000,0))
 check(c,'school_before_age',education(ed,ed['start_age']-1,True,1,0),('not_eligible',0))
 check(c,'school_entry_age',education(ed,ed['start_age'],True,1,0),('basic',0))
 check(c,'school_last_age',education(ed,ed['last_compulsory_age'],True,1,0),('basic',0))
 check(c,'school_above_income_threshold',education(ed,18,True,1,amount(M,ed['aid_income_M_bp'])+1)[1],amount(M,ed['nonbasic_fee_month_M_bp']))
 check(c,'school_at_income_threshold',education(ed,18,True,1,amount(M,ed['aid_income_M_bp']))[1],amount(M,ed['nonbasic_fee_month_M_bp'])-amount(amount(M,ed['nonbasic_fee_month_M_bp']),ed['aid_rate']))
 check(c,'pension_below_age',pension(p,p['retire_age']-1,p['res_months'],p['full_contrib_months'],M),0)
 check(c,'pension_below_res',pension(p,p['retire_age'],p['res_months']-1,p['full_contrib_months'],M),0)
 if p['contrib_months']:
  check(c,'pension_insufficient_contributions_no_means',pension(p,p['retire_age'],p['res_months'],p['contrib_months']-1,M,means_ok=False),0)
  check(c,'pension_guarantee_means',pension(p,p['retire_age'],p['res_months'],p['contrib_months']-1,M),amount(M,p['basic_M_bp']))
 check(c,'pension_retirement_full',pension(p,p['retire_age'],p['res_months'],p['full_contrib_months'],M),min(amount(M,p['cap_M_bp']),amount(M,p['basic_M_bp']+p['earnings_M_bp'])))
 check(c,'unemp_not_lost_job',unemp(u,x['unemployment'],100,12,0,M,loss=False),(0,'none'))
 check(c,'unemp_elapsed_limit',unemp(u,x['unemployment'],100,12,0,M,elapsed=u['max_months']),(0,'none'))
 if u['qual_contrib_months']:
  check(c,'unemp_insurance_precedes_assistance',unemp(u,x['unemployment'],100,u['qual_contrib_months'],0,M)[1],'insurance')
 if u['income_M_bp']:
  check(c,'unemp_assistance_at_threshold',unemp(u,x['unemployment'],u['res_days'],0,amount(M,u['income_M_bp']),M)[1],'assistance')
  check(c,'unemp_assistance_beyond_threshold',unemp(u,x['unemployment'],u['res_days'],0,amount(M,u['income_M_bp'])+1,M)[1],'none')
 # Fiscal stress simulation normalized to M, per inhabitant. Scenario drivers not estimations.
 for name,work,elder,child,unemp_share,netcons,profit,property_base,import_base,health_cost_mult in [
 ('LOW',F(40,100),F(19,100),F(22,100),F(8,100),F(35,100),F(7,100),F(15),F(5,100),F(130,100)),
 ('BASE',F(49,100),F(15,100),F(20,100),F(4,100),F(45,100),F(10,100),F(18),F(7,100),F(1)),
 ('HIGH',F(55,100),F(12,100),F(18,100),F(2,100),F(50,100),F(13,100),F(22),F(9,100),F(85,100))]:
  # wage distribution (25% 0.5M, 55% 1M, 20% 3M), all workers, no dependent credit in aggregate base.
  wage_mean=F(25,100)*F(1,2)+F(55,100)+F(20,100)*3
  payroll_base=work*wage_mean*12
  pit=work*sum(w*F(income_tax(int(mult*M*12),tx['rates']),M) for w,mult in [(F(25,100),F(1,2)),(F(55,100),F(1)),(F(20,100),F(3))])
  vat=netcons*12*F(tx['vat'],10000);corp=profit*12*F(tx['corporate'],10000);prop=property_base*F(tx['property'],10000);duty=import_base*12*F(tx['tariff'],10000)
  general=pit+vat+corp+prop+duty;local=general*F(lo['share_bp'],10000);equal=local*F(lo['equalization_bp'],10000)
  health_revenue=payroll_base*F(h['payroll_employee']+h['payroll_employer'],10000)
  pension_revenue=payroll_base*F(p['payroll_employee']+p['payroll_employer'],10000)
  unemp_revenue=payroll_base*F(u['payroll_employee']+u['payroll_employer'],10000)
  # Per capita annual care demand: four outpatient encounters, 0.1 inpatient episodes at 1.2M, prevention/admin 0.05M. All hypothetical.
  care_gross=(F(h['charge_M_bp'],10000)*4+F(17,100))*health_cost_mult
  # Cap matters at the individual level, a stylized equal-cost scenario caps household share.
  care_own=min(care_gross*F(h['copay'],10000),F(h['annual_cap_M_bp'],10000));care_public=care_gross-care_own
  education_cost=child*(F(105,100)/18+F(8,10)/30+F(75,1000)+F(4,100))*12 # teacher, other staff, materials, facility; hypothetical, not actual school budget
  retire=elder*F(p['basic_M_bp']+p['earnings_M_bp'],10000)*12
  unemployed=unemp_share*F(u['floor_M_bp']+u['cap_M_bp'],20000)*u['max_months'] # one incident/year
  # mandatory pay not actual funding; earmarked surplus unavailable for other purposes.
  h_gap=max(F(0),care_public-health_revenue);p_gap=max(F(0),retire-pension_revenue);u_gap=max(F(0),unemployed-unemp_revenue)
  other=F(1,2) # emergency/justice/roads/admin, hypothetical limited service bundle, not total extensive infrastructure/defense
  country_general_need=h_gap+p_gap+u_gap+education_cost+other
  gap=general-country_general_need
  stress.append(dict(country_id=c,scenario=name,unit='M_per_capita_world_year',population_P0=population,working_share=roundf(work),elder_share=roundf(elder),school_share=roundf(child),unemployment_incidence=roundf(unemp_share),general_revenue=roundf(general),local_share=roundf(local),equalization_subset=roundf(equal),health_earmarked=roundf(health_revenue),pension_earmarked=roundf(pension_revenue),unemployment_earmarked=roundf(unemp_revenue),health_cost_public=roundf(care_public),pension_cost=roundf(retire),education_cost=roundf(education_cost),unemployment_cost=roundf(unemployed),other_cost=roundf(other),general_transfer_health=roundf(h_gap),general_transfer_pension=roundf(p_gap),general_transfer_unemp=roundf(u_gap),general_need=roundf(country_general_need),general_surplus_or_deficit=roundf(gap),normalized_country_balance_M=roundf(gap*population),resource_royalty=0,scenario_balance_nonnegative=gap>=0,actual_funding_verified=False))
  assert general==local+(general-local) and equal<=local
write('177-country-policy-numeric-drafts.tsv',profiles)
write('2478-country-legislation-drafts.tsv',acts)
write('708-household-comparisons.tsv',house)
write('531-fiscal-stress-scenarios.tsv',stress)
write('policy-boundary-checks.tsv',tests)
# Bounded baseline budget response candidates (not automatically applied or accepted).
# Additional PIT on only taxable bands above 1.25A; shared currency does not constrain national rates.
adjust=[]
priority={'C':['vat','corp','pit','property'],'D':['pit','property','corp','vat'],'L':['property','pit','corp','vat'],'M':['pit','vat','corp','property'],'R':['corp','pit','vat','property'],'T':['corp','vat','pit','property']}
baseline={x['country_id']:x for x in stress if x['scenario']=='BASE'}
# Annual normalized per capita tax base from BASE assumptions, not a country observation.
bases={'vat':F(45,100)*12,'corp':F(10,100)*12,'property':F(18),'pit':F(49,100)*F(20,100)*F(7,4)*12}
limits={'vat':300,'corp':200,'property':40,'pit':400}
steps={'vat':25,'corp':25,'property':5,'pit':25}
for c,x in sorted(G.items()):
 b=baseline[c];delta={k:0 for k in bases};gap=max(F(0),-F(str(b['general_surplus_or_deficit'])))
 orig=gap
 for k in priority[x['tax']]:
  while gap>0 and delta[k]<limits[k]:
   q=steps[k];delta[k]+=q;gap=max(F(0),gap-bases[k]*F(q,10000))
  if gap==0:break
 extra=sum(bases[k]*F(delta[k],10000) for k in bases)
 remaining=max(F(0),orig-extra)
 tx=S['tax'][x['tax']]
 status='no_change_needed' if orig==0 else 'bounded_scenario_covers' if remaining==0 else 'unresolved_even_at_bounded_rates'
 adjust.append(dict(country_id=c,name=x['name'],tax_profile=x['tax'],baseline_gap_M_per_person=roundf(orig),VAT_increase_bp=delta['vat'],corp_increase_bp=delta['corp'],property_increase_bp=delta['property'],top3_income_increase_bp=delta['pit'],candidate_VAT_bp=tx['vat']+delta['vat'],candidate_corporate_bp=tx['corporate']+delta['corp'],candidate_property_bp=tx['property']+delta['property'],candidate_marginal_rates_bp=';'.join(str(r+(delta['pit'] if i>=2 else 0)) for i,r in enumerate(tx['rates'])),incremental_revenue_M_per_person=roundf(extra),remaining_gap_M_per_person=roundf(remaining),status=status,actual_rates_changed=False,actual_funding_verified=False))
 assert all(0<=delta[k]<=limits[k] for k in delta)
 assert (status=='bounded_scenario_covers')==(orig>0 and extra>=orig)
write('177-bounded-funding-adjustment-candidates.tsv',adjust)
assert len(profiles)==177 and len(acts)==177*14 and len(house)==177*4 and len(stress)==177*3
assert all(x['passed'] for x in tests)
summary={'countries':len(profiles),'acts':len(acts),'household_fixtures':len(house),'fiscal_scenarios':len(stress),'numeric_profile_combinations':len(set(tuple(G[c][k] for k in ['tax','local','health','education','pension','unemployment','land','court']) for c in G)),'synthetic_tests':len(tests),'synthetic_pass':sum(x['passed'] for x in tests),'scenario_balances':{n:{'nonnegative':sum(x['scenario']==n and x['scenario_balance_nonnegative'] for x in stress),'deficit':sum(x['scenario']==n and not x['scenario_balance_nonnegative'] for x in stress)} for n in ['LOW','BASE','HIGH']},'budget_adjustment_candidates':dict(C.Counter(x['status'] for x in adjust)),'currency_issuance_actual':False,'actual_law_adopted':0,'actual_funding_verified':0,'actual_wage_or_fx_verified':0,'production_authorization':False}
(P/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(P/'source-hashes.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
