# LIVS P0 | Sunroom

**P0-01〜04合格**。Codex Cloudで素材を作り直してWin64版A/Bを書き出し、Windows実機で試験した配布物の全収録ファイルと一致することを確認しました。これは操作と更新の比較用の一室です。舞台・人物・エンジンは未採用です。

[実プレイ動画 11.17秒](evidence/win64.mp4) · [再現手順](REPRODUCE.md) · [GitHubから取得した結果](evidence/retrieval.log) · [仕様](../../docs/implementation/phase-spec.md) · [資料台帳](../../docs/implementation/phase-evidence.md)

## 試遊

展開したフォルダの `LIVS.exe` を起動します。Windows x64、OpenGL 3.3、署名なし。Godotのインストールは不要です。WASDで歩き、矢印キーまたは右ドラッグで視点を変え、Escで終了します。実機試験で使った視点操作は左右キーです。

| 版 | ZIP・ファイル一覧 | ZIPバイト数 | ZIP SHA-256 |
|---|---|---:|---|
| P0-A.02 赤橙 | [ダウンロード](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/444eb1aae109e413d3ef52af5e758ce84dfcd88f/game/p0/dist/LIVS-P0-A.02.zip) · [内訳](dist/LIVS-P0-A.02.json) | 34,153,390 | `bfb7e0ffcc5ecc3b1f46b0d9deae615951323400fdc85437c635c8612db8702e` |
| P0-B.02 青 | [ダウンロード](https://raw.githubusercontent.com/mereep11001zzz-sketch/livs/444eb1aae109e413d3ef52af5e758ce84dfcd88f/game/p0/dist/LIVS-P0-B.02.zip) · [内訳](dist/LIVS-P0-B.02.json) | 34,153,248 | `fadeab3755f9992aa6c885e1b819fe7ad8fa69d43fb13eb480c56e12d25a22ec` |

固定版は `444eb1aae109e413d3ef52af5e758ce84dfcd88f`。両ZIPを直接ダウンロードし、別のGitクローンでも全ファイルのサイズとSHA-256を再照合しました。取得したMP4も全編デコードしました。実機はBのみを常設し、同じ `D:\LIVS\LIVS.lnk` で起動できます。

| A | B |
|---|---|
| ![AのIDと赤橙の花瓶](evidence/fixed-A/0006.jpg) | ![BのIDと青い花瓶](evidence/fixed-B/0006.jpg) |

## 判定記録

2026-12-19 JST。Windows 11 Pro 10.0.26300、RTX 2070 SUPER、OpenGL 3.3、NTFSのDドライブ。起点は `mereep11001zzz-sketch/livs` の `codex/hl-00-review`、`568872f45464463859e4850345fd62c54608e824`。既存ローカルは `7aeee26e0046c1e8a9b26156ef13f1a33b3d0d97` で変更なし。履歴がローカル側45件、GitHub側38件に分岐していたため、GitHub側を別に取得して作業しました。初回の広い取得で不要な人物LFSの展開を中止し、対象ファイルだけを取得したクリーンな作業場所から提出しました。人物原本とmainは変更していません。

開始時のgame配下はREADMEのみ。既存のDot Linux Blender 4.3.2の仮リグ記録は既存証拠として維持しました。Windowsで先に制作・試験し、提出後にCodex CloudのDefault environmentで別途クリーンな固定版を取得しました。起動・入力・更新・復旧の証拠はすべてWindows実機のものです。

| 試験 | 判定 | 操作と結果 |
|---|---|---|
| P0-01 | **合格** | [Cloudの両PASSと再取り込み](evidence/cloud-results.log)、[Blender再読込](evidence/cloud-readback.log)、[2経路のWin64照合](evidence/cloud-compare.log)を確認。WindowsではPython 3.12.14とBlender 4.4.0で[既存のアニメなし対照](evidence/win-smoke.log)の両合格マーカーを確認。自作リグと別クリップの[初回](evidence/clip1.log)・[作り直し後](evidence/clip2.log)は同じ中間位置と安静復帰。 |
| P0-02 | **合格** | [A](evidence/fixed-A/result.json)を固定先から起動。画面ID、歩行、左右の視点、Esc、終了コード0を確認。最大Z変位3.73m、視点変化0.7425rad。初回2,656ms、[再起動](evidence/fixed-A-restart/result.json)2,500ms。 |
| P0-03 | **合格** | [切替前の一覧](evidence/switch.log)を照合後、同じショートカットで[B](evidence/fixed-B/result.json)を起動。初回3,312ms、[再起動](evidence/fixed-B-restart/result.json)2,375ms。青い花瓶とBのIDを画面で確認。`A-only.txt` は消失。[常設先](evidence/installed.log)もB一式のみ。 |
| P0-04 | **合格** | 固定先とは別の試験フォルダ・ショートカット・試験セーブで下記3ケースを実施。全件で同じAのファイル一式・起動パス・表示・試験セーブが一致。[障害と復旧ログ](evidence/failures.log)。 |

[標準カーソル実描画](evidence/system.png)の上2段はシステムの矢印とI字です。操作前に読み取り専用のメモリ上で白黒背景に描画し、視認しました。設定変更はありません。動画はWin64のゲーム画面を直接記録したもので、試験プログラムが対象ウィンドウへWindowsキーイベントを送っています。人手での操作評価は含みません。試験時のみJPEGとログを保存しています。初回・再起動はショートカットを開いてから最初の描画記録検出までの実測で、録画と検出待ちを含みます。

[Microsoftのリンク解決仕様](https://learn.microsoft.com/en-us/windows/win32/shell/links#link-resolution)に従い、リンク先が移動した際の旧版追跡を考慮しました。ショートカットのSHA-256は4回とも `8849ab6a86fc09b20083bea650169687270bbf3ec139930ebb846954df59a036`。PIDからWindows APIで取得したパスとゲーム自身のパスは全件 `D:\LIVS\Playtest\LIVS.exe`。A/BでEXEは共通です。異なるPCKのハッシュ・ゲーム画面・ファイル集合を合わせて判定しました。

### 復旧

| 使い捨て環境での障害 | 対処 | 同じリンクからの結果 |
|---|---|---|
| BのZIP末尾100バイトを除去 | SHA-256・サイズ不一致で切替前に拒否 | [Aの起動](evidence/damaged-retest/result.json) 2,313ms |
| Aを退避して切替処理を終了 | 起動先が存在しない状態を確認。別プロセスで退避版を照合し、起動先へ戻した | [Aの起動](evidence/interrupted/result.json) 2,297ms |
| 検証済みBのEXEを排他ロック | 固定先からCreateProcessがエラー32で失敗。ロック解除直後の改名が拒否されたため、Aを維持したまま別シェルで両版を照合して復旧 | [Aの起動](evidence/unlaunchable/result.json) 2,235ms |

[障害前](evidence/baseline/result.json)と復旧後3件で、同じ試験セーブの内容とSHA-256 `3e708c8ecb7a1436b891d2ccaf2ee1be35c174da8ccbf8b65e7241bf1703415f` が一致。ゲームが実際に読んだ識別子は各run.jsonlのsave欄です。各録画先に同じNTFSファイルのハードリンクを作成し、[同一ファイル番号](evidence/installed.log)を照合しました。実セーブは使っていません。これは外部テストファイルの保持試験です。

### 容量

A展開後97,090,753バイト、B展開後97,090,695バイト。Aを退避してBと同時に持つ間は合計194,181,448バイト。BのZIPを同時に保持する場合は合計228,334,696バイト、既存Aに加えて131,243,943バイトです。Dの空きはB展開前363,446,370,304バイト、展開後363,349,266,432バイトでした。空き差97,103,872バイトは他の書き込みも含み得ます。復旧は同じドライブ内の改名で行い、第3の展開コピーは不要でした。ファイルシステムの管理領域と録画分には別途余裕を取ります。

### 修正記録と候補判断

- 固定クリップは最初のキーが1/24秒ずれ、2秒時点で約1.5mmの[戻り残り](evidence/clip-before.log)がありました。0・24・48フレームに修正しました。耳を追加して幅1.019→1.050m、高さ1.779mを維持。別々の[旧GLB](evidence/hash1.log)と[新GLB](evidence/hash2.log)で、腕の重み付き頂点群の中心が1秒時 `(0.391134, 0.791150, -0.220421)` m、開始・終了時 `(0.391134, 0.629082, 0.001564)` mでした。
- 初期視点が[背後の絵に隠れる](evidence/occlusion-before.jpg)問題を、初期位置・カメラ距離・壁の衝突範囲で修正。[同条件の再試験](evidence/occlusion-after.jpg)と最終A/Bで確認しました。
- 破損試験でEscから12ms後に最後の描画が入ったため、[旧判定](evidence/damaged/run.jsonl)は失敗しました。最終入力がEscでプロセス終了コードが0であることを確認するよう試験を直し、同じ破損ZIPで再試験しました。
- UE 5.7.1では[SDK](evidence/ue-sdk.log)が有効でした。AssetTools経由はSlateで停止。Interchange直接呼出しで[骨格・メッシュ・AnimSequence・小物の取り込み](evidence/ue.log)に成功しました。親変換に関する警告2件は要確認。UE版のWin64試遊、再取り込み時の変形比較は未検証です。Godot 4.5.1で取り込み、再取り込み、[A出力](evidence/exportA.log)、[B出力](evidence/exportB.log)、実機試験まで実施しました。UEの優劣や素材不合格は判定していません。

## Codex Cloudでの再現

[Cloudログ一式と実行スクリプト](evidence/LIVS-P0-01-Logs.zip) · [開始時](evidence/cloud-preflight.log) · [終了時](evidence/cloud-postflight.log) · [Windows側の独立照合](evidence/cloud-audit.log)

固定SHAは `73433a3ff07abe9d072f8de7ab4ccd8d4f3d8567`。Debian 13 x86_64、Python 3.12.14、Blender 4.3.2、Godot 4.5.1 stable。Windows試験対象の444eb1aからdistの変更なし。取得した証拠ZIPのSHA-256は `eed6d1e0397de01e325f53ff65b90b0e923957aabc0313b1532518a463d13e33`。内部の32ファイルを一覧と照合しました。

Cloudでは提出GLBをそのまま使う経路と、Blenderで形状を変更して同じ場所へ再生成する経路を試しました。再生成第2版GLBと提出GLBの差は各3バイトで、生成ツールの版表記です。任意機能のDracoは未導入で、追加取得も403でした。3種のGLBにDraco拡張がないことと、非圧縮データの読込・変形・復帰を確認しました。テンプレート展開先がない初回の失敗は親ディレクトリ作成後に再試験しました。

Cloudの両経路でWin64出力は一致しました。Windowsの配布ZIPとの違いはZIP中央ディレクトリ内の作成OS欄だけです。Aは6バイト、Bは5バイト。全メンバーのサイズとSHA-256が一致し、[独立検査](tests/cloud_records.py)でもWindowsのZIPをメモリ上で作成OS欄だけ変更してCloudのハッシュと一致することを確認しました。Cloudの全成果物をまとめた大容量ZIPはブラウザーからの取得を確認できず、検証には取得済みログZIP、Cloudでの実物比較、GitHubから再取得したWindows版を使用しました。配布対象は冒頭の実機試験済みA/Bです。
