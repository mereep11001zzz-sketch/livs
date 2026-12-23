# F01 成人女性の設計検証原本 DV01-01

作業枝 `work/livs-g1-design-validation-r01`、固定起点 `a75259de77c13d53f226f7858a8a1692f8fa199f`。[本人決定 B](../../README.md) に基づく初回中間原本。正式採用、製品モデル、エンジン実装、ゲーム試験には進めていない。

## 開き方と範囲

[編集原本](source.blend) を Blender 4.3.2 で開く。1 フレーム目が自然立位、2 フレーム目が A ポーズ。正面は +Y 側、本人の右は +X、上は +Z。1 BU = 1 m。両足首中心の中点の床への射影を原点とした。[共通仕様](../CONTRACT.md) に従い常に `Underwear` の `Bra` と `Briefs` を表示した状態で全身を比較する。髪と原画衣装は別比較。カメラ・照明と図版は共通工程で読み込み後に設定する。

- [採用原画](../../../human-liv-adult-reference-r02/original-concept.png) を実画で確認した。Git blob は `c9d777bff939f41ff35353ca043510a573b4aaa0`。上段右の全身と下段右の顔、[観測台帳 R04](../../../human-liv-face-identity-r04/landmarks.csv) を手掛かりに、1700 mm 基準で個別に立体を設計した。成人男性・旧立体・他者の完成メッシュ・補完四面の形状や回帰係数は取り込んでいない。画像からの自動立体化も行っていない。
- 決定値は成人 F01 の身長。奥行、頭頂、耳の大半、真横・後ろ、衣服下の体表、指の屈曲、関節中心、A ポーズは今回の補完案。下着内は連続した簡略体表で、身体の私的部位の細部は設計対象に含めない。
- [設計点](landmarks.json) は mm。face の名称は R04 の画面左右に対応。眼球前面の瞳中心と、各部位の近傍で選んだ実メッシュ頂点を記録した。耳根などの見えない箇所は仮の接続位置を記録し、原画誤差から除外する。joints と joints_A は提案中心、extra は手指・足趾の根元から末節側への設計中心。骨形状や個々の指節関節を実測した値ではない。

## 再生成

Linux。初回環境の Python 3.12、NumPy 2.3.5、SciPy 1.17.0、scikit-image 0.25.2、Blender 4.3.2 を使用した。このディレクトリから次を実行する。出力先にはまだ存在しないディレクトリを指定する。既存の `source.blend` は上書きしない。

```sh
bash build.sh "$PWD/rebuild"
blender --background --factory-startup --disable-autoexec -t 2 rebuild/source.blend
```

- [build.sh](build.sh) から [generate.py](generate.py) を実行し、作業用の `surface.npz` と `landmarks.json` を出力する。[assemble.py](assemble.py) が空の Blender シーンに取り込み、無彩色の材質、下着の別コレクション、同一頂点の変形キーを作り、圧縮した `source.blend` を保存する。NPZ は再生成時の中間物。保存後の Blender 原本の表示に不要。
- [portrait.py](portrait.py) で頭蓋・顎・頬・眉稜・鼻唇・耳輪を高さ別の断面と局所形状で記述し、眼の外形と上下瞼を同じ眼球曲面で設計した。[figure.py](figure.py) は頸部、肩帯、胸郭、骨盤、上肢、下肢の断面を連続させる。[digits.py](digits.py) は左右の手指・足趾、足底支持域とアーチを別々の輪郭で加える。[field.py](field.py) の曲線補間と符号つき形状場から [scikit-image の marching_cubes](https://scikit-image.org/docs/0.25.x/api/skimage.measure.html#skimage.measure.marching_cubes) を用いて各領域を抽出し、[seams.py](seams.py) で手首・脚・首の断面ループを縫合した。
- [surface.py](surface.py) の `Eye.R` と `Eye.L` は眼窩と対応する別の閉曲面。虹彩と瞳は同一眼球面上の灰色の明度差で区別。眼瞼、眉の隆起、口裂、鼻孔のくぼみと耳は `Body` の一部。[garments.py](garments.py) は同じ体表から襟ぐり・肩紐・脇・腰・裾を切り出し、内外面と端を閉じる。肩を左右それぞれ約 31.5° 広げる際、実際につながる体表上の重みを用いてブラに追随させる。パンツには腕の変形を与えない。[landmarks.py](landmarks.py) で自然立位の顔点、提案中心と腕の変更点を出す。
- 統括の MCP 動作確認と分け、本原本は既存 MCP の関節試験用 model_blockout を使用せず、同じ Cloud の Blender CLI と bpy を使用。外部ファイル参照やスクリプトの自動実行は表示に不要。処理には [NumPy](https://numpy.org/doc/stable/)、[SciPy](https://docs.scipy.org/doc/scipy/)、scikit-image の公開 API を用いた。各ライブラリの再配布や外部のモデル素材は含まない。

## 初回に残す検証課題

- 眼球外側の露出と頭頂の段差を修正した。眉山と上眼瞼の角度、耳の後縁の厚み、鼻柱・鼻翼、頬から顎先への個人差は同一角度の原画比較が必要。眼球の曲率・接触は外観の設計補完で、角膜・瞬目・視線の解剖学的な試験は未実施。
- 試作で手首の境界向きが逆になったため、開いた局所メッシュの向きを原点からの距離に依存せず判定するよう修正した。下着の接触箇所、腕を開いたときの腰や脇の引きずりも修正。肩の盛り上がり、肘と膝、掌から指の起伏、末節・趾先の扁平な面、足裏と下着端の仕上げが次の検査対象。
- 静止 2 姿勢の中間原本。骨・筋・脂肪・皮膚・内臓の実体分離、表情や把持、歩行、布と動作の物理、実ゲームは未検証。表面の連続と技術検査、原画と同じ人物に見えるかの審査を分ける。
