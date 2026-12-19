# H04〜H06 部位ごとの体積と輪郭

この章の計測器と固定原本は[P2.16](https://github.com/mereep11001zzz-sketch/livs/tree/59c0f46f1230958c03e4c2e18fb8afa7c63d225b/game/p2)に保存。現行版は[胸部と支持層](../thorax/README.md)を参照。

P2.14 の固定保存点 a4e05d03ae888c865151d927ac84b96687054ffc が再開点。対象は成人の基準と専用前腕。安静時の形態設定と一時姿勢を分ける。試験値はスタイライズドな造形用で、身長から体脂肪や筋力を推定する機能には使わない。

## 根拠と範囲

- [Specific characterization of regional storage fat in upper and lower limbs of young healthy adults, 2015](https://doi.org/10.1186/s40064-015-1181-6) の抄録、MRIの方法。Europe PMCから抄録を取得。上腕と大腿は別に扱い、筋肉と皮下層を分けて連続する断面で比較する。参照のみ。個人の値、図、モデルは転用しない。H04・H05。
- [NLM男女の断面、Z-Anatomy、OpenSimの参照範囲](../PROTOCOL.md)に沿って、上腕と体幹、骨盤と大腿を分離する。標本の値を平均にせず、左右の支点は個体の骨から得る。内部の図示は検査用。H04〜H06。
- **体積差**は同じ三角面の向きで算出した符号付き四面体の合計差。単位はmL。変更範囲を囲む不動の境界があり、穴に隣接した面が動かないことを検査する。形態変更前後の面が掃いた範囲を調べる。内臓や乳腺を含めた人体の絶対組織量を求めない。

## 実装前の判定

1. 腹、上腕、大腿の3領域。Fatは総量、Distributionは大腿と腹の移し替え、ArmShareは大腿と上腕の移し替え。各項目は−1、−0.5、0、0.5、1で比較。配分だけを変えた時に総量の変化を1 mL以下に保つ。領域別に増減の方向を確認。腹への移動で上腕、上腕への移動で腹が変わらない。近遠は各々で判定。
2. 外皮の変更だけで骨支点と他個体が動かない。皮膚の離れた面の交差を検査する。上腕変更で手指、大腿変更で下腿や足指が動いたら失敗。複合・境界で確認し、深い屈曲は安静とは別に判定する。
3. 部位別筋量と支持層は編集原本に残す。骨と筋端は変更しない。筋肉と皮下層の重ね合わせ、胸部と胴の幅・出幅・位置を別に判定する。H04、H06はH05の試験だけでは合格にしない。
4. 量の差だけで外見を合格にしない。Win64で同じ正面・横・斜め、層の表示、保存・復元と近遠切替を確認する。実測の対象はゲームの形態用ケージ。姿勢変換後の体積保持、活動中の組織シミュレーション、各組織の実寸の裏付けは別途扱う。

## P2.16 の結果

[修正前の外皮](before.csv)では、総量入力が0でも Distribution を1にすると、近景でMは487.04 mL、Fは641.51 mLの増加。Biceps の変更範囲もMは高さ902 mm、Fは806 mmまで及んでいた。そこで前腕と下腿を変更領域から除外。腹・上腕・大腿について面を共有しない3つの変形領域を作った。軽量化で腹と大腿が同じ面を使う組合せが出たため、領域の端を離した。変換時、開いた境界への接触と領域の重複があれば書き出しを止める。

[初回試験](first.csv)ではFとFXの筋量・脂肪・上腕配分を同時に下げると16条件で自己交差が発生した。上腕筋の減少側は変形量を0.45倍、脂肪総量の減少側は0.64倍とし、Fの配分移動幅を140から120 mLに変更。体積差1 mLの基準と入力範囲は維持した。[再試験](after.csv)は1,512条件で交差0、体積誤差の最大は0.0005 mL。調整した範囲での結果で、他の部位や関節を動かした時は別に検証が必要。

- 4体 × 近遠 × 189条件。筋量の基準と配分3軸各5段階の125条件、筋量7設定に各軸両端の8通り、さらに対照の8条件を含む。元の支点、編集していない個体と変更領域外の頂点を確認。基準体の筋束68本については中央の断面を変え、両端のリングを固定した。[Godotの採取](scan.gd)と[全身交差検査](check.py)を参照。隣接面は除外した。
- [外皮の体積計算](../src/volume_coeff.py)では、領域の変形係数を変えたときに生じる符号付き体積差を3次式として事前計算。筋肉など他の形状キーに依存する項も保存する。[個体の変更時](../app/depot.gd)に必要な係数を求める。毎フレームの体積計算は行わない。骨姿勢や全身倍率を掛ける前のローカル座標で比較する。
- Distribution を1にすると腹へ360 mL、ArmShare を1にするとMの上腕に215 mL、Fの上腕に120 mLを大腿から移す。どちらも負にすると逆方向。両方0で Fat を1にすると、腹に650 mL、大腿に770 mL、上腕にMは335 mL、Fは190 mLを加える。各値は両側の合算で、個別原本の試験用設定。
- 編集原本の SkinM/F には DepotArm、DepotBelly、DepotThigh、Biceps、Quadriceps のキーがある。SupportM/F の表層を外皮から約2 mm内側へ置き、近景の係数を共用。LegacySupport は比較用に非表示。現段階は表面の追従を比較する代理層。骨や筋端から腱と脂肪の実厚を計算して皮膚を決める工程、深層での組織同士の接触は未達。上腕と大腿の内部も図示用で、全筋の解剖学的な付着は未確認。
- P2.15で[胴体視点とタイトルが重なった](../evidence/body15/torso.jpg)。[P2.16](../evidence/body16/rest.jpg)では中心を128 mm上げ、D視点だけタイトルを消した。横並びのF6は両者の間隔を広げた。[P2.14上限](../evidence/face14/f0397.jpg)と[P2.16上限](../evidence/body16/ears.jpg)を比較。P2.15は[マニフェスト](../evidence/body15/manifest.json)と失敗記録、操作の前後のカーソル画像のみを保持し、試遊一式は修正後のP2.16を採用した。

### Windows で取得した外皮

[計測表](../evidence/body16/sections.log)の上腕・腹・大腿それぞれの中心と上下15 mmの水平断面で前後幅を測定。片側の手足と胴体は別々に集計。中心はMで1298、1075、733 mm、Fで1216、1020、695 mm。表は中心の前後幅をmm単位で示す。

| 条件 | M上腕 | M腹 | M大腿 | F上腕 | F腹 | F大腿 |
|---|---:|---:|---:|---:|---:|---:|
| 基準 | 113.71 | 187.79 | 165.53 | 77.96 | 167.67 | 136.19 |
| 上腕筋＋1 | 138.20 | 187.79 | 165.53 | 100.38 | 167.67 | 136.19 |
| 大腿筋＋1 | 113.71 | 187.79 | 190.22 | 77.96 | 167.67 | 161.29 |
| 腹へ配分 | 113.71 | 193.91 | 160.12 | 77.96 | 175.16 | 129.79 |
| 上腕へ配分 | 118.21 | 187.79 | 162.32 | 83.27 | 167.67 | 134.09 |

[入力と表面のハッシュ](../evidence/body16/volume-run.jsonl)は各操作区間の末尾で記録。[実機から取得した差分](../evidence/body16/surface.npz)から51種類を再構成してSHA-256を照合し、交差0。実機の単独配分による体積誤差は最大0.000349 mL。複合条件の最後はMの上腕への配分だけを変更し、Fは頂点列が一致。F10後の別PIDで両者の設定と安静時の頂点列が一致した。[実機の自動操作ログ](../evidence/body16/audit.log)を参照。本人の試遊は未実施。

## 再現

[固定の検証ソース](https://github.com/mereep11001zzz-sketch/livs/tree/bd87dea049ac2dc11809ed53c23e8eb28cf2276b/game/p2)を起点にする。Windows、Godot 4.5.1.stable.official.f62fdbde1と同版のWin64 releaseテンプレート、Blender 4.4、Python 3.12、NumPy、Pillow、FFmpeg 7.1。リポジトリ直下のPowerShellで $godot と $ffmpeg に実行ファイルの絶対パスを設定する。生成先はそれぞれ新しい作業先を使う。保存済み証拠の再検算は成果物コミットにある volume/audit.py と volume/sections.py を使う。

```powershell
$g=(Resolve-Path game/p2).Path
python "$g/build.py" --godot $godot --out ../export16
python "$g/volume/audit.py" $ffmpeg
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/volume/sections.py"
```

[表情の測定用コピー作成手順](../face/README.md#再現)の $scratch を作る部分を現行の5原本とスクリプトで実行し、次へ進む。比較用の before.csv を作る場合だけ、P2.14 の原本と同版の変換コードで生成したフォルダーに baseline.py を適用する。

```powershell
$env:LIVS_VOLUME_OUT=Join-Path $scratch measure.raw
& $godot --headless --path $scratch -s "$g/volume/scan.gd" --quit-after 40
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/volume/check.py" -- $env:LIVS_VOLUME_OUT $scratch ../check16.csv
```

[専用D領域の入替と安全確認](../REPRODUCE.md)を行う。画面操作の前後は必ず標準矢印・I字の実描画を白黒両背景で確認。未確認・異常なら画面操作せず、補助ポインターを維持する。試験用の $link と $exe は同じものを使用。常設先、本人のセーブ、既存のショートカットを使わない。[開始前](../evidence/body16/before.png)と[終了後](../evidence/body16/after.png)。

```powershell
foreach ($s in 'bench','volume','restore') {
  python "$g/play_win.py" $link $exe P2.16 "../runs16/body/$s" --suite $s
}
foreach ($s in 'full','restore') {
  python "$g/play_win.py" $link $exe P2.16 "../runs16/$s" --suite $s
}
```

証拠の新規作成は別コピーの空の evidence/body16 に before.png と after.png を置き、dist にその版のマニフェストを用意して `python game/p2/volume/collect.py ../runs16 $ffmpeg $scratch`。再ビルド時に体型データが変われば新しい検査が必要。異なる版の証拠を混ぜない。

原本の変更自体を再現するときは、$prev にP2.14の game/p2 を指定して、作業用の別フォルダーへ次のように出す。既に加工済みのP2.16には重ねて適用しない。

```powershell
$out=(New-Item -ItemType Directory ../volume-study).FullName
foreach ($m in 'Adults','Forearm') {
  blender --factory-startup -b -Y "$prev/master/$m.blend" --python-exit-code 1 --python "$g/src/regions.py" -- "$out/$m.blend"
}
```
