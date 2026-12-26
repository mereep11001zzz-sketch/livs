import json,pathlib,hashlib
P=pathlib.Path(__file__).parent
src=pathlib.Path('/tmp/livs-w101-integration/country-source/docs/design/world-borders-r01/atlas-review.json')
raw=src.read_bytes(); assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='df24dd2259ce5fafea38cd0cf113e2a28cf21372'
atlas={r['id']:r for r in json.loads(raw)['territories']}
profiles={r['country_id']:r for r in json.loads((P/'country-profiles-Europe.json').read_text())['country_profiles']}
data={
'N10':('DEU','ドイツ','ベルクレア','西・中央欧州の河川平野',['スイス（バーゼル）'],[
('ドイツ・ベルリン','https://www.visitberlin.de/en/government-district','川沿いの庁舎・公共空間、旧建築と現代建築・鉄道の接続を調べる。'),
('ドイツ・連邦参議院','https://bundesrat.de/EN/organisation-en/laender-en/wahltermine-en/wahltermine-en-node.html','連邦と地域代表の役割の分離を比較する。')], '既存のPR/F候補・通貨ELC・LIVSの都市名はそのまま。スイスの都市参照は補助資料であり地形原本の国ではない。'),
'N11':('IRL','アイルランド','ヘイズフォード','北西欧の島嶼・沿岸',['英国（ブリストル、エディンバラ）＝P111は別の英国地理原型'],[
('アイルランド・ダブリン','https://www.visitdublin.com/guides/guide-first-time-visitor-dublin','中心市街・ドックランド・沿岸地区・地域交通のつながりを比較する。'),
('アイルランド・コーク','https://www.visitcork.ie/','港湾・周辺の海岸・文化・市や町の関係を比較する。')], 'アイルランドの現実政治制度は既存CM/D候補とは同一ではない。英国の分権・文学・建築を参考にした草案は補助資料扱いであり地理原型を英国と呼ばない。'),
'N13':('SRB','セルビア','カレストラ','南東欧・バルカン半島内陸',['イタリア（フィレンツェ、ローマ）＝P109は別のイタリア地理原型'],[
('セルビア・ベオグラード','https://www.serbia.travel/en/belgrade/','河川沿いの歴史地区・現代住宅や文化施設・地域公共交通を比較する。'),
('セルビア・ノヴィ・サド','https://www.serbia.travel/en/novi-sad/','ドナウ川沿いの住区・大学・平原と山地・地域の文化を比較する。'),
('セルビア・ドナウ河川','https://www.serbia.travel/en/danube/','河川内陸港・河川移動を参考にする。海洋港は混同しない。')], 'W73のU01沿岸判定False、地形班のN13最低332mの候補を維持。以前の「内海・半島」モチーフや南欧文化参考は設計上の補助表現であり、セルビア地理原型に実海港や沿岸の所在を作り足さない。イタリア固有の服飾・観光企業参照は機能比較。港湾は河川交通・内陸港候補の成立を先に照合し、実海港の仮定は未承認。独自政治・宗教・文化は未採用。'),
'N14':('UKR','ウクライナ','ノヴェラド','東欧の平原・河川',['ポーランド（ワルシャワ）＝P086は別のポーランド地理原型','ルーマニア（ドナウデルタ）＝P090は別のルーマニア地理原型','チェコ（プラハ）＝P121は別のチェコ地理原型'],[
('ウクライナ・キーウ','https://whc.unesco.org/en/list/527/','歴史的都市景観の中で建築と自然地形の関係を比較する。現実宗教建築は複製しない。'),
('ウクライナ・リヴィウ','https://whc.unesco.org/en/list/865','異なる時代の街路・広場・建築伝統と都市活動を比較する。')], 'N14はウクライナ地理原型。ポーランド・ルーマニア・チェコの街区や交通/農業教育資料は補助機能参考に限る。現実の政治・歴史や現代の出来事は架空国家の因果と別。')
}
out=[]
for k,v in data.items():
 code,name,city,geography,secondary,refs,note=v;r=atlas[k]
 assert r['reference_footprints']==[{'code':code,'cells':r['cell_count']}]
 assert profiles[k]['institutions']['known']['government_seat_display_ja']==city
 out.append({'country_id':k,'display_pair':name+'（地理原型） → '+r['name_ja']+'（LIVS候補）','reference_country_code':code,'reference_country_ja':name,'LIVS_name_ja':r['name_ja'],'LIVS_capital_candidate_ja':city,'W70_exact_footprint':r['reference_footprints'],'W70_area_km2':r['land_area_km2'],'reference_geography_description':geography,'new_official_city_analogy_research':[{'name':a,'source_url':b,'reference_use':c} for a,b,c in refs],'previous_secondary_city_culture_analogies':secondary,'distinction_note':note,'formal_adoption':False})
doc={'status':'source-label clarification only; no territory or profile edits','source_commit':'a66101ec4055a737f440addcd0ae17aaad8fd29a','source_path':'docs/design/world-borders-r01/atlas-review.json','source_blob':'df24dd2259ce5fafea38cd0cf113e2a28cf21372','profiles':out,'validation':{'exact_footprints':4,'retained_city_names':4,'failed':0}}
(P/'model-origin-correction.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
lines=['# 欧州4国：地理原型の国名を先に表示する照合追補','','W70 atlas-review.json の固定原本（a66101e、Git blob df24dd2）を照合。以下の国名は領域を参照した**現実の地理原型**。W69の地域文化モチーフと今回の実在都市・施設・ブランドの補助参考は同じ意味ではない。正式国境・採用政治・文化・都市所在地の変更はしない。','',
'|現実の地理モデル国 → LIVS名|参照コード / ID|旧原本の面積km²|LIVSの政府所在候補|都市の新しい比較資料|','|---|---|---:|---|---|']
for r in out:
 lines.append('|'+r['display_pair']+'|'+r['reference_country_code']+' / '+r['country_id']+'|'+f"{r['W70_area_km2']:,.3f}"+'|'+r['LIVS_capital_candidate_ja']+'|'+ '、'.join('['+x['name']+']('+x['source_url']+')' for x in r['new_official_city_analogy_research'])+'|')
for r in out:
 lines+=['','## '+r['display_pair'],'', '**補助資料の位置付け**：'+'、'.join(r['previous_secondary_city_culture_analogies']),r['distinction_note'],'','**今回追加の都市・制度参考（地理原型と同じ国）**']
 for x in r['new_official_city_analogy_research']:lines += ['- ['+x['name']+']('+x['source_url']+')：'+x['reference_use']]
lines += ['','比較都市や施設の名称・地図・固有外観・ブランド・文化・国の制度をそのままコピーするものではない。既存の資料とこの追補を併読し、国・地域名を質問するときは「現実地理国（LIVS候補名）」の順を優先。']
(P/'model-origin-correction.md').write_text('\n'.join(lines)+'\n')
print('8/8 source footprints/city name checks; no profile mutations')
