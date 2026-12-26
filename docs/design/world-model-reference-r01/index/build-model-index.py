import csv,gzip,json,hashlib,gettext,pathlib,sys,collections
base=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path('/tmp/livs-w101-integration/country-source/docs/design')
earth=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else pathlib.Path('/tmp/livs-w103-earth-reference.json')
ledger=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else pathlib.Path('/tmp/livs-w101-country/country-ledger.json.gz')
out=pathlib.Path(sys.argv[4]) if len(sys.argv)>4 else pathlib.Path('/tmp/livs-w103-index')
data=json.load(gzip.open(ledger)); L={r['country_id']:r for r in data['rows']}
def blob(p):b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
geo={x['properties']['code']:x['properties'] for x in json.load(open(earth))['features']}
A=base/'world-borders-r01/atlas-review.json'
assert blob(A)==data['sources']['atlas']['blob_sha']
a=json.load(open(A))
iso={x['alpha_3']:x for x in json.load(open('/usr/share/iso-codes/json/iso_3166-1.json'))['3166-1']}
j=gettext.translation('iso_3166-1','/usr/share/locale',languages=['ja'])
override={'NONE':'参照国コードなし（補完地形）','CYN':'北キプロス（原典地域区分）','KOS':'コソボ','SAH':'西サハラ','SDS':'南スーダン','SOL':'ソマリランド（原典地域区分）','ATF':'フランス領南方・南極地域','FLK':'フォークランド諸島','GRL':'グリーンランド','NCL':'ニューカレドニア','PRI':'プエルトリコ','TWN':'台湾','MKD':'北マケドニア','TUR':'トルコ','CZE':'チェコ','MDA':'モルドバ','USA':'アメリカ合衆国','GBR':'イギリス','IRL':'アイルランド','RUS':'ロシア','COG':'コンゴ共和国','COD':'コンゴ民主共和国','PRK':'北朝鮮','KOR':'韓国','VNM':'ベトナム','LAO':'ラオス','IRN':'イラン','SYR':'シリア','BOL':'ボリビア','VEN':'ベネズエラ','TZA':'タンザニア','BRN':'ブルネイ','CIV':'コートジボワール','SWZ':'エスワティニ','CPV':'カーボベルデ'}
C1=['N08','N06','N12','N15','N18','N21','N25','N28'];C2=['N10','N11','N13','N14'];reserve=['P032','P111','P104','P109','P102','P099']
rows=[]
for t in a['territories']:
 r=L[t['id']]; gid=r['geography']; p=r['people']; i=r['institutions']
 sources=[]
 for f in t['reference_footprints']:
  code=f['code']; raw=geo.get(code,{}); name=override.get(code) or (j.gettext(iso[code]['name']) if code in iso else raw.get('name',code))
  sources.append({'code':code,'model_ja':name,'original_reference_name_en':raw.get('name'),'source_continent':raw.get('continent'),'W70_reference_cells':f['cells']})
 assert sum(f['W70_reference_cells'] for f in sources)==t['cell_count']
 model=' ＋ '.join(f['model_ja'] for f in sorted(sources,key=lambda f:-f['W70_reference_cells']))
 cid=t['id']
 rows.append({'country_id':cid,'model_display_ja':model,'W70_atlas_footprints':sources,'livs_ja':r['name']['display_ja'],'livs_en':r['name']['display_en'],'name_status':r['name']['prototype_status'],'regional_forum':gid['geographic_forum'],'geographic_area_role':gid['continental_survey'],'W70_atlas_cells':t['cell_count'],'effective_cells':gid['land_cells'],'effective_km2':gid['land_km2'],'population_candidate':p['population_candidate'],'primary_city_candidate':i['primary_city_display_ja'],'government_seat_candidate':i['government_seat_display_ja'],'prototype_detail_priority':'W102-representative' if cid in C1 else 'W103-additional-representative' if cid in C2 else 'C2-follow-on-detailed-profile-candidate' if cid in reserve else 'remaining','formal_adoption':False,'semantics':'W70地理参照であり、現実国家の国籍・文化・政治・国境承認を意味しない。W71 N08修正後の領域値とは区別。'})
assert len(rows)==len({x['country_id'] for x in rows})==172
assert sum(x['population_candidate'] for x in rows)==500_000_000
assert len([x for x in rows if x['regional_forum']=='RF02'])==50
rr=[x for x in rows if x['regional_forum']=='RF02']
euro=[x for x in rr if {f['source_continent'] for f in x['W70_atlas_footprints']}=={'Europe'}]
asia=[x for x in rr if {f['source_continent'] for f in x['W70_atlas_footprints']}=={'Asia'}]
assert len(euro)==38 and len(asia)==12
assert [x['model_display_ja'] for x in rows if x['country_id']=='N11']==['アイルランド']
assert [x['model_display_ja'] for x in rows if x['country_id']=='P111']==['イギリス']
out.mkdir(exist_ok=True,parents=True)
(out/'country-model-index.json').write_text(json.dumps({'source_fixed_commit':'dfdb08593ba1fd0f22d278876f67952019c9668c','source_atlas_git_blob':blob(A),'source_earth_geometry_git_blob':blob(earth),'reference_citation':'Natural Earth v5.1.2 preserved W70 geometry source; codes and source continent classifications as stored; Japanese labels for readability only, not sovereignty decisions','row_count':172,'rows':rows},ensure_ascii=False,indent=2)+'\n')
def line(x):
 return f"| {x['model_display_ja']} | {x['livs_ja']} ({x['livs_en']}) | {x['country_id']} | {x['primary_city_candidate']} | {' + '.join(f['code'] for f in x['W70_atlas_footprints'])} |"
intro='''# WORLD103｜現実モデル国家 → LIVS国名 全172国対応表

既存W70 atlas-reviewの reference_footprints と保存済みNatural Earth参照図形、W101国別台帳を照合。国域・国数・人口・示された候補名を一切変更していない。**地理の模型となった国・地域**と、文化・都市・ブランドの追加参考先は別。実際の地理・政治的承認を意味しない。正式名称は候補。NONEは参照コードなしの地形補完。重複する実国コードや分割した領域も保持。N08はW70の旧参照セルとW71の修正後セルを別に保存。現実モデルの日本語は読みやすい一般表示のための訳で、原典コード・英名をJSONに保持する。

## 欧州相当として検討する国
 
C2/RF02は50地域フォーラム招待候補だが、そのうちNatural Earth原典でEuropeの参照コードのみを持つものは38、Asiaのみは12。RF02をそのまま欧州国数と呼ばない。RUS由来N01はRF01、FRA由来P140（南米側の別領域）はRF05。原典地域分類は現在の現実政治区分でも正式国境でもない。
 
もともとN10〜N14の5国が原型。W102のN12に加えN10/N11/N13/N14を代表詳細国に追加し12国に拡張。さらにフランス・英国・スペイン・イタリア・オランダ・スイス由来の6既存P国を第二列の優先具体化対象にする。既存38/50国域の本格展開には共通テンプレートを使う。
'''
header='|現実のモデル国家・地域|LIVS国名（現行仮称）|ID|主要都市候補|原典コード|\n|---|---|---|---|---|\n'
m=intro+'\n### 欧州の地理参照38国域（RF02）\n'+header+'\n'.join(line(x) for x in euro)+'\n\n### 西アジア地理参照12国域（RF02）\n'+header+'\n'.join(line(x) for x in asia)+'\n'
for k in ['RF01','RF03','RF04','RF05','RF06']:
 m+=f'\n## {k} 地理フォーラム候補\n'+header+'\n'.join(line(x) for x in rows if x['regional_forum']==k)+'\n'
(out/'country-model-index.md').write_text(m)
(out/'validation.json').write_text(json.dumps(dict(result='pass_design_join',countries=172,global_population=500000000,RF02=50,RF02_reference_Europe=38,RF02_reference_Asia=12,remaining_source_Europe=[x['country_id'] for x in rows if x['regional_forum']!='RF02' and any(f['source_continent']=='Europe' for f in x['W70_atlas_footprints'])],no_changed_borders=True,source_sha=blob(A),earth_sha=blob(earth),formal_adoption=False),ensure_ascii=False,indent=2)+'\n')
print('172 rows, RF02 38+12, 500m conserved.')
