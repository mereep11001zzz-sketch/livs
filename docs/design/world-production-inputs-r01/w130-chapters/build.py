import csv,re,subprocess,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
REV='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'
REPO=ROOT.parent/'livs-geo-cache'
# design-only synthetic fixtures, none are actual country or medical data
fixtures={
'E': '''成人Aを一日操作・自由に予定変更;新規成人と既存成人を同じ開始条件で比較;同じ個体で通常時切替と引退時切替;家族と無関係な候補・存命元個体;必須目的なしで散歩・頼み事を拒否/承諾;既存市街と利用可能な未開拓地;現代端末と未普及技術の利用可否;架空国の地図・独自地名;ソロと2プレイヤーが別IDを操作;同一世界の参加0→1→2→0;ログアウト30世界分後に再接続;同じ30現実秒の世界時計と身体動作;カメラ一人称→三人称・壁接触;買い物を直接操作と委任で比較;既存椅子と新形状椅子を設計使用;気軽/標準/現実重視同一状態の失敗結果;成人/出生/任意年齢の新規開始;絶対条件と希望を自由文・質問・一覧・ランダムで比較;職歴と年齢に矛盾する新規希望と履歴固定;小街区から別大陸への試験移動;同一初期地理の二世界と異なる履歴;1mの家具と地域間路線距離;同一路線を実移動と省略移動;制度変更の発効前後;初回体験と全世界収録の別判定;同一IDの近傍遠方往復;選択肢と自由発言を異なる知識の相手へ;同一発話を文字・音声入力;遮蔽物あり会話と端末経由会話;Windows配布物・発売承認と実機記録;身体限界有りの直接操作と自律;家族/他人/新規の節目候補と他プレイヤー操作中候補;相続・教える・無条件コピーの3比較;死亡/引退/通常時の切替;現実2時間の時計と1秒動作;56日越え・地域で異なる季節;第14日→翌月第1日・7日週;同じ世界経過で成長倍率2条件;二人の時間省略合意あり/なしと通常休息;鍵のないアクセス違反の世界内反応;招待世界と公開世界の入場試験;重大契約の保留/委任と期限;世界内違反と運営通報を分離;二人が異なる現実性設定を要求''',
'LC': '''猫型・樹木型・菌類型とヒトの種定義を同一ID規則で生成;同種の大小2例と異なる種1例;想定ネコ型/独自種の生態入力;未合格の飛行種と合格後の選択;四足歩行・遊泳・飛行を異なる質量/摩擦で比較;明暗・障壁で視聴覚の異なる種を比較;同種2個体に異なる経験;餌・住環境・世話あり/なし;群れ2群へ資源偏りを与える;親個体と派生2例の世代ID;同一樹木に日陰と剪定を与える;光/水/栄養の充足と不足・休眠;受粉/未受粉と発芽条件;同一枝の風・接触大小とLOD往復;菌糸区画2つで温湿度を変え採取;有機物量を設定し分解と土壌還元;架空種の健康悪化・観察・回復を比較;死亡個体の記録と残存物の分解;同種の未見個体と代表種4分類の実ゲーム''',
'LAND': '''局所1m基準と大陸間距離を測量;固定世界図の山/川を異なる詳細度で生成;洞窟入口と崖で視認/衝突・連続性比較;湿った土/乾いた土/岩で摩擦・採取を比較;小盛土の土量移動・排水・権限拒否;水路で静水/流れと浮力/濡れ・LOD切替;沿岸同一位置で潮汐/温度/塩分を比較;流域の降水イベントと貯留/排水収支;同一道の晴天/雨/霧で視界と行動比較;融雪・積雪・凍結を季節境界で追跡;森林と鉱物区画の採取/再生/枯渇;開発前/後/復元の土壌水質と生物;行政版変更・土地譲渡前後で固定座標確認;未訪問と訪問済み個体の地図・公開制限;山/河川/海岸/平地/街区で同じ共通規則を適用''',
'OBJ': '''同一設計の椅子2個体と異なる構造の椅子;扉蝶番を可動端・障害物ありで操作;机脚交換・規格不適合部品の拒否;家具に通常荷重と設計限界超過;木/金属/布の新品・摩耗状態レンダー比較;同じ布の着用/吊下げ/風と接触;椅子を大小体格の2人・調整前後で比較;机を自由配置・壁干渉・吸着・通路判定;機器の電源あり/なし・過容量・故障;同じ機器を直接ボタンと拡大UIで操作;車の積載・重量配分違い・設計変更;乾燥/濡れ路面で車種・技能・入力方式比較;車/船/飛行機の乗員・燃料・接続条件比較;同車走行/点検/部品交換/専門店依頼;曲面・段差の部材編集と支持不足の拒否;電力/水の配線配管候補・干渉と容量超過;歩車道・線路・駅の接続・勾配・運休;住人がいる建物の段階改装と代替動線;未見家具・部品・建物配置へ同じ機能推定''',
'LIFE': '''一品を直接/目的指定/委任で作り途中切替;レシピ調理中に調味と工程を変更;洗濯/掃除前後と自律習慣;不足在庫・予算・好みで候補と自由購入;店舗勤務を直接/委任で実施と報酬;授業/実習の直接と委任・欠席;友人の誘いと個性から別の趣味提案;旅程から休業により立ち寄り変更;通常整髪と直接編集・手入れ;家族各自の勤務/共同食事;同時約束・重要度違い・相談;経験から異なる目標と競合提案;個体差のある運動と休息/委任;起床→食事→通勤→仕事→買い物→帰宅→休息→保存''',
'SOC': '''片方だけ知る思い出と態度の表示;話題選択と自由発話・確認後の応答;自然な紹介と自分から自由に誘う;対話と距離・仲裁・拒否の比較;任意集まりの設立→正式化→解散;役職/任命/投票・無権限変更拒否;売買/雇用/賃貸/依頼の期限・取消・不履行;二企業の競争/提携/事業継承;需要増・生産不足・家計/企業反応;架空株式/債券の発行・売買・決済;地域税収/借入/公共予算と支出;異なる統治版で議決/無権限改定;二国協定の発効・交易と移住;争点の相談→調停→判断と証拠差;地域の新行事創作・開催・世代引継ぎ;未知言語の本人理解とプレイヤー翻訳''',
'CONT': '''保存点からソロ分岐し元世界も再読込;期限付き契約の保留/委任・再接続・失効;個人ホスト/専用停止/専用継続で0人時間比較;帰還時の短い概要・権限制限詳細;別人生のアルバム閲覧と知識の非移管''',
'WCF': '''同じ椅子2個の譲渡・修理・再読込;椅子脚交換と取り外し部品ID;同体積で異なる密度の木/金属;未知椅子と身体寸法不適合;遠方へ移動後に同じ椅子再訪;汚れ・破損・清掃・部品交換;設計図を材料不足/充足で実物化;在庫10のうち2個を購入・個別化;狭い棚に大/小物を収納・取出;一建物の階・出入口・経路と段差;物理開放の私有空間と許可あり比較;車の座席2人と荷物を固定/未固定で移動;水道電力の容量不足と供給停止;同じ屋外で窓開閉/断熱・空調;音源/遮蔽/距離/個体感度比較;濡れ/凍結/雪/乾燥の足元;小工事の盛土と水路状態を保存;流域と水路の粗密切替;沿岸/山岳の広域季節風と雨;嵐で移動/設備停止→復旧;資源・水量の異なる生息区;樹木/草/菌/動物LOD往復;果実の採取前後と再生;同一食材の鮮度/加熱/保存比較;既存レシピと量・味付け変更を保存;異なる経度/緯度の同一世界時刻;2人が最後の1個を同時購入;日常圧縮後の取引・重要履歴;私的記録の当事者/第三者閲覧;自由集会と組織の資産・規約;担当外/承認済みの組織変更;地域境界/旧法/新法で手続き比較;事実と未目撃・報告の知識差;権限ある議決と不成立;発注→倉庫→輸送→納品・在庫不足;壊れた椅子の修理/廃棄/再利用;運休前後で交通経路比較;通勤ピーク・閑散時の混雑;土地と予算制約の施設計画;工事開始・不足・停止・再開;不支持間取りの修正と成立;用途変更の権利許可前後;地域人口差の商店・交通需要;建物・家族・企業に同じ歴史事象;移住と行事の伝承・変更;試作→実用→地域普及の異速比較;通信切断と端末/アカウント;誤情報/訂正の伝達と信頼差;会場予約・出演者・設備条件と開催;任意競技のルール/得点と実動作;架空作品の鑑賞・作者・販売権;直接編集・テンプレート保存と再適用;文字/音声/選択肢と相手の知識差;提案・拒否・承諾と期限付き約束;予約2件と設備容量・担当不足;転居前後の世帯・就職・費用;2国の通貨/輸送/関税変更と取引;災害なし/道路閉鎖時のサービス到着;遠方100個体集約→詳細化;同じ個体が地域境界通過;ログアウトと他プレイヤー継続;遅延入力の予測とサーバ確定;保存途中障害と再送・重複防止;旧→新状態版と不適合移行拒否;対応/非対応拡張とマルチ権限;描画品質上下で同じ世界判定;外観比較と実測プロファイル;同一街区60/120 FPS設定比較;通常/詳細HUDと対象切替;字幕・文字・色・揺れ・キー割当変更'''
}
fixtures={k:v.split(';') for k,v in fixtures.items()}
paths={'E':'01-experience.md','LC':'01-liv.md','LAND':'02-land.md','OBJ':'03-things-and-places.md','LIFE':'04-daily-life.md','SOC':'05-society.md','CONT':'06-continuity.md','WCF':'world-common-foundation-r01.md'}
counts={'E':44,'LC':19,'LAND':15,'OBJ':19,'LIFE':14,'SOC':16,'CONT':5,'WCF':70}
contexts={'E':('序章','P1','共通時計・個体/操作権・UI'), 'LC':('01','P2','種/個体・身体・環境・保存'), 'LAND':('02','P1','世界座標・地形/気象/水/物性'), 'OBJ':('03','P1','設計/実体・部品/材質/接触・利用権'), 'LIFE':('04','P1','個体/行為・物/場所・時間・収支'), 'SOC':('05','P1','権限・知覚/認識・契約・収支'), 'CONT':('06','P0','時刻・保存・版・イベント・権限'), 'WCF':('共通','P0','WORLD130共通契約・ID/版・状態更新')}
def git(*args):
 return subprocess.check_output(['git','-C',str(REPO),*args])
def extract(path):
 p='docs/design/'+path
 sha=git('rev-parse',REV+':'+p).decode().strip()
 # prior fetched files (verified raw hash)
 candidates=[ROOT.parent/'w129-world-review/source'/path.replace('/','__'),pathlib.Path('/tmp/w130-'+path.replace('/','__'))]
 raw=next((q.read_bytes() for q in candidates if q.exists() and q.stat().st_size),None)
 if raw is None: raw=git('show',REV+':'+p)
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==sha,path
 return raw.decode().splitlines(),sha
def write_csv(name,rows):
 with (ROOT/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
rows=[];sources=[]
for prefix,path in paths.items():
 lines,sha=extract(path)
 found=[]
 for n,line in enumerate(lines,1):
  m=re.match(r'^\|\s*('+prefix+r'\d{2})(?:\s[^|]*)?\|(.+)',line)
  if not m:continue
  fields=m[2].strip('|').split('|')
  i=int(m[1][len(prefix):])-1
  chapter,priority,prereq=contexts[prefix]
  gate=m[1]
  # preserve complete original criteria, make concrete matched case and failure explicit
  fixture=fixtures[prefix][i]
  evidence='操作動画・世界イベント/状態前後・入力版・保存再読込ログ'
  if prefix in ('LC','LAND','OBJ'): evidence+='・原本/寸法・多方向/断面図・物理計測'
  if gate in ('WCF67','WCF68'): evidence='採用作風比較・Windows機材/解像度/設定・frame time p50/p95/p99・1% low・動画'
  if gate=='E30': evidence='Windows実機配布ビルド/署名・公開承認資料（実発売判断は別）'
  expected=fields[1].strip() if len(fields)>1 else fields[0].strip()
  rows.append(dict(gate_id=gate,chapter=chapter,original_decision=fields[0].strip(),original_criterion=expected,fixture=fixture,pass_observation=expected+'。この比較の入力・条件差を記録し、対応する状態と結果を確認。',negative_control='不成立条件または権限/容量/版/IDの矛盾を一つ加え、誤成立・無断変更・状態消失を拒否。適用外なら理由記録。',evidence=evidence,prerequisite=prereq,priority=priority,game_status='UNTESTED',candidate_status='参照候補は下記別表。個別合格を意味しない',source_path='docs/design/'+path,source_blob=sha,source_line=n))
  found.append(gate)
 assert found==[f'{prefix}{x:02}' for x in range(1,counts[prefix]+1)],(prefix,found)
 assert len(fixtures[prefix])==counts[prefix],(prefix,len(fixtures[prefix]))
 sources.append(dict(path='docs/design/'+path,blob=sha,count=len(found)))
write_csv('chapter-acceptance.csv',rows)
write_csv('source-index.csv',sources)
# static validated coverage, not executable game testing
print(json.dumps(dict(rows=len(rows),counts=counts,unique=len({x['gate_id'] for x in rows}),game_executed=0,all_sources_verified=True),ensure_ascii=False))
# Many-to-many references (not closure claims); gap owner remains original.
gapmap={
'E':['E01 E05','E01 E02 E05','E03','E03','E05','E06','E06','E06','T05 T04','T05 T01','T04','T01','U03','A01 U03','W08','E04','E01','E02 E05','E02','E06','E06 N01','N01','A02','S08','E06','T03 T06','S03','S04 U04','S04','E07 U13','A01','E03','E03 S05','E03','T01 W01','T01','T01','T01 E04','A04 T01','S07 S08','T05 T07','T04','T07','E04'],
'LC':['L02','L02','L01','L01','L13','L13 L11','L13','L13 A10','L13','L13 L12','L14','L14','L14','L14','L15','L15','L02 L13 L14 L15','L02','L01 L13 L14 L15 U08'],
'LAND':['N01 W01','N03','N03','N03','N03','N04','N04','N04','N05','N05','N06','N06 N07','N09','N09','N08'],
'OBJ':['O01 O02','O02','O02','O02','O10','O03','O04','O04','O06','O06 U02','O09','O09','O09','O09','O07','O07','O08','O07','O01 O10'],
'LIFE':['A01','A03 O05','A03','O11','A08 A07','A08 A07','A09','A10','A05','A06','A06','A06','A08','A11 A04'],
'SOC':['S03','S03 S04','S03','S03','S05','S05','S05','S09','S09','S10','S10','S08 S11','S11','S08 S07','S13','S04'],
'CONT':['T02','T04','T05','T04 T08','T02'],
'WCF':['W02','W03','W03','W04','W07','W03','W08','W02 W05','W03 O04','O07','W04 S08','O09','O08','O07','U04','N03','N03','N04','N05','N07','N06','L02','A10 N06','O05','A03','T01 W01','W05','T02','W06','S05','S05','S08','S07 W06','S11','S09','O02 N06','A02','A02 O08','N02 O07','O07','W08 O07','N09','N02','S01','S01 S13','S01 S09','S12','S12 W06','A09 S13','A09','A09','W08 U02','S04','S05 A06','O11','S11 N02','S09 S11','N07 S13','T03','T06','T04','T06','T02','T02','T07','W07','U11','U11','U01 U02','U02 U03']}
gaplines,gapsha=extract('unresolved-register-r01.md')
gapids={re.match(r'^\|(GAP-[A-Z]\d{2})\|',s)[1] for s in gaplines if re.match(r'^\|(GAP-[A-Z]\d{2})\|',s)}
for row in rows:
 p=re.match(r'^([A-Z]+)',row['gate_id'])[1]; idx=int(row['gate_id'][len(p):])-1
 assert len(gapmap[p])==counts[p],p
 links=['GAP-'+x for x in gapmap[p][idx].split()]
 assert set(links)<=gapids
 row['gap_links']=';'.join(links)
from observations import specific,wcf_neg
for row in rows:
 p=re.match(r'^([A-Z]+)',row['gate_id'])[1]; idx=int(row['gate_id'][len(p):])-1
 if p=='WCF':
  row['pass_observation']=row['original_criterion']
  row['negative_control']=wcf_neg[idx]+'：誤成立・不整合の拒否/明示を確認。'
 else:
  assert len(specific[p])==counts[p],(p,len(specific[p]))
  ok,ng=specific[p][idx].rsplit('/',1)
  row['pass_observation']=ok
  row['negative_control']=ng+'：成立扱いしない。'
write_csv('chapter-acceptance.csv',rows)
# EX01 original candidate gates copied verbatim; no test pass inference.
lines,sha=extract('first-experience-r01/README.md')
ex=[]
for n,line in enumerate(lines,1):
 m=re.match(r'^\| (ADAPT-01|ADAPT-02/03|TRAIT-01|EXP-01/02|DEV-01|HAND-01|HAND-02|SAVE-01|PERF-01) \|(.+)\|$',line)
 if m:
  a,b=m[2].split('|',1)
  # split paired original identifiers; retain their exact combined condition
  ids=m[1].split('/')
  expanded=[ids[0]]+[ids[0].rsplit('-',1)[0]+'-'+s for s in ids[1:]]
  for id in expanded: ex.append(dict(id=id,source_group=m[1],input=a.strip(),expected=b.strip(),status='UNTESTED',source_path='docs/design/first-experience-r01/README.md',source_blob=sha,source_line=n))
assert len(ex)==11,len(ex)
write_csv('ex01-original-gates.csv',ex)
# UI source inventory exact cases
ui_path='docs/design/ui-interaction-standard-r01/interaction-cases.csv'
ui=git('show',REV+':'+ui_path)
ui_sha=git('rev-parse',REV+':'+ui_path).decode().strip()
assert hashlib.sha1(b'blob '+str(len(ui)).encode()+b'\0'+ui).hexdigest()==ui_sha
ui_rows=list(csv.DictReader(ui.decode().splitlines()))
print('UI columns',ui_rows[0].keys(),'count',len(ui_rows))
for n,r in enumerate(ui_rows,2):
 r.update(source_path=ui_path,source_blob=ui_sha,source_line=n,game_status='UNTESTED',required_evidence='同一ビルドの通常・境界・失敗/回復/対象消失動画、操作ログ、状態差分、初見理解、入力機器、字幕・色覚・拡大表示・フォーカス、本人外観承認')
write_csv('ui-original-cases.csv',ui_rows)
sources.extend([dict(path='docs/design/unresolved-register-r01.md',blob=gapsha,count=len(gapids)),dict(path='docs/design/first-experience-r01/README.md',blob=sha,count=len(ex)),dict(path=ui_path,blob=ui_sha,count=len(ui_rows))])
write_csv('source-index.csv',sources)
res={'chapter_direction_ids':sum(counts.values())-44,'intro_ids':44,'chapter_total':len(rows),'ex01_gate_ids':len(ex),'ui_source_cases':len(ui_rows),'gap_refs_unique':len(set(sum([r['gap_links'].split(';') for r in rows],[]))),'game_passed':0,'scope':'source fidelity and static coverage only'}
(ROOT/'coverage.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
print(res)
