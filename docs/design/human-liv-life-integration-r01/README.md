# ヒトリヴ 人生設計の統合索引 R01（HL-F01〜115）

2026-12-24 02:32 JST。起点 R61 `0f8be70986cc7e1a36484c093faf5d15775f1ba1`。[序章](../01-experience.md)、[人生設計 R61](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md)、[身体の詳細](../01-human-liv.md)、[共通制作仕様](../production-standard.md)、[18対象の統合表](../human-liv-integration-r01/completion-matrix.csv)を結ぶ。115項目は方針・表示方向・レビュー案を含む決定台帳であって100機能が完成した意味ではない。既決の仕様は維持し、実装/数値/画像の合格を別に判定する。採用原画のみ正式採用、UIのレビュー案・人体実3D・ゲームは未達。

## 9領域の制作・実ゲーム試験の入口
| 領域 | 保持するデータ | 関連SA | 実ゲーム合格方向（未実施） | 現在の証拠 |
|---|---|---|---|---|
| H01 身体生理・健康と適応 | 組織・器官・部位別状態、栄養・疲労・回復・負荷・成長履歴 | SA05/SA10–13/SA17 | 同じ行為で疲労・筋量・負傷の異なる個体を比較。部位の変化、体表、能力、本人の状態表示、休息と保存に因果が通る。 | 皮膚・器官・筋腱・組成の定量資料、状態UIと実ゲームの回復・負荷対照 |
| H02 同一個体・成長・加齢と人生継承 | 個体ID、遺伝/経験別入力、年齢、骨格/体格/顔、機能・家系・記録 | SA01–SA09/SA11/SA12/SA16/SA17 | 成人の採用原画と同一3D四面・局所を照合。異なる個体・年齢・身体機能、生活変化、家族、人生引継ぎを比較。同一性を維持。 | 原画・年齢・身体計測資料。四面・断面・7段階変化・変形と継承は未合格 |
| H03 性格・心・判断・関係・記憶 | 個体別価値観、記憶、知識、感情、目的、関係、計画、認識と事実の区分 | SA05/SA18 | 同じ身体/環境で性格だけ変更、経験だけ変更。計画・行動・表情・会話・関係・記憶と本人の説明を同じ履歴から照合。他人の隠れた内心は公開しない。 | 感情UI見本、HL-Fの設計。個性・感情・記憶の実データ/実動作は未検証 |
| H04 学習・発明・技能の応用 | 能力・技能・知識・仮説・試行・資格、デザイン版/材料/制作条件、実物ID | SA10/SA18 | 同じ目的で練習前後、初見の一般道具、未習得技術、資材差、設計図を別世界に持ち込む対照。習得と実物生成を分け、成立しない入力を失敗扱い。 | 筋腱・関節の設計、技能/素材/世界データとの接続試験は未実施 |
| H05 全身制御・操作・協力・時間 | 骨格/リグ/可動域/接触・力、対象物と目的、注意/疲労、世界時刻/動作時計 | SA06–SA10/SA18 | 未知の一般物体・片手/両手・複数人・身体差・同時行動・途中省略に同じ物理で対応。接触/荷重・動作・時間・保存を数値と動画で確認。 | 手足/胴骨格/筋腱の人工数理、実リグ/実ゲームは未合格 |
| H06 外見・衣服・髪と創作 | 頭皮/毛根・区間/毛質/施術、衣服/素材/型紙・寸法、外見の状態変化 | SA01/SA02/SA12/SA14/SA15 | 成人基準のB肌・A髪、自然な毛流れ・毛の成長/切断/手入れ、服の着脱・体型差・物理・変更前後を同一原本で比較。 | 髪・皮膚・衣服の定量、実原本・施術/着用動作・ゲーム未達 |
| H07 感覚・音声・言語・意思伝達 | 感覚経路、遮蔽/距離、特徴・音声・言語理解度、発話/身振り・認識と解釈 | SA04/SA05/SA13/SA18 | 距離・遮蔽・言語・感覚能力の異なる個体で、受信/誤解/確認を比較。発話・非言語動作・音声・表示の一致と保存。 | 頭部/神経血管定量、実音声・口腔/表情・通信未検証 |
| H08 生活・仕事・社会への関与 | 家族/教育/仕事/契約/資産/住居/組織/制度データ | SA18 | 家庭・就学・仕事・収支・住居を同一世界時刻の選択/自律行動から検証。組織への所属・離脱、権利・生活上の結果が世界履歴に残る。 | 序章と人生設計、実社会制度データ・ゲーム未実装 |
| H09 表示・入出力・世界実行・管理 | 本人UI・入力割当・操作権・セーブ状態・ネット接続・管理履歴 | SA18 | 通常/詳細UI、キーボード/パッド、オフライン/個人ホスト/専用サーバー、切断・保存・復旧・管理権限を比較。本人UIと内部状態・他者の内心を区別。 | UI R01/R02は案。実画面・Windows exe・性能未検証 |

## 115項目の対応
固定コミットの元仕様へ直接リンク。F01〜44は行、F45〜115は節。実装方法・数値の最終採用はこの索引で行わない。
| ID | 領域 | 方針状態 | 根拠 |
|---|---|---|---|
| HL-F01 | H01 | 方針採用 | [人体の生理機能全体を設計し、必要な時だけ詳細に計算する。食事・睡眠・運動・環境などが、体調・体型・疲労・集中・能力・行動に関係する…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L9) |
| HL-F02 | H09 | 表示の方向 | [普段の身体状態は程度のわかるゲージ・症状や状態を表すマークを利用。気分はリヴ固有の顔イラストではなく、共通の絵文字風の顔マークによ…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L10) |
| HL-F03 | H09 | UIレビュー案 | [日常・危険な場面で同じ位置の体力・スタミナを画面下中央に表示。左下の生活状態、気分マークは状況に応じて縮小。右上に暦・時刻。重要な…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L11) |
| HL-F04 | H09 | 心の表示レビュー案 | [左下の共通顔マークと現在の気分、短い考え。必要に応じて気分の理由・欲求・現在の目的を開いて見る。会話対象がいるときは、本人が相手に…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L12) |
| HL-F05 | H08 | 方針採用 | [警察・軍・ギャング・反社会的組織なども世界に存在しうる社会的な集団として、そこで生きるリヴの人生を扱う。プレイヤーが所属・離脱・活…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L13) |
| HL-F06 | H01 | 方針採用 | [全身の体力表示は集約する一方、内部には部位・器官・機能ごとの状態を持つ。負傷箇所が歩行や手の操作など実際の行動能力に反映される。単…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L15) |
| HL-F07 | H01 | 方針採用 | [人体図で部位別の状態を色・マークで表示する。解剖学的な左右を維持し、色だけに依存しない。症状は表示し、詳しい原因は診察・検査などで…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L16) |
| HL-F08 | H01 | 方針採用 | [遊びやすさを優先し、戦闘時は体力・軽い負傷を素早く回復できるようにする。重傷は治療が必要。回復速度・方法・重症度境界はゲーム体験と…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L17) |
| HL-F09 | H01 | 方針採用 | [体力が尽きたときは原則として行動不能となり、救助可能。状態によって死亡する。行動不能・救助・回復・死亡を区別し、人生の節目で次のリ…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L18) |
| HL-F10 | H01 | 方針採用 | [運動・生活・活動により実際に外見・動作・能力が変化し、部位別能力値と成長記録も確認できる。使った部位への負荷・回復・栄養などの因果…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L19) |
| HL-F11 | H01 | 方針採用 | [不使用などで身体能力・技術は徐々に衰えるが、経験は残り再習得しやすくなる。時間・条件ごとの変化量は未決](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L20) |
| HL-F12 | H04 | 方針採用 | [練習・成功・失敗・指導から学び、似た技術に応用できる。行動数の単純な加算ではなく、習得内容と適用条件を分け、未知の状況でも共通能力…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L21) |
| HL-F13 | H04 | 方針採用 | [生まれ持った個性と経験によって成長速度・習得しやすさに個体差が生まれるが、努力で補える。才能で可能性を一律に閉ざさない](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L22) |
| HL-F14 | H03 | 方針採用 | [基本性格は残し、経験・人間関係・環境で性格や価値観が徐々に変化する。短期的な気分と長期的な性格を区別する](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L23) |
| HL-F15 | H03 | 方針採用 | [重要な経験は長期記憶に残り、日常の細かな記憶は薄れる。世界に起きた事実・個体の記憶・個体が現在知っている情報は別管理とする。記憶の…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L24) |
| HL-F16 | H03 | 方針採用 | [基本欲求だけでなく、個性・経験・環境から自身の趣味、短期目標、人生の長期目標も生まれる。固定の勝利条件ではなく個体の目的として扱う](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L26) |
| HL-F17 | H03 | 方針採用 | [自律中は本人の価値観・体調・状況に応じて予定や優先順位を変更し、代替行動を選ぶ。序章で決定した自律判断の許可範囲・操作切替との整合…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L27) |
| HL-F18 | H03 | 方針採用 | [好意・信頼・尊敬・苦手意識などを独立に扱い、相手ごとに変化する。同じ相手でもA→BとB→Aを別管理し、短期の感情と長期の関係を区別…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L28) |
| HL-F19 | H03 | 方針採用 | [友情、恋愛などの関係は双方の気持ち・価値観・経験・意思により成立する。一定の好感度を超えたから必ず成立する、プレイヤーが相手の意思…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L29) |
| HL-F20 | H02 | 方針採用 | [親からの遺伝と育った環境の双方が子孫の外見・体質・才能・成長・個性に関わる。遺伝ですべてを固定しない。科学的根拠・ゲーム内の再現範…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L30) |
| HL-F21 | H06 | 方針採用 | [通常の生活中は加齢・食生活・運動・仕事などで外見が変化し、髪型や手入れは自分で行う、または店などの世界内サービスで変更する。任意の…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L31) |
| HL-F22 | H02 | 方針採用 | [ゲーム開始前に候補リヴを選んだ後、顔（輪郭・目・鼻・口など）・身長・体型も元の個体の範囲内で微調整できる。元のリヴを別人に置き換え…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L32) |
| HL-F23 | H06 | 方針採用 | [衣服のサイズ・素材と着用するリヴの身体寸法との関係が、見た目、着心地、動きやすさに影響する。衣服の直しや仕立ても可能。服ではなく身…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L33) |
| HL-F24 | H05 | 方針採用 | [持ち物は固定スロット数のみでなく、重量・大きさ・形状・実際の収納場所・身体能力から保持・収納・運搬の成立を判断する。第03・04章…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L34) |
| HL-F25 | H05 | 方針採用 | [物の操作は形・重量・身体能力・道具・協力者・接触条件に応じる。持ち上げる、押す、引く、台車などで運ぶ、協力するといった行動を共通能…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L35) |
| HL-F26 | H07 | 方針採用 | [視覚・聴覚・触覚・嗅覚などの感覚を持ち、環境や個体差に応じた認識を行う。単に一定距離内のすべての情報を知る設計にしない。感覚ごとの…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L36) |
| HL-F27 | H07 | 方針採用 | [本人が感じた匂い・味・触感など、映像・音だけで伝わりにくい感覚は短い文章やマークでもプレイヤーに伝える。内心・感覚の真の状態と認識…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L38) |
| HL-F28 | H05 | 方針採用 | [物などに対して対象と目的を指定するとリヴは自身の身体・状況に合わせて操作する。必要に応じてプレイヤーが細かな操作を直接行うことも可…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L39) |
| HL-F29 | H05 | 方針採用 | [行動結果はプレイヤーの操作技術とリヴの技能・身体能力・体調・状況の両方によって決まる。委任時も同じ世界・身体の成立条件を適用し、専…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L40) |
| HL-F30 | H05 | 方針採用 | [食事・入浴・着替え等の生活行動は実際に成立し、観察できる。必要なら時間の省略も可能にするが、消費資源・時間・体調・結果を省略によっ…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L41) |
| HL-F31 | H01 | 方針採用 | [栄養・睡眠・衛生など内部は細かく扱い、普段の表示は簡潔にする。必要な状態は追加詳細を開く。実際の生活・身体・気分に影響が現れるよう…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L42) |
| HL-F32 | H01 | 方針採用 | [味・食感・好み・体調・経験によって個体の食事の満足感や食べる物の選択が変わる。栄養や空腹の値だけで食事を評価しない](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L43) |
| HL-F33 | H01 | 方針採用 | [身体と精神の疲労を区別し、動き・集中・気分・休み方などに反映する。短時間の行動余力と蓄積する状態も区別する](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L44) |
| HL-F34 | H02 | 方針採用 | [成長・加齢・各ライフステージによって外見だけでなく、身体・感覚・能力・学習・社会的役割にも自然な変化が生じる。序章で決定した成長・…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L45) |
| HL-F35 | H02 | 方針採用 | [視力・聴力・身体機能等の個体差を表現し、補助具、利用できる環境、周囲の支援により日常の活動や参加を可能にする。具体的な身体機能の表…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L46) |
| HL-F36 | H07 | 方針採用 | [個体の声質、年齢、個性、感情に応じて声と話し方が変化する。個体の同一性を保ちながら成長・加齢と状態を反映させる。音声合成方式・利用…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L47) |
| HL-F37 | H07 | 方針採用 | [世界に複数の言語があり、個体が生活・学習によって話せる・理解できるようになる。言語の存在・知識・技能に差がある。翻訳手段、言語一覧…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L48) |
| HL-F38 | H07 | 方針採用 | [未習得の言語は本人の理解度に応じて一部だけ理解し、通訳・翻訳機器・学習で補う。翻訳結果と元の発話・理解済みの情報を区別する](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L50) |
| HL-F39 | H04 | 方針採用 | [個体の知識は育った環境・学習・体験を通して形成される。知らない物や場所などは調べる・観察する・教わるなどで知識を得られる](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L51) |
| HL-F40 | H03 | 方針採用 | [世界で起きた事実と個体の推測・信念を区別し、誤解や思い込みも新しい証拠・経験で修正できる。個体の状態や経験から反応が異なりうる](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L52) |
| HL-F41 | H04 | 方針採用 | [プレイヤーだけでなくリヴも知識・目的・素材・試行錯誤を利用して新しいものの発明や改良を行える。既存のレシピ一覧を発見するだけとせず…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L53) |
| HL-F42 | H04 | 方針採用 | [発明・技術は教える・出版する・販売する等の世界内の伝達を通じて広がる。発明が存在することと、それぞれのリヴが知り実行できることを分…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L54) |
| HL-F43 | H03 | 方針採用 | [現在の状態に加え人生の年表・成長グラフ・思い出・関係の記録を閲覧できる。世界の事実と本人の経験・記録およびプレイヤーの閲覧履歴を分…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L55) |
| HL-F44 | H03 | 方針採用 | [操作先を別のリヴに移しても、過去に操作したリヴの人生をプレイヤーの記録として閲覧できる。ただし新しいリヴの知識・技能・記憶に自動的…](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L56) |
| HL-F45 | H05 | 方針決定 | [生活時間・動作時間の分離](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L139) |
| HL-F46 | H05 | 方針決定 | [生活行動の実演と省略](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L157) |
| HL-F47 | H05 | 方針決定 | [省略中の出来事と割込み](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L170) |
| HL-F48 | H01 | 方針決定 | [長期の体型変化とゲーム性](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L187) |
| HL-F49 | H01 | 方針決定 | [個体の成長目標と計画](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L199) |
| HL-F50 | H01 | 方針決定 | [体型・成長の可視化](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L205) |
| HL-F51 | H01 | 方針決定 | [負傷後の機能回復と長期影響](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L218) |
| HL-F52 | H06 | 方針決定 | [髪型の希望指定と直接操作](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L225) |
| HL-F53 | H06 | 方針決定 | [髪型の仕上がりと美容技能](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L231) |
| HL-F54 | H06 | 方針決定 | [身だしなみと日常状態](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L237) |
| HL-F55 | H06 | 方針決定 | [髪・体毛の成長のペース](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L243) |
| HL-F56 | H06 | 方針決定 | [衣服の使用・手入れ](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L249) |
| HL-F57 | H06 | 方針決定 | [服装選択とプレイヤー指定](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L255) |
| HL-F58 | H06 | 方針決定 | [衣服の自由設計とディテール編集](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L261) |
| HL-F59 | H06 | 方針決定 | [靴・装身具・眼鏡等の自由設計](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L268) |
| HL-F60 | H06 | 方針決定 | [自律創作・服飾文化と流行](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L275) |
| HL-F61 | H06 | 方針決定 | [化粧・ネイル・タトゥーと自由編集](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L282) |
| HL-F62 | H05 | 方針決定 | [全身自動制御と部位別の直接操作](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L289) |
| HL-F63 | H04 | 方針決定 | [未知の物の理解・試行・学習](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L296) |
| HL-F64 | H05 | 方針決定 | [複数リヴの協力・役割と身体動作](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L303) |
| HL-F65 | H04 | 方針決定 | [動作の習熟と自然な改善](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L310) |
| HL-F66 | H03 | 方針決定 | [習慣化と状況による再判断](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L316) |
| HL-F67 | H02 | 方針決定 | [成長の個体差と生活環境](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L322) |
| HL-F68 | H02 | 方針決定 | [発達・経験・支援と社会的な行動範囲](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L328) |
| HL-F69 | H02 | 方針決定 | [加齢・機能差・経験による補完](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L335) |
| HL-F70 | H02 | 方針決定 | [親の特徴と兄弟姉妹の個体差](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L341) |
| HL-F71 | H03 | 方針決定 | [家庭・地域・教育・経験から文化を学ぶ](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L347) |
| HL-F72 | H02 | 方針決定 | [寿命・健康・世界設定](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L353) |
| HL-F73 | H02 | 方針決定 | [人生終了後の関係・社会・財産・記録](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L359) |
| HL-F74 | H08 | 方針決定 | [家庭・保育・学校・地域の支援](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L366) |
| HL-F75 | H04 | 方針決定 | [実力・学歴・資格と取得過程](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L372) |
| HL-F76 | H04 | 方針決定 | [職業・仕事・事業の自律的な成立](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L378) |
| HL-F77 | H08 | 方針決定 | [働き方と生活のバランス](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L384) |
| HL-F78 | H08 | 方針決定 | [個体別の家計・資産・生活計画](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L390) |
| HL-F79 | H08 | 方針決定 | [住まいの選択・同居・引っ越し](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L396) |
| HL-F80 | H03 | 方針決定 | [趣味・余暇・活動仲間](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L402) |
| HL-F81 | H03 | 方針決定 | [意見・利害の対立と対応](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L408) |
| HL-F82 | H05 | 方針決定 | [緊急時の認識・判断・協力](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L414) |
| HL-F83 | H05 | 方針決定 | [移動手段・経路の選択と再判断](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L420) |
| HL-F84 | H03 | 方針決定 | [情報収集・情報源と個体別の知識](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L426) |
| HL-F85 | H03 | 方針決定 | [個人関係・集団別の評判・知名度](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L432) |
| HL-F86 | H03 | 方針決定 | [社会への自律参加と制度・文化の変化](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L438) |
| HL-F87 | H03 | 方針決定 | [自分のリヴの個性・能力・変化の表示](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L444) |
| HL-F88 | H03 | 方針決定 | [開始時の個性調整と人生による変化](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L450) |
| HL-F89 | H03 | 方針決定 | [本人とプレイヤーの予定・約束・計画](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L456) |
| HL-F90 | H09 | 方針決定 | [自由な人生と必要時の案内・練習](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L462) |
| HL-F91 | H09 | 方針決定 | [セーブ・ロードと人生のやり直し](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L468) |
| HL-F92 | H09 | 方針決定 | [PCの入力機器と操作補助](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L474) |
| HL-F93 | H05 | 方針決定 | [身体・注意力・状況による同時行動](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L480) |
| HL-F94 | H03 | 方針決定 | [内心と外に表す感情の差](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L486) |
| HL-F95 | H03 | 方針決定 | [複数感情の共存・理由・葛藤](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L492) |
| HL-F96 | H07 | 方針決定 | [非言語の意思伝達と受け手の解釈](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L498) |
| HL-F97 | H09 | 方針決定 | [オフラインの基本体験とオンライン機能](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L504) |
| HL-F98 | H09 | 方針決定 | [個人ホストと専用サーバー](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L510) |
| HL-F99 | H09 | 方針決定 | [通常の人生と世界管理・サンドボックス](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L516) |
| HL-F100 | H04 | 方針決定 | [創作品の設計図共有と世界内での再制作](https://github.com/mereep11001zzz-sketch/livs/blob/0f8be70986cc7e1a36484c093faf5d15775f1ba1/docs/design/01-human-liv-life-foundations.md#L522) |

| HL-F101 | H08 | 方針決定 | [個人資産と共同家計](../01-human-liv-life-foundations.md#hl-f101個人資産と共同家計2026-12-24-0524-jst-決定) |

| HL-F102 | H08 | 方針決定 | [家庭内の役割分担と再相談](../01-human-liv-life-foundations.md#hl-f102家庭内の役割分担と再相談2026-12-24-0553-jst-決定) |

| HL-F103 | H08 | 方針決定 | [仕事内容・報酬・条件交渉](../01-human-liv-life-foundations.md#hl-f103仕事内容報酬条件交渉2026-12-24-0607-jst-決定) |

| HL-F104 | H08 | 方針決定 | [応募・採用・依頼獲得・独立](../01-human-liv-life-foundations.md#hl-f104応募採用依頼獲得独立2026-12-24-0608-jst-決定) |

| HL-F105 | H08 | 方針決定 | [店舗・事業の自己管理と委任](../01-human-liv-life-foundations.md#hl-f105店舗事業の自己管理と委任2026-12-24-0615-jst-決定) |

| HL-F106 | H08 | 方針決定 | [商品・サービスの価格形成と提示価格](../01-human-liv-life-foundations.md#hl-f106商品サービスの価格形成と提示価格2026-12-24-0623-jst-決定) |

| HL-F107 | H08 | 方針決定 | [地域別架空通貨と両替](../01-human-liv-life-foundations.md#hl-f107地域別架空通貨と両替2026-12-24-0624-jst-決定) |

| HL-F108 | H08 | 方針決定 | [現金・口座・カード・電子決済](../01-human-liv-life-foundations.md#hl-f108現金口座カード電子決済2026-12-24-0626-jst-決定) |

| HL-F109 | H08 | 方針決定 | [借入・ローン・返済と延滞](../01-human-liv-life-foundations.md#hl-f109借入ローン返済と延滞2026-12-24-0627-jst-決定) |

| HL-F110 | H08 | 方針決定 | [税・保険・給付・公共サービスと変化する制度](../01-human-liv-life-foundations.md#hl-f110税保険給付公共サービスと変化する制度2026-12-24-0633-jst-決定) |

| HL-F111 | H08 | 方針決定 | [所有・共同所有・貸借・利用権](../01-human-liv-life-foundations.md#hl-f111所有共同所有貸借利用権2026-12-24-0639-jst-決定) |

| HL-F112 | H09 | 方針決定 | [別世界への参加と人生の分離](../01-human-liv-life-foundations.md#hl-f112別世界への参加と人生の分離2026-12-24-0646-jst-決定) |

| HL-F113 | H09 | 方針決定 | [複数人の開始関係と組合せ候補](../01-human-liv-life-foundations.md#hl-f113複数人の開始関係と組合せ候補2026-12-24-0647-jst-決定) |

| HL-F114 | H09 | 方針決定 | [世界設定の途中変更と合意](../01-human-liv-life-foundations.md#hl-f114世界設定の途中変更と合意2026-12-24-0649-jst-決定) |

| HL-F115 | H09 | 方針決定 | [自動/手動保存・復旧と共有世界の巻き戻し](../01-human-liv-life-foundations.md#hl-f115自動手動保存復旧と共有世界の巻き戻し2026-12-24-0708-jst-決定) |

## 次工程の条件
- 115件全てを9領域に一次分類（重複・欠落なし）。相互依存を省略しない。具体データ定義、図版同一性・寸法・判断閾値、実際の試験手順と出力を各領域に埋める。体験の実現条件を満たす設計と実制作の合格は別。
- 既存SA01〜18のうちSA01の採用原画以外、実体の合格は未確認。四面・局所・断面は同一の独立新規原本で照合し、旧/外部モデル流用不可。各図版を実ゲームの状態・行為・出力に関連付けてからCodex Cloud制作段階に渡す。
- これまでの質問への回答とそのGitHub保存を正本にし、合意済みの部分を再質問しない。実質的な未決事項のみ質問、設計制作と検証は自動で継続。次に共有するのは、これらの領域をつなぐ実装・データ・検証の具体仕様と不足資料。

## 03:07 H01/H03/H04/H05/H07/H09の共通行動・記録契約
[行動契約R01](../human-liv-action-contract-r01/README.md) を参照。同じ目的を個体別の身体/知識/価値観で計画し、共通の制約で実行・中断・記録する12データ境界と状態遷移31人工試験・15実ゲーム試験。外見/身体・自律・物体・社会・保存との接点を明示し、制作やゲームの合格とは区別。

## 05:37 H08/H09 生活の資産と共同家計
[実帳簿の設計検証](../human-liv-social-ledger-r01/README.md)：HL-F101、19データ契約・24実ゲーム試験、SQLite独立40/40と10再実行一致、UI3画面。役割分担未決、経済制度・実ゲームは未実施。

## 05:50 101項目の受入れ台帳
[115件の個別試験・比較・証拠・未達理由](../human-liv-game-acceptance-r01/acceptance.csv)。すべて未実施。既存設計証拠を同一ビルドの確認へ接続するための索引。造形・ゲーム・閾値の未確定は維持。

## 06:06 H03/H05/H08 家庭内役割分担
[家庭分担R01](../human-liv-household-allocation-r01/README.md)：HL-F102の9条件、35/35、総当たり25,201候補照合。提案は当事者合意まで未確定。実ゲームは未実施。

## 06:23 H04/H08 報酬・雇用契約・事業経営
[契約R01](../human-liv-business-contract-r01/README.md)：HL-F103〜105、人工6報酬条件・31イベント68/68。20契約/24実ゲーム試験。経済・価格採用値や実ゲームは未達。

## 06:38 H08/H09 市場・地域通貨と決済
[人工市場/通貨R01](../human-liv-market-currency-r01/README.md)：HL-F106〜108、320市場33/33、20契約/25ゲーム試験。経済形成/実ゲーム未合格。

## 06:53 H09 マルチ参加・世界設定合意
[ローカル通信R01](../human-liv-multiplayer-entry-r01/README.md)：HL-F112〜114。53/53、5反復、候補組合せ・全員合意・切断/再参加・世界分離/設定版の独立検証。20契約/24実ゲーム試験。実ゲーム・外部通信未合格。
