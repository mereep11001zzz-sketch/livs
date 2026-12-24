# 独立比較の契約と試行記録

[結果の索引](README.md) / [再現手順](reproduce.md) / [設計時の評価表](https://github.com/mereep11001zzz-sketch/livs/blob/bee18bc5a13252378fdc3b360b8a04b541db783c/docs/design/livs-skill-architecture-r01/skill-eval-cases.csv)

## 今回の境界

Codex Cloud で実測したのは、固定資料の取得と処理、空のチェックアウトからの配布検査、Codexへの入力、Blender原本と採点処理。G1を新たに造形したり、同じ担当がAとBを演じたりしていない。S01の正解と人工的な不良は計測器の試験用。G1の旧レビューを今回の担当の回答に数えない。

[環境](logs/runtime/environment.json) はDebian 13、CPU割り当て400000/100000、上限16 GiB、GPU機器なし。Blender 4.3.2、LIVS Blender MCP 0.2.0、C++ 14.2.0、Codex CLI 0.172.0-alpha.2。Python 3.12.14、NumPy・SciPy・Pillowの既存環境を利用した。版固定のBlender Pythonで造形・計測し、既存MCPの inspect_approved で別起動した。新規造形の任意処理はMCPの許可ツールにない。MCP自体は変更していない。

追加購入・新規依存・他者の完成モデル・重み・第三者推論サービスの利用なし。Cloudの利用料とトークン消費は確認できず、0円とも速度改善とも判定しない。処理時間は [Codexの記録](logs/inventory/catalog.probe.json) と [Blenderログ](logs/form/build1/known.txt) に分離した。モデル作業の経過時間は未測定。

## 三つの確認を分離

1. 既存12件の [Git blobとSHA-256](setup/skills.json) を事前の [形式検査記録](https://github.com/mereep11001zzz-sketch/livs/blob/bee18bc5a13252378fdc3b360b8a04b541db783c/docs/design/livs-skill-architecture-r01/static-validation-12.json) に照合。公式 app-server の skills/list を forceReload 付きで実行し、repoかつ enabled の実数を確認。thread/start では指定モデル名・思考設定を受理。モデル一覧には該当名がなく、応答の保証はない。
2. 発見試験は使い捨ての空ホームで行った。[公式の入力形式](https://learn.chatgpt.com/docs/app-server) の明示指定は名前と skill 項目を送付。名前なしには該当作業の短文だけを、非対象にはビルド用の整数計算を与えた。いずれも1件ずつ別のホーム・プロセス。各チェックアウトは読取専用。新規一時領域内の当該セッションに限り、公開済みの候補本文がそのまま入力に現れたか照合した。ファイルアクセスだけなら一覧作成でも生じる。作業側の選択・実使用は証明できない。
3. 効能試験には適格な独立モデル応答が必要。[履歴分離と疎通の記録](logs/runtime/attempts.json) を参照。履歴を渡さない指定の確認担当が、それまでの依頼を「LIVS スキル効能の独立A/B比較検証」と識別した。確認依頼に案件名やA/Bは含めていない。全会話を読めたとまでは断定しない。共有作業区画から他方の資料を実行基盤全体で遮断できた証拠もない。公式CLIの新規起動では [一語だけの疎通試験](logs/runtime/cli-readiness.jsonl) がプロキシ403の後HTTPSでも失敗した。[一時起動](https://learn.chatgpt.com/docs/non-interactive-mode) のオプションだけでは作業領域の分離も担保されない。モデル変更・制限迂回は行っていない。

| 独立した事前入力試験 | 明示指定 | 名前なし | 非対象 |
|---|---|---|---|
| G1 | [本文一致1](logs/discovery/g1-explicit.json) | [一致0](logs/discovery/g1-implicit.json) | [一致0](logs/discovery/g1-negative.json) |
| S01 | [本文一致1](logs/discovery/form-explicit.json) | [一致0](logs/discovery/form-implicit.json) | [一致0](logs/discovery/form-negative.json) |

全6試行はネットワーク経路なしで13秒後に中断。完了イベントはユーザー入力のみ。本文一致はCodex側の入力への展開であり、モデルがスキルを利用して回答できたかは不明。[先行4秒の試行](logs/discovery/initial-short-window.json) は記録不十分で6件に含めず保存した。そちらを不発と決めつけない。

## 事前に固定した比較

| 課題 | 全担当に配る手引き | B限定 | 固定依頼・上限 | 採点側 |
|---|---|---|---|---|
| EV01・09、G1 | livs-modeling-art-direction | livs-visual-quality-review | [日本語の依頼](setup/g1-request.txt)・20分 | [10項目](judge/g1/rubric.md) |
| EV02・08、S01 | livs-modeling-art-direction、livs-organic-sculpt | livs-reference-reconstruction | [日本語の依頼](setup/form-request.txt)・45分 | [形状・6項目](judge/form/rubric.md) |

管理側で上記4件を読み、G1の照合とS01の原本作成に共通制作・投影・ハイブリッド造形の基準を用いた。環境調査に cloud-environment-runtime と openai-docs を参照。掲載の確認しかしていない他の候補を利用済みとは数えない。

- 比較順は [固定台帳](setup/trials.json) に従う。組1はA→B、組2はB→A。各回を新規に作り、同じ名義を再開しない。管理者が配布するのは当該1区画と該当依頼だけ。モデルはGPT-6.3 Astra Persistent、モデル側seedの指定は未確認。実行版、資源上限、許可、ツール、入力、作業時間上限をそろえる。モデル変更や履歴混入があれば失効。
- 評価作業点は元ブランチの複製を編集せず、許可リストから新規に作る。両方の AGENTS.md は [同一の限定文](setup/worker-instructions.txt)。対象名や正解を含む上位AGENTS、評価仕様、既存レビュー、関連設計資料、旧Git履歴、他のスキルへの導線は共通で外す。候補本文は変更しない。本文内のリンクのうち、配布されない資料は参照不可。従ってこの実験で比較できるのは共通資料に対する候補本文の追加効果に限る。G1の遮蔽に関する一般的注意は候補本文自体にある。新しい題材への一般化は別途必要。
- [G1](logs/inventory/g1.json) と [S01](logs/inventory/form.json) は全ファイルの照合記録。AのGitデータに候補のオブジェクトはない。合成の初回コミットには再現のため一律の時刻を設定。時刻は実行記録を参照。ネットワークを切った隔離区画で観測できたのは一覧と入力まで。推論可能な実作業区画の全ツールが同等に隔離されたことは未確認。
- 効能側は同一文で配布分の全本文を読む。A/Bの呼び名、採点用図表、正解、前の依頼を渡さない。両者とも依頼文は同じSHA。Bで対象が実際に読まれなければ条件不成立。スキル名を指示した試行や、自動的に選んだかの試行と分離する。

## 採点と打ち切り

管理者は個々の原出力と実行イベントを先に固定。作業者・スキル・条件名・日時・自己採点を除いた別コピーに、作業点の識別子とは別の無作為な採点番号を付ける。対応は管理者だけが持つ。2名の独立評価者が同じ番号の成果を別々に読み、画像の位置・根拠の行・指摘の正誤・重大退行・未観測範囲を記録する。採点者間の相違は保留。第三者が確認後も元の記録を保持する。料金・時間・スキル適用ログは採点を固定してから開示。

G1は2組とも2点以上の改善、Bが各8/10以上、反復差1以内が必要。S01は伏せた輪郭の誤差が両組とも15%以上かつ0.25 mm以上減ることが主要条件。外観、必須条件、偽陽性、再現性も確認する。比較器は書類と数値の検査のみで、証言や審査の独立性を自動で保証できない。今回の [見逃し](findings.md) は採点者が明示的に点検する。上限超過、混入、別モデル、未確認依存、必要証拠不足、成績の不一致があれば採用に進めない。正式採用には別の判断を要する。
