import json, pathlib, hashlib
base=pathlib.Path('/tmp/livs-w101-integration/country-source/docs/design')
here=pathlib.Path(__file__).parent
refs=json.loads((here/'references-input.json').read_text())
bp=base/'world-brands-r01/organization-candidates.json'
raw=bp.read_bytes()
allb={x['id']:x for x in json.loads(raw) if x['country_id'] in ('N08','N06')}
assert len(allb)==30
for x in refs['brands']:
 b=allb[x['id']]
 x['country_id']=b['country_id']
 x['livs_org_ja']=b['org_ja'];x['livs_brand_id']=b['brand_id'];x['livs_candidate_product']=b['product_example'];x['livs_candidate_hub']=b['city_id']
refs['source_provenance']={'world78_country_orgs':{'path':'docs/design/world-brands-r01/organization-candidates.json','pin':'72b30f8fbf833685b3a2dd630f00b53fa539b0ac','git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()},'prior_motifs':'W69 / W102 country profile references only; specific named analogues introduced in W102/W103 as proposals'}
s=json.dumps(refs,ensure_ascii=False,indent=2)+'\n';(here/'references.json').write_text(s)
def extra(r):return ' ／ '.join(f"[{a['name']}]({a['url']})（{a['reason']}）" for a in r.get('additional_reference',[]))
def refcell(r):return f"[{r['reference']}]({r['url']})"+('；追加：'+extra(r) if extra(r) else '')
lines=['# WORLD103 ミナシロ＋シュンレイ 実世界参照候補・根拠台帳','',
'**設計資料のみ。正式採用、画像の取得・使用、造形・ゲーム実装は未実施。** W69の日本列島・東アジア大陸という旧モチーフを維持。固有の企業/施設名は新しい機能比較対象で、以前からのモデルと断定しない。公的機関・提供元の公開ページを検索で照合し、出典URLと比較項目を保存。資料の記載や視覚を参照しても既存の製品外観、商標、図版、プラン、都市の形・史実は複製しない。正確な寸法/価格/容量/技術仕様の実測・照合は別工程。','',
'## 1 国・全10都市拠点と施設・地域生活','',
'各都市の比較は**設計方向を具体化するための資料**。施設の数・場所・名前は候補。実在施設として登録しない。','']
for c in ('N08','N06'):
 lines += [f"### {c} "+{'N08':'ミナシロ','N06':'シュンレイ'}[c],'','|設計対象|提供元の参照ページ|確認できる資料種別|次の比較項目|LIVS独自設計・検査|','|---|---|---|---|---|']
 for r in refs['places']:
  if r['country_id']!=c:continue
  lines.append('|'+ '|'.join([r['id'],refcell(r),r['evidence'],r['compare'],r['design']])+'|')
 lines+=['']
lines+=['## 2 既存組織・ブランド全30件（N08 26件 / N06 4件）','', '既存W78候補ID/製品例は保持。参考の現実製品・サービスは「機能・構造の調査入口」であり、LIVSの製品定義を固定したり、現実企業と同等の機能を保証したりしない。','']
for c in ('N08','N06'):
 lines += [f"### {c}",'','|W78 ID／LIVS候補|製品・サービス比較資料|確認できる資料種別|比較すべき構造・機能|独自性とゲーム内の合格方向|','|---|---|---|---|---|']
 for r in refs['brands']:
  if r['country_id']!=c:continue
  lines.append('|'+ '|'.join([r['id']+' '+r['livs_org_ja']+' （'+r['livs_candidate_product']+'）',refcell(r),r['evidence'],r['compare'],r['design']])+'|')
 lines+=['']
lines+=['## 3 検証手順と未決','']+['- '+x for x in refs['review_workflow']]+['','未決：']+['- '+x for x in refs['open_gaps']]+['']
(here/'README.md').write_text('\n'.join(lines)+'\n')
ids=[r['id'] for r in refs['brands']]
places=[r['id'] for r in refs['places']]
urls=[u for r in refs['places']+refs['brands'] for u in [r['url']]+[a['url'] for a in r.get('additional_reference',[])]]
checks={'brand_exact_id_set':set(ids)==set(allb),'brand_ids_unique':len(ids)==len(set(ids))==30,'n08_brand_count':sum(r['country_id']=='N08' for r in refs['brands'])==26,'n06_brand_count':sum(r['country_id']=='N06' for r in refs['brands'])==4,'all_10_hubs':all(f'{c}-U{i:02d}' in places for c,n in [('N08',3),('N06',7)] for i in range(1,n+1)),'all_rural_aggregate_refs':all(f'{c}-R' in places for c in ['N08','N06']),'unique_domain_ids':len(places)==len(set(places))==37,'all_https':all(u.startswith('https://') for u in urls),'complete_comparison_fields':all(all(r.get(k) for k in ['evidence','compare','design','reference','url','status']) for r in refs['places']+refs['brands']),'no_actual_adoption':all('reference' in r['status'] or 'comparison' in r['status'] for r in refs['places']+refs['brands']),'source_blob_exact':refs['source_provenance']['world78_country_orgs']['git_blob']=='dc80c4897d5fdf9adfbd2595bd0b34861708b6d5'}
q={'checks':checks,'passed':sum(checks.values()),'failures':[k for k,v in checks.items() if not v],'brand_records':len(ids),'domain_records':len(places),'reference_links':len(urls),'unique_links':len(set(urls)),'media_downloads':0,'actual_design_approved':0,'note':'URLs all matched exact web-search results at collection; no asset downloads; no full measurement/visual verification.'}
(here/'validation.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
assert all(checks.values()),q
