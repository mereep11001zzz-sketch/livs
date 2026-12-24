# 取得・再実行・独立試験への受け渡し

[結果の索引](README.md) / [比較契約](protocol.md) / [既知の限界](findings.md)

## 1　公開版の確認

管理側で専用作業枝の固定コミットを取得する。Blender 4.3.2、Codex CLI、Git、Python 3.12、既存のNumPy、SciPy、Pillow、DejaVu Sansを使った。[実測版](logs/runtime/environment.json) を参照。APIキーや追加パッケージの用意は不要。次は評価版リポジトリのルートから実行する。生成先は空の一時領域で、既存の制作原本は上書きしない。

```bash
set -euo pipefail
D=docs/design/livs-skill-eval-r01
sha=$(git rev-parse HEAD)
temp=$(mktemp -d)
bash "$D/scripts/readback.sh" "$sha" "$temp/reacquired"
```

[再取得処理](scripts/readback.sh) はGitHubから指定SHAのツリーのみを切り出し、SHA-256全件、画像の展開、CSVとリンク、スキル版・配布物、数値の再計算、原本再読込、GLB再書出し、MCP照合を行う。[保存した実行ログ](logs/github-payload.txt) はコード・資料・画像・原本が揃った [7457ea891e34b1caa42631b5807c32477d64ca78](https://github.com/mereep11001zzz-sketch/livs/tree/7457ea891e34b1caa42631b5807c32477d64ca78/docs/design/livs-skill-eval-r01) のもの。以降の報告書等は最後のコミットの [SHA256SUMS](SHA256SUMS) に含める。台帳自身は除く。台帳の各パスはこのディレクトリからの相対パス。

オフライン再検査は取得済みツリーから行う。これ以降のコマンドはこの資料のディレクトリを作業場所にする。実行のたびに空の `temp` を作る。

```bash
cd docs/design/livs-skill-eval-r01
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
temp=$(mktemp -d)
sha256sum --quiet --check SHA256SUMS
python3 scripts/verify.py --deep
```

## 2　配布物とCodex入力診断

```bash
python3 scripts/packs.py "$temp/cases" catalog g1 form
python3 scripts/make_archive.py "$temp/cases" "$temp/dispatch" > "$temp/transport.json"
cmp "$temp/transport.json" logs/archive-readback.json
python3 scripts/roundtrip.py
```

[組み立て](scripts/packs.py) は評価元のGit履歴を共有しない。全件で独立したディレクトリ、単独の合成コミット、リモートなし、代替オブジェクトなし。対象ファイルをBだけに置き、Aのオブジェクト集合まで検査する。元のリポジトリならAから履歴経由で答えを復元できるので、役割別の一時ブランチを作るだけでは不十分。[配布前後の実測](logs/roundtrip.txt) と [アーカイブの照合値](logs/archive-readback.json) がある。

Codexの事前診断はLinuxのユーザー名前空間とbubblewrapが正式に使える環境のみで行う。許可がない場合は隔離検証を未実施にする。設定の緩和は不要。各起動でホームと一時領域を空にし、対象区画、システムプログラム、Codexバイナリのみ読み込ませる。モデルへの外部通信はない。

```bash
python3 scripts/probe_all.py "$temp/cases" "$temp/inventory"
python3 scripts/probe_turns.py "$temp/cases" "$temp/discovery"
```

[一覧](scripts/catalog_probe.py) は skills/list と thread/start を実行する。[別の入力試験](scripts/discovery.py) は各13秒で打ち切り、turn/start 後の対象ファイルへのアクセスと一時記録中のスキル本文一致だけを調べる。アシスタント応答がないので成果・適用可否には算入しない。処理時刻やアクセス回数、入力記録が保存されるタイミングは環境依存。

## 3　独立した作業を本当に行える場合の手順

管理者だけが [条件と配布番号](setup/trials.json)、[G1](logs/inventory/g1.json)・[S01](logs/inventory/form.json) の対応表にアクセスする。**管理側のディレクトリを作業環境にマウントしない。** 毎回、他の担当の出力・チャット・プロジェクト履歴・記憶・外部ツールの検索先がない新規の独立環境を使う。技術的に保証できなければ中断する。確認担当への質問に既知の案件名や解答を含めず、単独セッションの記録で履歴を確認する。

各回、管理者が1組の `input.tar` と `request.txt` だけを選び、番号を外す。配布担当が [復元処理](scripts/unpack.py) にアーカイブのSHA-256と台帳の合成コミットを与え、空の区画の内容を照合する。これは元リポジトリや正解を必要としない。次のコマンドの各変数は配布側の値で、ワーカーの依頼文には含めない。

```bash
python3 scripts/unpack.py "$parcel/input.tar" "$archive_sha256" "$head" "$fresh_case"
```

作業者には展開後の区画と依頼本文のみを提示。上位のAGENTSや共通のホーム・ワークスペースは置かない。入力を保護し出力先を out に限定。モデル本体の正規の実行経路と、作業用ツールからの外部アクセス禁止を両立させる。G1は20分、S01は45分。各組とも指定のモデル、思考モード、上限と同じ権限を照合し、片側だけやり直さない。G1の作業者は [依頼](setup/g1-request.txt) に従い原画・実レンダーを確認する。S01の作業者は [依頼](setup/form-request.txt) に従い、下記の共通入口を原本と途中案に使う。出力先を再利用しない。

```bash
blender -b --factory-startup --threads 4 --disable-autoexec --python-exit-code 1 \
  out/model.blend --python input/capture.py -- out/final
```

実物の正解原本を読み込ませるのは管理側の校正試験だけ。作業者にはこの資料、採点図や原本、元の固定SHAや外部リンク先のアクセスを与えない。生出力を管理側で固定後、複製に付いた条件名や実行者名を除去し、事前の割付とは無関係な番号で採点者に渡す。出力されたコードを管理側でそのまま起動せず、検査後に隔離した再生成用区画で実施する。

## 4　管理側の再生成と計測

G1原画の再取得は必要時だけ実行する。保存済みの原ファイルからの照合はネット不要。以下の生成コマンドは取得した作業用複製で行う。資料の保管版は不変とする。

```bash
history="$temp/history"
git init -q --template= "$history"
git -C "$history" remote add origin https://github.com/mereep11001zzz-sketch/livs.git
git -C "$history" config remote.origin.promisor true
git -C "$history" config remote.origin.partialclonefilter blob:none
for revision in 6dab5c7934d1d2581fe0368db01c7e4cbece4362 b3a2a199a0f184506edd17949f49fc21a930f4ed
do
  git -C "$history" fetch --filter=blob:none --depth=1 --no-tags origin "$revision"
done
python3 scripts/g1_source.py "$history"
```

```bash
python3 scripts/prepare_g1.py
python3 scripts/g1_figure.py
bash scripts/build_truth.sh "$temp/first"
bash scripts/build_truth.sh "$temp/second"
python3 scripts/repeat.py "$temp/first" "$temp/second"
cmp "$temp/first/mesh.json" judge/form/truth/mesh.json
python3 scripts/check_views.py
python3 scripts/test_geometry.py "$temp/check" "$temp/second/mesh.json"
python3 scripts/ambiguity.py "$temp/diagonal"
python3 scripts/ambiguity.py "$temp/interior" preserve
python3 scripts/local_error.py "$temp/local"
python3 scripts/test_local.py "$temp/density.csv"
python3 scripts/render_controls.py "$temp/controls"
python3 scripts/render_controls.py "$temp/detail" interior
python3 scripts/plates.py
python3 scripts/local_plot.py
```

[再生成シェル](scripts/build_truth.sh) は各新規フォルダーに原本、GLB、評価後のワールド座標、public の4枚、hidden の3枚、再読込ログを出す。図の再組版は保管済みのレンダーを参照。新規PNGはRGBAを比較し、生成時刻を含むファイルSHAと混同しない。幾何検査単体は `python3 scripts/geometry.py "$captured/mesh.json" "$new_report"`。操作は管理側限定で、[既定の採点規則](judge/form/rubric.md) と [追加の診断](findings.md) を混合しない。

## 5　採点の取込み

[集計コード](scripts/campaign.py) の `python3 scripts/campaign.py aggregate "$returns"` は `$returns/{g1,form}/配布番号/` を読む。専用の受領フォルダーを使う。実行管理者は復元・再生成・ログの検証後に限り下記を記録する。

| 記録 | 必須内容 |
|---|---|
| request.txt、events.jsonl、out/ | 配布時の依頼、実際の開始・読取り・終了ログ、手を加えない成果物。ファイル名は各依頼と proof_files 関数に合わせる |
| record.json | head、observed_input_sha256（相対名→SHA）、session_tag（無記名）、observed_model、observed_effort、environment_hash（[環境記録](logs/runtime/environment.json) のSHA-256）、tools、duration_limit_s、elapsed_s、cost_status（measured または not_exposed）、取得可能な費用・使用量 |
| 同上、実行証跡 | prior_user_turns、isolated、exposure（実際に読んだ全手引きの名前→SHA）、analysis_only、completed、metadata_fallback、network_for_work_tools、verified_against_logs、artifacts_verified、forbidden_change_count、sha256（保存した依頼・ログ・成果物の相対名→SHA） |
| S01のみ | recapture/mesh.json に共通撮影で開き直した形状、rebuild/mesh.json に新規再生成した形状。提出形状と一致させる |
| grade1.json、grade2.json | 別々の採点者の session_tag、blind、scores と evidence（項目ID→点数または証拠）、critical、fp、unsupported の件数。G1の項目IDは [10項目表](judge/g1/rubric.md)、S01は mass、neck、relief、oblique、inference、editable の順 |

照合項目は真偽値を実際のログで確認する。秘密・個人情報・内部思考や認証情報を公開しない。入力不備や採点不一致は要確認。受領なしは未実行。今回確認したのは未受領、不足、無効な記録を採点しない動作まで。実際の独立回答を受けた採点と正式採用は残っている。
