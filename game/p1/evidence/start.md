# P1 起点
2026-12-19 JST。git ls-remote origin refs/heads/codex/hl-00-review と限定取得したHEADが e380f6032431262618dd0721a840a7de8b837e28 で一致。後続変更なし。元のWindows作業ツリーは7aeee26、変更なし、分岐を維持。P0の9d54e36248e511843869dceeba95f041195f1040が祖先で、game/p0に差分なし。素材は同じpip.glb（SHA-256 58fddde953584426f9f9d611e6ca61204bbd09dec5d1f2183feac3c2296a6eb9）。r18は取得対象外。P0の実行先とリンクはp0-before.logに記録。

Python 3.12.14、Godot 4.5.1.stable.official.f62fdbde1。4.8の旧ロジック確認と今回の実測を区別。Windowsの白黒背景へのLoadCursorW・DrawIconExの実描画はbefore.png上2段で確認。設定変更なし。

- python game/p1/assemble.py game/p0/project ../old/app
- godot --headless --path ../old/app --import
- godot --path ../old/app --script test_actions.gd --fixed-fps 60 --quit-after 1300 -- <絶対パスの画像出力先>
- python game/p1/build.py --godot godot --source e380f6032431262618dd0721a840a7de8b837e28 --dist ../v03

03-initial.logは描画したときの結果。顔の重なり・目の二重表示・手の接続位置に問題あり。比較試験の終了時にEnvironment RIDが残りbuild.pyが停止。未接続のWorldEnvironmentを生成せずEnvironmentを直接カメラへ設定し、同じ4.5.1で再試験する。この修正版を初回配置の対照とし、.03の証拠は新版合格には使わない。
修正7dbff96で旧試験を通過。python game/p1/build.py --godot godot --source 7dbff9611fc6bd99ee3d0bf2c051f36dda182f12 --dist ../hot03 で出力。初回配置は03-manifest.json、試験コマンドは python game/p1/play_win.py ../trial/LIVS.lnk ../trial/Playtest/LIVS.exe P1-LAB.03 ../runs/03。03-win.jpgで二重の目を確認。次は顔・寄り、足裏と把持、入力保存を改修。
