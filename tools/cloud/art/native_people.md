# LIVS Native — 合成ヒトリヴ読み込み用フィクスチャ

この一組は公開可能な独自制作の**技術試験用**。採用コンセプトの再現や製品の男性・女性原本ではない。ゲームの顔・骨格・髪の採用、体格展開には別の造形・ゲーム内判定が要る。生成元はこの子ディレクトリの Blender Python のみで、外部メッシュ、画像や手元の原本を取り込まない。

```bash
set -eu
samples="$(mktemp -d)/people"
blender -b --threads 2 --factory-startup --disable-autoexec --python-exit-code 1 \
  --python tools/cloud/art/make_native_people.py -- "$samples"
python3 -B tools/cloud/art/check_native_people.py "$samples"
```

`NativeSyntheticM-M01.blend` と `NativeSyntheticF-F01.blend` は編集原本、同名 GLB が実行環境への入力。Blender 4.3.2 で被覆のある成人の別造形2体を検証。1 m = 1 unit、GLB は +Y up、+Z forward、地面 Y=0、左右は L/R。16骨（Hips、Spine、Neck、Head、左右の Thigh・Shin・Foot・UpperArm・Forearm・Hand）、JOINTS_0/WEIGHTS_0、逆バインド行列を持つ。材質は不透明色のみ。アニメーションは書き出さないので、ランタイム側が骨を実際に動かしてから歩行の技術合否を付ける。

`check_native_people.py` は GLB 構造と値を読み、骨の名前、プリミティブ、重み合計と複数骨の影響、地面高、異なる身長と配色を検査する。GLB が妥当でも自然な歩き・採用画への似姿・実際の Windows 起動を意味しない。Blender 上の原本と生成出力は別管理。公開枝にバイナリがなくても生成元から再現可能。

