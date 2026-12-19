# H10　右前腕の専用形状での操作

P2-02〜04、06。開始時のレビュー枝と作業ツリーは [87c2402](https://github.com/mereep11001zzz-sketch/livs/tree/87c2402619c11c5fb5fdf4b9a2446246a525ee24/game/p2) で一致。P2.33の[実行ファイルと同梱物](../dist/LIVS-P2.33-Win64.json)をそのまま使う。[専用前腕原本](../master/Forearm.blend)と、[H08で両手がある場合に使った測定](../extremities/README.md)を参照。今回は形状、骨、ゲームの実装を変えず、実機の条件を追加する。

## 事前条件

- 男女とも通常42骨から30骨に切り替わり、右側 Hand・Digit・Tip・Roll はない。左の掌と各指の支点は残る。専用前腕の形状が左右逆になっていないか画面で確認する。Xで形状を選択し、異なる髪型とともに保存する。試験開始時は専用領域に設定がないこと。
- 同一ショートカットの次のプロセスで2体とも専用形状が復元される。手足計10項目の変更、足元、左手の開閉、左手での把持を近景と軽量で実行する。32×36×85 mmの固定小物、質量40 g。保持中の対向する2面の隙間は±2 mm以内、両接触領域の推定各6 mm²以上、保持力の推定0.3924 N以上。表面が小物内0.05 mmを越えて入る三角面と、手・足の検査範囲の非隣接三角面どうしの交差を調べる。足元の歩行停止は最初の12フレームまで。全停止は[独立の歩行試験](../gait/README.md)で扱う。
- 最後の運搬中に保存して解放後に終了する。3つ目のプロセスで専用形状と10項目、髪型、構図を復元し、把持・瞬き・一時ポーズを残さないこと。現在の実装は左手の操作を比較するもので、右側での操作、専用の生活動作や内部層の検証は含まない。

## 実機の判定

[実機動画・29.7秒](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/eeb61ebde71bda3ccd026b6f451c78f9ad143057/game/p2/evidence/limb33/limb.mp4)、[静止画と動画番号](../evidence/limb33/stills.json)、[入力と動作](../evidence/limb33/extremities-run.jsonl)、[座標検査](../evidence/limb33/live.csv)、[検算ログ](../evidence/limb33/audit.log)、[再取得](../evidence/limb33/retrieval.log)。P2.33の検証ソースは6456754。実行一式は[歩行試験](../gait/README.md)と同じ。追加試験の記録は [eeb61eb](https://github.com/mereep11001zzz-sketch/livs/tree/eeb61ebde71bda3ccd026b6f451c78f9ad143057/game/p2/evidence/limb33)。動画は1,925,763バイト、SHA-256 `bf04577373a84f43a0500c02aa955c73c31bb9b0baa8d2879ef6dc89164f4bcc`。

| 短髪と長髪・斜め | 近景Mの運搬 | 軽量Fの解放 | 復元 |
|---|---|---|---|
| ![前腕](../evidence/limb33/initial-reload.jpg) | ![保持](../evidence/limb33/extremities-MX0-carry.jpg) | ![解放](../evidence/limb33/extremities-FX1-release.jpg) | ![復元](../evidence/limb33/restore-restart.jpg) |

最初の41枚は初期設定の再試験、次の808枚は初回に保存した同じ設定から起動した操作試験、最後の41枚は運搬中の保存から復元した別プロセス。**動画はこの順で連結し、実行時刻順とは異なる。** 各区間は30 fps、番号は0始まり。動作ログと座標検査の番号に41を足すと動画番号になる。

| 専用形状 | 保持開始〜運搬終了 | 解放終了 | 最大絶対隙間 mm | 最小接触面積推定 mm² | 最小保持力推定 N |
|---|---|---:|---:|---|---:|
| MX 近 | 403–434 | 464 | 0.00021 | 79.847、157.793 | 1.43724 |
| FX 近 | 489–520 | 550 | 0.00012 | 51.220、124.054 | 0.92195 |
| MX 軽量 | 696–727 | 757 | 0.00022 | 80.414、157.833 | 1.44745 |
| FX 軽量 | 782–818 | 848 | 0.00015 | 51.215、113.487 | 0.92186 |

初期位置と運搬先は従来通り。解放後の小物の底は床に達し、手首と中心は500 mm以上離れた。467種類の[実行時の頂点列](../evidence/limb33/poses.npz)で、延べ1,267体の手と足を検査。対象面の交差と手の小物への0.05 mmを超える侵入は0。指の接触判定はモデル上の測定で、実際の皮膚の力学は未検証。右前腕の末端全体や全身の貫通はこの検査の範囲外。解放時に小物と足元へ引くカメラで頭頂が切れた（848）。全身の判定には使わず、構図の修正対象とする。

[初期設定](../evidence/limb33/first.json)を次の起動で、[保持・瞬き中の設定](../evidence/limb33/edited.json)を[別プロセス](../evidence/limb33/restore-run.jsonl)で読み戻した。どちらも専用形状と髪を維持。後者は10項目と視点も維持し、把持と瞬きは解除。右手側の12骨がなく、左側の手首・親指と人差し指の支点、両足首が基準と0.05 mm以内で一致した。H10はこの形状と動作で部分合格。内部の組織、別の四肢差、生活動作全般は未達。

## 失敗と訂正

[最初の入力列](../evidence/limb33/burst-run.jsonl)ではF10とF12の間に送信計画にない6件があり、[画面](../evidence/limb33/burst-0017.jpg)でFが通常形状、髪の選択も相違した。[F11後](../evidence/limb33/burst-0040.jpg)と次回起動時は保存内容に一致。追加入力の発生源は未特定。試験用の送信を1組ごとに180 ms空け、[再試験](../evidence/limb33/initial-run.jsonl)では最初のフレームの入力10件と設定を完全一致で検査。初回と再試験の保存ファイルもバイト単位で一致した。通常ゲームの連打対策は未検証。

## 再現

game/p2 基準。[実機の安全手順](../locks/README.md)を適用。画面操作の前後で標準矢印とI字の実描画を読み取り専用で確認する。試験用ショートカット LINK と専用 EXE、未使用の試験先 RUN を用い、通常のセーブを使用しない。自動入力では X、Y、Tab、X、Y、Y、Tab、F5、F10 で二人を設定する。

```powershell
python play_win.py LINK EXE P2.33 RUN/initial --suite restore --forearm-pair
python play_win.py LINK EXE P2.33 RUN/extremities --suite extremities
python play_win.py LINK EXE P2.33 RUN/restore --suite restore
```

[5原本から再変換](../gait/README.md)した STAGE を使用。新しい試験の座標は `blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --forearm STAGE RUN/extremities NEW.csv`。collect.pyは今回の初回と再試験の記録を合わせるための収録用。保存済み証拠の検算は次の2行で行い、RECHECK.csvとlive.csvのSHA-256を比較する。

```powershell
python limb/audit.py FFMPEG STAGE
blender --factory-startup -b -Y --python-exit-code 1 --python extremities/live.py -- --forearm STAGE evidence/limb33/poses.npz RECHECK.csv
```
