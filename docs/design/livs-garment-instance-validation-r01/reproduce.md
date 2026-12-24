# 一着の状態・型紙・形状を再確認する

[レビュー](README.md) ・ [試験の範囲](scope.md) ・ [入力SHA-256](sources.sha256) ・ [成果物SHA-256](SHA256SUMS) ・ [取得・実行記録](evidence/github-readback.log)

## 入口

`mereep11001zzz-sketch/livs` のルートから、各例を個別に実行する。出力先には存在しないディレクトリを指定。公開済みの原本、保存データには書き込まない。

```bash
cd docs/design/livs-garment-instance-validation-r01
tmp=$(mktemp -d)
bash run.sh verify "$tmp/read"
bash run.sh core "$tmp/core"
bash run.sh all "$tmp/all"
```

3行は独立。`verify` は保存済みのハッシュ、73操作と4保存点の再生、改衣後の再着用、全型紙、別の空シーンからの再生成、全原本の再読込、断面再測定、MCP検品、画像復号を行う。競合と強制終了の新規実行は `core` と `all` が担当。`core` はBlenderなしでSQLite・型紙の実験をやり直す。`all` はさらに3D原本の独立生成を2回実行し、レンダー、図版、全判定を作り直す。結果は出力先の `evidence`、実行記録は `logs` に残る。判定が外れると非ゼロで終了する。

[一括再実行ログ](evidence/full-rerun.log) と [2回の照合結果](evidence/repeat-comparison.json) を保存した。上の `all` が完了した後、同じディレクトリで `python3 -B compare.py "$tmp/all" "$tmp/comparison.json"` を実行すると、4保存点の論理状態、型紙・形状・断面記録、全画像のRGBAを比較できる。同一Cloudでの再実行では実レンダー22枚と図6枚の全画素が一致した。別マシンでの同一性は未確認。競合の勝者は一部変わったが、引渡し数と残高はどちらも各回で整合。

### GitHub固定版を再取得する場合

```bash
cd docs/design/livs-garment-instance-validation-r01
tmp=$(mktemp -d)
bash readback.sh "$(git rev-parse HEAD)" "$tmp/from-github" verify
```

GitHubに保存済みの対象コミットで実行する。`readback.sh` は新しいGitリポジトリを作り、指定SHAと必要なファイルだけを取得する。HEAD照合、マニフェスト全行と追跡数、検証後の未変更を確認する。オンライン接続が要るのは再取得時のみ。[実験本体の固定点](https://github.com/mereep11001zzz-sketch/livs/tree/2a9d63577aa4ff8b3d2f1697e47bf81cbbf9d23f/docs/design/livs-garment-instance-validation-r01) の取得記録は[ここ](evidence/github-readback.log)に保存。この記録とレビュー文の追加は後続コミット。同じコミットのハッシュをその中に自己記載しない。

### 一着を試す最小例

```bash
cd docs/design/livs-garment-instance-validation-r01
tmp=$(mktemp -d)
db="$tmp/example.sqlite"
python3 -B wardrobe.py "$db" init
python3 -B wardrobe.py "$db" select
python3 -B wardrobe.py "$db" select G01
python3 -B wardrobe.py "$db" send '{"id":"pick","world":"W","actor":"A","mode":"direct","op":"buy","item":"G01","rev":0,"path":"direct","wallet":"A-Y","consent":true,"amount":60}'
python3 -B wardrobe.py "$db" send '{"id":"wear","world":"W","actor":"A","mode":"direct","op":"wear","item":"G01","rev":1,"layer":0}'
python3 -B wardrobe.py "$db" send '{"id":"advance","world":"W","actor":"A","mode":"direct","op":"step","minutes":1451}'
python3 -B wardrobe.py "$db" backup "$tmp/continued.sqlite"
python3 -B wardrobe.py "$tmp/continued.sqlite" verify
python3 -B wardrobe.py "$tmp/continued.sqlite" show
```

[この例の出力](evidence/example.log)も保管した。成功は `ok=true`、拒否は `ok=false` と理由。`show` の `item` から現在の `rev` を読む。設計は `design.id`、一着の構造は `version(item,edition)`、状態の競合検査は `item.rev`、操作の同一性は `history.command`。`G01-4.blend` は G01 の構造第4版。`G04-1.blend` は同じ設計 D.4 から新調した G04 の初版。実操作の全入力は [requests.jsonl](evidence/requests.jsonl) の `request`。他者が使用中の物や旧版を指定した場合の理由も同じ行の `result` にある。

## 判定を固定した順序

| 固定点 | 用途 |
|---|---|
| [be44d28285f9eda956c8aa6e348e8a016d9ce785](https://github.com/mereep11001zzz-sketch/livs/commit/be44d28285f9eda956c8aa6e348e8a016d9ce785) | 設計起点。進行中の設計枝や別担当の造形を取り込まない |
| [295c75e8](https://github.com/mereep11001zzz-sketch/livs/commit/295c75e8356734503c5e20fe17cc1ba44b19dbaf) | [初期判定](criteria.md)と[台帳](cases.csv) |
| [e62bcdb6](https://github.com/mereep11001zzz-sketch/livs/commit/e62bcdb68c9dcbdb4ffbdf7fa35c8de55567c924) | 本人指示で試験前に[範囲限定](scope.csv)。run 24、limited 6、hold 2 |
| [dc209113](https://github.com/mereep11001zzz-sketch/livs/commit/dc20911346ca2eaa4395c1d233426a745cb4ba96) | SQLiteと型紙・二層の保存点 |
| [30a7c365](https://github.com/mereep11001zzz-sketch/livs/commit/30a7c365b3d682f9149369046ae9710aad32c25d) | 新作の編集原本と再読込計測 |
| [32dd8da1](https://github.com/mereep11001zzz-sketch/livs/commit/32dd8da1679c1f74ada3086de64496f6e1a155d1) | 当初30件の観測と[着直しの追加条件](review-criteria.md)。覆い代の修正前 |

初回の袖口の誤判定を再現する場合、新しく取得した `32dd8da1679c1f74ada3086de64496f6e1a155d1` の検証ディレクトリへ現版の `rewear.py` だけをコピーし、そこから `python3 -B rewear.py evidence "$tmp/old" "$tmp/old.json" --prior` を実行。入力DBと当時の `pattern.py` を使い、[修正前応答](evidence/before-fit.json)と比較する。旧判定を現行コードの模倣で作らない。

## 衣服と既存の状態記録

- [服の正本](../human-liv-cloth-quant-r02/README.md) の HL-F56〜58 を中心に、[時間](../06-continuity.md)、[共通行動](../human-liv-action-contract-r01/README.md)、[家計・取引](../human-liv-social-ledger-r01/README.md)、[市場](../human-liv-market-currency-r01/README.md)、[事業](../human-liv-business-contract-r01/README.md) の該当部分を参照。[店舗](../livs-store-service-r01/README.md)の実物と一覧は同じ `selectable` を使う。[ブランド](../livs-brand-creator-r01/README.md)とアテンド部分の拡張は保留。
- [contracts.py](contracts.py) が固定SHA-256を検査し、実際の家計 `schema.sql` に[実物表](schema.sql)を追加する。既存スクリプトには読込時の出力処理があるため、検査済みソースから使う関数定義だけを抽出。`invariant`、`visible_accounts`、`electronic`、`buy_y`、`money`、`allowed`、`capacity`、`step`、`digest` 等を実際に呼ぶ。[対応表](evidence/contract-subsets.json)は利用した部分を示す。元の単独試験を全て再実行した扱いにはしない。エンジンのセーブ形式は変更していない。
- [wardrobe.py](wardrobe.py) は1世界1時計の人工設定。1分で人工動作時計5秒、全員退出時は進行しない。把持条件は40 mmと乾燥時質量による単純検査。内外二層と外側からの脱衣は今回の上衣用の操作条件。着脱動作やリグは含まない。試着は一時的な占有で、所有や常時着用を移さない。接客、認証、自由会話、経済シミュレーションは行わない。
- 1命令を `BEGIN IMMEDIATE` で直列化。失敗は `SAVEPOINT` で業務表を戻して理由を記録。同じ命令ID・同じ内容は元の応答を返し、改変再送は拒否して履歴を上書きしない。73試行のうち同一IDの再送と改変再送を各1回含み、固有の記録は71件。成功のほか失敗も含む。本人指定と委任で同じ権限条件を通す。人工の個体IDは認証済みと仮定した。
- 一着は必ず一つの所在を持つ。着用中は `UNIQUE(wearer,layer)`、試用・洗濯・修理は専用の占有表を持つ。1分ごとに着用した服の汚れと摩耗を1増やす。洗濯12分、乾燥10分、修理6分は人工条件。消耗品は開始時に1つ消費する。修理中断で経過時間と糸を戻さない。手直しは変更部品あたり2分、裁断と完了を一括確定し、制作途中の分割保存や身体負荷は未実装。
- 実行中はSQLite WALと `synchronous=FULL`。保存は `Connection.backup` を使い、配布用コピーを単一DBにする。稼働中のWAL本体を単純コピーしない。2つの新規プロセスで同一試料から主試験を実行し、20表の全行を整列して論理ハッシュを比較。故障注入は子プロセスのみ。OSの電源断、ストレージ破損、分散同期の保証は含まない。

| 実行箇所 | 証拠と対照 |
|---|---|
| [状態試験](test_wardrobe.py) | [観測値](evidence/wardrobe.json) ・ [全行動](evidence/requests.jsonl) ・ [時系列](evidence/timeline.csv) ・ [実行ログ](evidence/transactions.log) |
| 同一品を2プロセスから操作 | [10組の実測](evidence/races.json)。両者がDBを開いた後に同時解放し、各回とも引渡し1、版競合拒否1。勝者は固定しない |
| 中断と再送 | [実際の子の終了記録](evidence/failures-injected.json)。引落後71、所有移動後72、裁断後74は未確定で全表が元に戻る。確定後73は受取と新調の両方で再送後の重複なし |
| 保存点 | [全員退出](evidence/paused.sqlite) ・ [二層](evidence/layered.sqlite) ・ [洗濯途中](evidence/washing.sqlite) ・ [加工と新調後](evidence/final.sqlite) ・ [着直し](evidence/rewear/pair.sqlite) |
| [再生](replay.py) | [4地点の論理ハッシュ](evidence/replay.json)。洗濯途中から別DBで同一の続き、新規スキーマ番号777を付けた隔離コピーの読込拒否も検査 |

## 型紙、材質、原本

[pattern.py](pattern.py) で14枚の矩形を作り、隣り合う辺を角で分割。向き、両端、長さ、重複、開口の閉じ方を調べる。欠落、同じ辺の二重使用、向き、長さ、首の塞がりをそれぞれ単独で崩して拒否した。[判定コード](test_pattern.py) ・ [寸法対照](evidence/patterns.json) ・ [実行ログ](evidence/patterns.log)。

計量単位は mm と mm²。分類は正面から見た図の左 L、右 R。+X が図の右、+Y が奥、+Z が上。各パネルの `p` は3D基点、`u` と `v` は横糸・縦糸方向の辺ベクトル。`reverse` は面の順序。`net.edges` と `net.seams` は分割辺と逆向きの縫合相手。完成線の外側に各辺10 mmを加算し、縫い代と折返しは完成幅に加えない。首・裾・両袖口は開口、留め具なし。地の目を変えず矩形を切り詰めるか、足りない部品を丸ごと新裁ちする。裁断ロス0、回収した端布の再利用なし。反物の幅、取り都合、角の処理や針の強度は未検証。

| 人工試料 | 面密度 | 厚み | D.1 と同寸の無地換算質量 |
|---|---:|---:|---:|
| C1 | 230 g/m² | 0.84 mm | 263.672 g |
| L2 | 160 g/m² | 0.52 mm | 183.424 g |

`面密度 × 縫い代込み裁ち面積` をmgに丸めた値。P04は数値対照で、印を変えても同じ物性、同じ面積と接続、同じ構造検査結果を保つ。品質の範囲は部品と縫合の成立まで。染料や糸の質量、縦横の伸び、曲げ、せん断、摩擦、吸水、肌への刺激、実際の縫製品質は今回測っていない。

[atelier.py](atelier.py) は空シーンごとに原本を新規作成。1 Blender単位=1 m、20 mm格子、共有境界頂点、部品別頂点グループ、面の `piece` 属性、UV、材質ノード、編集用の `*.pattern.json` テキストを保持する。頂点グループ `all-boundaries` は開口を含む。点線は別曲線の縫合位置ガイド、袖や裾の色帯は同じ面への表示。厚みは両側へ等しくSolidifyで与えた。`layers_cut.png` は保存済みの原本から表示時だけ外衣の片側を隠した。ゲーム内の操作画面ではない。

- [実物の原本](art) はG01の4版とG02・G03・G04の各1版。[二層](art/layers.blend)と[局所負例](art/dent.blend)は検査専用で、新しい一着として登録しない。
- [生成時](art/built.json)と[再読込](art/reopened.json)を比較。全辺の向き、連結性、4開口、寸法、物体ID、版と素材、実座標・面・UVの署名を照合。再生成時の比較はこの内容に対して行う。`.blend` のファイルハッシュは保存版の同一性に使う。別保存でのバイナリ一致を再現条件としない。
- MCP の標準操作にはこの型紙の生成処理がないため、作成と断面測定は同梱の固定スクリプトで行う。リポジトリの `tools/cloud/mcp/server.py` を stdio で起動し、一時コピーを `inspect_approved` で[9点検品](evidence/mcp.json)。この操作はメッシュ名と頂点数の照合に限る。ツールの追加、任意実行API、常設登録は行っていない。
- [断面](section.py)は厚み付きの実メッシュ同士のY方向の交点を測る。初回の8 mmはもとの中立面での異常値で、厚みを含む治具との隙間とは異なる。[袖口](cuff.py)はG01第4版とG03初版をメモリ上で重ね、X=570 mmの袖内側から上下前後の4方向を測定。[着直し結果](evidence/after-fit.json)と[袖口の再読込記録](evidence/rewear/cuff.log)を照合。腕や手が実際に通るかは別に検証が必要。
- [原本検査](audit_art.py) ・ [観測値](evidence/blender.json) ・ [Blender実行ログ抜粋](evidence/blender.log) ・ [実レンダー](renders) ・ [比較図コード](figures.py)。図01は設計図、02と05は実レンダーの整列、03と04は実レンダーと測定図の併記、06は保存記録の図解。目視はレイアウトと限界のレビューだけに使用する。

## 実行環境と対象外

[実測環境](evidence/environment.json)はDebian 13、CPU枠4コア相当、メモリ上限16 GiB。GPUのデバイスは確認できず全レンダーはCycles CPU、4スレッド、900×720、48 samples、seed 104、デノイズなし。Python 3.12.14 / SQLite 3.53.1 / Blender 4.3.2 内蔵Python 3.13.5 / Pillow 13.0.0、画像の文字はインストール済みの Noto Sans CJK JP と DejaVu Sans Mono。外部ライブラリの追加・外部完成形状の利用・有料サービスなし。異なる版では形状署名やレイ交点の末尾、画像が異なる可能性がある。

使ったリポジトリ内の作業指針は [世界状態](../../../.agents/skills/livs-persistent-world-state/SKILL.md)、[行動](../../../.agents/skills/livs-autonomous-action/SKILL.md)、[衣服と型紙](../../../.agents/skills/livs-cloth-tailoring/SKILL.md)、[造形](../../../.agents/skills/livs-modeling-art-direction/SKILL.md)。指針の読取りで、独立セッションの効能比較を行っていない。正式採用は変更していない。

SQLiteの保存は[公式バックアップ資料](https://sqlite.org/backup.html)と[WALの扱い](https://sqlite.org/wal.html)、形状確認は [Blender 4.3 Object API](https://docs.blender.org/api/4.3/bpy.types.Object.html#bpy.types.Object.ray_cast) に対応。小さな非人体試験だけを実行した。動的な布と肌・髪の接触、人体フィット、画面上の直接操作、完全なセーブ形式、実機性能や独自ゲームへの統合は未検証。
