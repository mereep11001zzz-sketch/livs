# LIVS｜現行の開発正本・設計記録（2027-01-01 JST）

**通常の開発継続ブランチ: `codex/livs-native-engine`。**

## 最新完了検証：R26（2027-01-03 JST）
- **現在地：03 世界成立＋04 代表実証／7系統。** [R26の統合報告・原本索引](https://github.com/mereep11001zzz-sketch/livs/blob/b51b977a29155708ba7f1bc90b38fbd07cbffa77/docs/design/world-parallel-readiness-r26/README.md) ／ [保存・再取得・実行監査](https://github.com/mereep11001zzz-sketch/livs/blob/b51b977a29155708ba7f1bc90b38fbd07cbffa77/docs/design/world-parallel-readiness-r26/FINAL-VERIFICATION.json)。
- 再接触、衝撃、荷重移行、保護停止と再判断を実計算で比較。停止状態だけで安全を認めず、衝撃・権限・負荷の履歴を別に保持する。最新の検証と残課題は上の固定版から進める。実人体・全球気候・実供給・全世界・製品未成立。
- **追加決定：全領域の規模・品質研究。** [大規模世界・画質保持の共通研究規格](https://github.com/mereep11001zzz-sketch/livs/blob/b51b977a29155708ba7f1bc90b38fbd07cbffa77/docs/design/world-parallel-readiness-r26/root/scale-research/README.md)。世界人口5億の設計を維持し、全領域の精度・性能・品質を同条件で研究する。合成500万状態の比較だけは実測、全世界・製品品質の成立は別。
- 下記の2027-01-01設計復旧は**採用済み設計・原本への基準入口**であって、最新実行結果の代替ではない。旧レビュー・mainの初期履歴を現行仕様に戻さない。

- [現行設計・採用判断・全回収原本・検証資料の入口](docs/design/world-design-recovery-2027-01-01/README.md)
- [32章・詳細度の採用監査](docs/design/world-player-experience-depth-r01/audit.md) / [18共通基盤](docs/design/world-experience-foundations-r01/README.md) / [LIVSスキル原本・評価](docs/design/world-design-recovery-2027-01-01/SKILL-INDEX.md)
- [現在の採用・未達・次工程](docs/design/world-design-recovery-2027-01-01/DECISIONS.md) / [原本SHA-256台帳](docs/design/world-design-recovery-2027-01-01/MANIFEST.tsv)
- 現行暦：365日制・世界日24時間＝現実185分。全球湿潤大気・海流・海氷の連成は上記の並行検証に含む。既存世界・設計を変更せず、製品採用や気候合格を先取りしない。

以下は従来の全レビュー履歴。版・原本の削除は行っていない。

---

# LIVS（リヴズ）｜現在の入口

- [LIVS設計資料集・全体地図](docs/design/README.md)
- [全要素の共通制作・検証仕様](docs/design/production-standard.md)
- [最初の実証案](docs/design/first-experience.md)（未実証・詳細設計前）
- [独自エンジンの正本](docs/implementation/livs-native-engine.md) ／ [開発計画](docs/implementation/README.md)

2026-12-22：設計資料集 → Codex Cloud → ゲーム内検証に統一。以下の旧レビュー・説明は履歴。新規制作・合格・採用の指示として扱わない。

---

# LIVS ｜ HL-00 r18　成人素体の部分提出

[![M・F全身](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/3a5aee347bf5988f009d95da85e970e1151b04e2/docs/design/reviews/HL-00/r18/views/overview.png)](docs/design/reviews/HL-00/r18/README.md)

[全身と動作](docs/design/reviews/HL-00/r18/README.md)　[編集原本・軽量版](docs/design/reviews/HL-00/r18/review/masters.md)　[全成果物](docs/design/reviews/HL-00/r18/review/INDEX.md)　[未達と再現条件](docs/design/reviews/HL-00/r18/verification.md)

---

# LIVS ｜ HL-00 r17　成人素体の部分提出

[![男女全身・共通縮尺](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/77ae8173618fdcc5fa073fc5af885229f5eaa313/docs/design/reviews/HL-00/r17/views/overview.png)](docs/design/reviews/HL-00/r17/README.md)

[レビュー入口・大判・動画](docs/design/reviews/HL-00/r17/README.md)　[原本2件](docs/design/reviews/HL-00/r17/review/masters.md)　[全成果物](docs/design/reviews/HL-00/r17/review/INDEX.md)　[判定と残件](docs/design/reviews/HL-00/r17/verification.md)

股下の橋は解消。脇・顔・握りに未達が残るため標準候補は不合格。以下は以前の記録。

---

# LIVS ｜ HL-00 r16　成人全身の部分提出

[![皮膚つきの男女全身](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/27d50f4a8d1f397bef135c4253c891db60d83173/docs/design/reviews/HL-00/r16/views/overview.png)](docs/design/reviews/HL-00/r16/README.md)

[レビュー入口・全身大判と動画](docs/design/reviews/HL-00/r16/README.md)　[編集原本](docs/design/reviews/HL-00/r16/review/masters.md)　[全成果物](docs/design/reviews/HL-00/r16/review/INDEX.md)　[未達と試験](docs/design/reviews/HL-00/r16/verification.md)

脇・表情・握りなどに未達がある。以下は以前のレビュー記録。

---

# LIVS ｜ ヒトリヴ HL-00 r15

**画像　[腹](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/views/F-bare42.png)　[胸・肩](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/views/Fchest5-42.png)　[顔](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/views/Mhead5-42.png)　[全身](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/views/Fall1-0.png)**

**動画　[腹](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/motion/abdomen.mp4)　[胸・肩](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/motion/chest.mp4)　[顔](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/motion/face.mp4)　[全身](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b9822d828ef5ddbaef2c6d66c793c36c881b831c/docs/design/reviews/HL-00/r15/motion/whole.mp4)**

**[r15のレビューと動画の秒数](docs/design/reviews/HL-00/r15/README.md)** · [全成果物](docs/design/reviews/HL-00/r15/review/INDEX.md) · [原本](docs/design/reviews/HL-00/r15/review/masters.md)

全身の内部審査は未達です。腹部中央とまぶたの縁に限って外皮を生成しました。正式採用はしていません。

---
# LIVS 第01章 ヒトリヴ ｜ HL-00 r14

**[顔](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/46d664df1a706f167c64993acbc60aef8a2ecd9e/docs/design/reviews/HL-00/r14/views/face-F-40.png)　[胸・肩](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/46d664df1a706f167c64993acbc60aef8a2ecd9e/docs/design/reviews/HL-00/r14/views/match-F-1-40.png)　[膝](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/46d664df1a706f167c64993acbc60aef8a2ecd9e/docs/design/reviews/HL-00/r14/views/match-M-544-90.png)　[全身](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/46d664df1a706f167c64993acbc60aef8a2ecd9e/docs/design/reviews/HL-00/r14/views/distance-near1.png)**

**[r14 レビュー入口と動画7本](docs/design/reviews/HL-00/r14/README.md)** · [原本4件](docs/design/reviews/HL-00/r14/review/masters.md) · [全成果物](docs/design/reviews/HL-00/r14/review/INDEX.md) · [判定台帳](docs/design/reviews/HL-00/r14/verification.md)

成人男女の新しい内部立体から生成した比較用の外形です。先頭の顔・胸肩・膝の2列は左がr13、右がr14。全身はr14の6例です。未達項目があり、正式採用は保留です。

---

# LIVS ｜ ヒトリヴ HL-00 r13

**[胸](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/pilot-F-40.png)　[全身](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/distance-near1.png)　[顔](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/face-F-40.png)　[全485件の索引](docs/design/reviews/HL-00/r13/review/INDEX.md)**

[編集原本8件・サイズ・SHA-256](docs/design/reviews/HL-00/r13/review/masters.md)　[動画7本](docs/design/reviews/HL-00/r13/review/motion.md)　[判定表](docs/design/reviews/HL-00/r13/verification.md)

**レビュー用・採用保留**　膝、胸から脇、顔と肉付きの識別に要修正箇所があります。斜め前129°は未達。ゲーム本体での負荷は未検証です。

### 胸と肩

左がr12、右がr13の先行試験です。画像をタップすると原寸で開けます。

[![女性の胸郭と肩を同じ角度で比較](docs/design/reviews/HL-00/r13/views/pilot-F-40.png)](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/pilot-F-40.png)

[男性](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/pilot-M-40.png)　[胸部3条件](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/sizes-F-40.png)　[挙上の動画 1.0〜2.3秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/motion/01-shoulder.mp4)

### 全身

同じ床と縮尺で、左から男性3人、女性3人。身長、肩、骨盤、大腿の違いを見比べてください。

[![r13の成人6人を同じ尺度で比較](docs/design/reviews/HL-00/r13/views/distance-near1.png)](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/distance-near1.png)

[男性の前後比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/body-M-0.png)　[女性の前後比較](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/body-F-0.png)　[立ち座り 1.1〜2.7秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/motion/05-seat.mp4)

### 顔

左がr12、右がr13。まぶた、口角、顎から首へのつながりを確認できます。

[![顔を斜め前から比較](docs/design/reviews/HL-00/r13/views/face-F-40.png)](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/face-F-40.png)

[男性](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/face-M-40.png)　[顔立ち3条件](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/views/set-F07-42.png)　[表情の動画 1.2〜3.8秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/b27bc9e0bbe665472a7888b23595ff1cd23f8a2c/docs/design/reviews/HL-00/r13/motion/02-face.mp4)

[制作時のレビューと全動画の秒数](docs/design/reviews/HL-00/r13/production-index.md) ・ [解剖の根拠](docs/design/reviews/HL-00/r13/anatomy.md) ・ [入力値](docs/design/reviews/HL-00/r13/inputs.md) ・ [再現手順](docs/design/reviews/HL-00/r13/reproduce.md) ・ [軽量出力と負荷](docs/design/reviews/HL-00/r13/runtime.md) ・ [取得と照合](docs/design/reviews/HL-00/r13/review/INDEX.md)

画像はPNG、動画は音声なしのMP4です。iPhone実機での操作は未確認です。

---

# LIVS（リヴズ）

Minecraft MOD版とは別に、Livと世界がプレイヤーの行動に反応する面白さを軸にした独立ゲームの企画。既存のMinecraft版LifeRPとMinepiaは変更しない。エンジンとアート方針は未決定。

**Liv（リヴ）** は、この世界で生きる一個体の呼び名。人・動物・植物を含み、プレイヤー操作か自律行動かを問わない。

## 2つの入口

- [設定資料集](docs/design/README.md)（`docs/design/`）：世界・人物・遊びの設定、決定理由、合格条件。Liv、土地と自然、物と場所、暮らし、社会、時間と変化を章ごとに扱う。現在進めるのは [第01章｜Livの設計](docs/design/01-liv.md) のヒトリヴ。
- [ゲーム本体](game/README.md)（`game/`）：実行するコード、ゲーム内で使う素材、テスト。作る順番と検証結果は [実装フェーズ](docs/implementation/README.md) に記録する。

**現在地：ヒトリヴの可変項目と品質完了条件を定義。** 作風の採用と、実際の3Dでの検証はまだ行っていない。 試作シナリオとエンジンは未決定。[P0のWin64試遊版A/Bと実機検証記録](game/p0/README.md)を追加。Codex Cloudでの再現を含めてP0-01〜04合格。
