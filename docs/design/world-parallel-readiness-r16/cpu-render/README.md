# R16 E2：同一リヴの物理描画、世界時計、復元負荷の上限

## 採用・範囲
R15のAVX2描画・同一フレーム再利用・物理/AI状態の独立性を保持。R16の実物理カプセルをプレイヤー本人として描画。新しい世界時計と実観測を描画のために進めない。CPUのみ、製品FPSの合格を主張しない。R15原本・不利なwall tailを保持。

- Dに組み込んだ `src/r16_render.hpp` SHA d0831371309873efbe77224523138f9cab91a1e2bb9bf28d694da84b07aefc43。 `LIVS_R16_SAME_ENTITY` と `Scene::sameEntityPlayer` がtrueなら既存contactProxyの実姿勢をプレイヤー本人のカプセル（青緑）として描画し、旧整数位置の球体を描かない。peerと箱・家具・扉は従来の順序。missing capsuleは拒否。flag=falseは従来と一致。実際の体ID・姿勢・判定はD正本。表示詳細度はカプセル物理を変更しない。
- dirty復元のunique候補（mask/listを前確保）は各pixel1回以下の復元、最大640×400=256,000 entries。元の重複リストも同じgeometry/routeで切替可能。raw writesと復元entriesを別計数。メモリ前確保はContext初期化（約2.3MB）、中央値/壁時計tailの改善は別問題。
- `r16_render_rank.hpp` は別の独立探索候補（rank区間で動的描画済みを識別、maskなし）。本Dには未導入。 `r16_observe.hpp` も別の探索。R16の連続物理eye、自己カプセル除外、同じ距離/FOV/LOS、現在の投影cell実衝突検査を維持し、R15不変家具占有とquery-local変換を再利用。本Dは直接参照R16Grid、加速候補未導入。

## 旧R15実姿勢の互換・負例
A-main298+A-static298+B-other11=607姿勢、7描画条件×2経路＝8,498 RGB/深度raw bit照合不一致0、既存native RGB607一致。初期mask候補はA固定復元entries1,657,182→1,251,731（24.5%減）、max5,722→4,341。だが同一画角CPU平均unique/duplicate .386/.311ms、wall p95 5.243/4.290msで遅化。A-static .326/.226ms、B小標本1.825/1.042msも遅化。旧シーン全体への一律高速化なし。
rank独立候補：旧A298×7×2=4,172 raw RGB/depth差0、同じ復元上限。固定unique/dup CPU .361/.387、wall p95 4.573/4.725だが短期 .562/.420、5.976/4.803で遅化。rank候補は未昇格。比較した全結果を保持。53旧入力hash。再現 `./replay-heldout.sh ../contract-R15 /tmp/r16-heldout`。

## 実R16同一リヴ・時計と観測
最終A-main440コミット姿勢（tick0–439）を新headerのunique/duplicateで7条件ずつ再表示、6,160照合RGB差/深度raw bit差0。通常画角native RGB440一致。body2 IDはplayer ID、整数表示位置は連続カプセルx/zの丸め。world_q 15,982,150→15,992,686、各tick+24、境界15,984,000（日付遷移）を跨ぐ。絶対式はQorigin=86,400×185−1,850、q=Qorigin+24×tick。render回数を変えても時計/履歴は不変。青緑の同一リヴ本人の描画であり紫の別プロキシはnative端点画像にない。
実A固定復元entries2,521,212→2,000,776（20.6%減）、max5,813→4,709。独立描画CPU平均unique/dup固定 .314/.328ms、wall p95 .404/.436; 短期 .402/.454、.808/.854。旧R15と異なる傾向。actual-A-main の生測定を保持。
独立候補R16ObserveFast：実trace30観測、749,700 grid bytes、連続eyeと実body対応、旧直接参照＋実native保存hash/counters差0。CPU 29.508→13.116ms（2.25倍）、新旧合計constructor wall13.6984msはquery時間に含めない。新R16の自己除外/実eyeは旧R15整数eyeと意図的に異なるため旧R15 grid同値とは主張しない。加速候補はD未導入、対象30観測だけ。初回actual benchの二重includeエラーは記録し、同一D headerを直接通すよう修正。

## D最終20 profile、独立実行
Dの主/対照8＋静止証明/性能/表示等20実profile。12 validation profileの合計4,601描画、36差分項目0。同一trace群の権威出力と同一画角端点PPM124一致。全20 profileの7,682 ledger/7,767 trace行に絶対world_q・同一リヴID・丸め投影を確認。D本体の374/374 PASSはD独立結果として参照し、E2単体の証明と区別する。
主A439 ticks、非validation固定/短期/連続のCPU平均ms（観測・経路別、wall p95は実共有CPU）:
| 条件 | 全体 | 描画 | 観測 | AI route | wall p95 |
|---|---:|---:|---:|---:|---:|
| 固定 unique | 1.648 | .570 | .057 | .007 | 7.222 |
| 固定 duplicate | 1.927 | .719 | .078 | .011 | 10.563 |
| 固定 full | 2.623 | 1.518 | .067 | .005 | 15.813 |
| 短期 unique | 2.249 | .903 | .075 | .015 | 15.412 |
| 短期 duplicate | 1.939 | .752 | .064 | .009 | 11.682 |
| 連続 auto | 2.248 | 1.032 | .076 | .012 | 15.134 |
| 連続 direct | 2.577 | 1.343 | .063 | .009 | 14.708 |
| 連続 full | 2.257 | 1.300 | .058 | .005 | 13.427 |

独立最終O2 buildから20 profile ×13出力=260 byte一致、343入力hash。バイナリSHA256 d3a6645444a987821482848218a7ae9d941e0c28e7c04fea0d50d6526b66a82f。独立実測固定unique/dup全体1.456/1.518、描画.536/.556、wall p95 2.483/2.333。短期全体1.724/1.339、描画.732/.428、wall p95 2.848/2.150。連続auto/direct全体1.716/2.615、描画.747/1.498。条件ごとの負例を保持。
独立同一実state・同一画質の3組交互順序追加12実行、144出力（状態、時計含むtrace/ledger、端点PPM）一致。3回のCPU平均の中央値:
| 条件 | 全体CPU | 描画CPU | 観測CPU | AI route | wall p95中央値 |
|---|---:|---:|---:|---:|---:|
| 固定 unique | 1.514 | .461 | .059 | .006 | 2.481 |
| 固定 duplicate | 1.266 | .388 | .047 | .005 | 1.987 |
| 短期 unique | 1.455 | .481 | .054 | .005 | 2.293 |
| 短期 duplicate | 1.545 | .565 | .059 | .007 | 2.468 |

固定unique wall p95全値2.481/2.583/2.332、duplicate1.987/1.891/2.369。短期unique1.773/2.459/2.293、duplicate2.343/2.519/2.468。復元仕事量上限は成立、実wall tailの一貫した改善は未成立。旧重複を比較基準として残し、uniqueは限定選択に留める。rank代替も未昇格。新R16の観測加速は独立のみ、全体の観測/AIの低負荷を自分の加速成果とは言わない。CPU stage/共有wall、rendererの端点コピーも区別する。全製品60/120FPS、Windows/非AVX2、多人数都市は未確認。
実Dのcut78（日付境界後）、408/409（効果receipt境界）を別最終バイナリで保存→プロセス復帰。6実行×13決定論的出力＋first最終/resume最初PPM3=81一致。描画cacheは状態保存に追加しない。再現 `replay-native.sh`、 `replay_pairs.py`、 `replay-cut.py`。全ログ保管。
