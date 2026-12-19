# P1 起点
2026-12-19 JST。git ls-remote origin refs/heads/codex/hl-00-review と限定取得したHEADが e380f6032431262618dd0721a840a7de8b837e28 で一致。後続変更なし。元のWindows作業ツリーは7aeee26、変更なし、分岐を維持。P0の9d54e36248e511843869dceeba95f041195f1040が祖先で、game/p0に差分なし。素材は同じpip.glb（SHA-256 58fddde953584426f9f9d611e6ca61204bbd09dec5d1f2183feac3c2296a6eb9）。r18は取得対象外。P0の実行先とリンクはp0-before.logに記録。

Python 3.12.14、Godot 4.5.1.stable.official.f62fdbde1。4.8の旧ロジック確認と今回の実測を区別。Windowsの白黒背景へのLoadCursorW・DrawIconExの実描画はbefore.png上2段で確認。設定変更なし。

- python game/p1/assemble.py game/p0/project ../old/app
- godot --headless --path ../old/app --import
- godot --path ../old/app --script test_actions.gd --fixed-fps 60 --quit-after 1300 -- <絶対パスの画像出力先>
- python game/p1/build.py --godot godot --source e380f6032431262618dd0721a840a7de8b837e28 --dist ../v03

03-initial.logは描画したときの結果。顔の重なり・目の二重表示・手の接続位置に問題あり。比較試験の終了時にEnvironment RIDが残りbuild.pyが停止。未接続のWorldEnvironmentを生成せずEnvironmentを直接カメラへ設定し、同じ4.5.1で再試験する。この修正版を初回配置の対照とし、.03の証拠は新版合格には使わない。
修正7dbff96で旧試験を通過。python game/p1/build.py --godot godot --source 7dbff9611fc6bd99ee3d0bf2c051f36dda182f12 --dist ../hot03 で出力。初回配置は03-manifest.json、試験コマンドは python game/p1/play_win.py ../trial/LIVS.lnk ../trial/Playtest/LIVS.exe P1-LAB.03 ../runs/03。03-win.jpgで二重の目を確認。次は顔・寄り、足裏と把持、入力保存を改修。

## .04 実描画試作
作業コピーで --script test_actions.gd と、F12の入力試験と同じcapture.gdを用いた全工程の描画を検査。旧目の形状を非表示にし、表示領域を分離。新HUDに切り替えた直後はP0側のログ呼び出しが残りパースに失敗。作業コピーの呼び出しを除去した。両側の接触が正しくても、接近・解放時に右パッドが重なった（04-collision-before.jsonl の収録番号436と820など。初稿の画面番号は1遅れ）。横方向に揃えてから接近し、落下後に収納するよう修正。番号も描画前に更新。再試験の1103フレームでパッド貫通ゼロ。04-pilot.jsonl は抜粋。次は固定ソースでの両OS出力、試験用更新、最終版の動画と独立検算。
8c1a3d3 の build.py で不正schemaの異種比較と壊れたJSONの解析エラーを検出。型検査を先に行い、JSON.parseの戻り値を検査するよう変更。PASS表示だけで合格にしない。次は同じ不正値35件と書込2件を含めて再実行。
76d864c（.04）で35+2件、実機の別プロセス復元、D更新を確認。旧版と同じ専用リンクでF12入力試験を開始。フレーム121では手の寄りが片手中心で、反対側が画面端に入る問題あり。F7を両手中心の正面に揃え、.05で同条件を再検査。試験セーブは同じP1専用の場所で維持。
2f06969 の.05で全操作を再現した。ローカルとCloudで全収録物とZIPが一致。両手の寄りはフレーム113と122で確認。次は固定コミットの取得、再検算、READMEへの結果反映。

## 最終検算
成果物固定 d2809c1f3df674c19589b3d86feaab1807fe31db をGitHubから別フォルダーへ取得した。全29件のハッシュ、ZIP内5件、Cloudのマニフェスト、実機記録、動画1154フレームと画像24枚を再検算。raw経由でもZIP、動画、両手画像を照合した。詳細は retrieval.log と ../REPRODUCE.md に記載。判定表は ../README.md に反映。P1-01〜05合格。本人試遊は未実施、P2は未着手。提出記録のコミットは git log -1 --format=%H -- game/p1/evidence/retrieval.log で取得できる。
