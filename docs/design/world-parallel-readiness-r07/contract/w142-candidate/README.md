# WORLD142｜独自ネイティブ実行・固定FX01検証室
**候補実装。LIVS製品採用、Win32操作、ゲーム本編、FPS合格ではない。**

## ソース
- W141 固定 `85d698b97ec2bbd106b0548e4234e68380760365` と W133 `45781b1303f221d1689632aa636aaeecbb51374d` の engine/ 全 Git tree を照合し一致。旧 C++ ソースと cgltf（MIT、既存の第三者パーサー）を `prior/engine/` に保存、Git blob と再ハッシュを照合。旧原本に変更なし。旧GLB人体fixtureは新試験の依存ではなく保存対象外。
- W141 自作GLB `FX01-original.glb`（SHA256 `55405bf51596f536e8d10d1feb876ea454d08bc05eb7ef7cf1aec0964be1d217`）は実行時にもSHA照合する。旧ネイティブ load_glb と 0-swing の pose() に実頂点を入力、ヒンジ単位で回転し実際の頂点をCPU rasterizerで表示。既存のC++ rasterの独立候補拡張。ドアはアクターのswingを適用しない。
- 独立した専用native CMake target（旧エンジンの実行器を上書きしない）。現環境ではCMakeが未インストールなので、g++による実ビルドを `build.sh` で実行。OpenSSL libcryptoはSHAにのみ使用。Unity/UE/Godotなし。
- `src/main.cpp` は60Hzの世界ステップ、スクリプト/標準入力共通dispatch、所有者/ren権限、改訂番号、同一要求再送、2個体、移動の球形接触、独立自律用fixture経路を実装。**W141 SQLiteの全状態を同一権威で実行するものではない**。同じID・座標・処理の部分集合を独立に比較する候補であり、世界/経済/施錠/ネット同期の実機能には未到達。
- 床面境界のみ、人体ではなく半径150mmの球。開閉途中は保守的連続角度判定（安全に非接触を証明できないと拒否）、任意の物理反力や中間停止は未検証。
- W141 2.05mのGLBが対象。旧W131 2.02mは別規定のまま、2.035mに5mm球を置く比較だけ行う。2.02mを欠陥とは呼ばず、正式高さも決めない。

## 実行
```sh
./build.sh
./build/livs_block FX01-original.glb --run standard.txt - my-run 0 1
./build/livs_block FX01-original.glb --input - - my-input 60 1
# 標準入力例: door A 90 req1 aya 0 / wait 120 / move 1 0 （各行）; EOFで保存
./build/livs_block FX01-original.glb --run standard.txt my-run/state.txt next-run 120 0
python test.py
```
出力フォルダは新規。入力行は厳密な整数・コマンド限定。出力は状態、ダイジェスト、各tick JSONL、始終点PPMと対応する状態JSON、実GLBとの寸法・頂点照合JSON。cadence 0は**ループ中描画なし**（始終点描画あり）、60/120は各tick 1/2回CPU描画を強制する合成cadenceで、実レート測定ではない。detail 0/1は床材と照光率が変化するが、状態計算は変えない。
状態保存はcanonical textとSHA256 sidecar。受理履歴からドア改訂/角を再照合するが、署名や信頼済み外部アンカー、クラッシュ時のatomic write、全面不正改変防止はない。標準入力は直接同じdispatchを使うが、実時間OSキーイベント窓/Windows表示ではない。

## 実行結果
- Author V1 43/43、V2 45/45（基準の43＋改変revisionと誤SHA negative）。独立QAはV1で本来拒否すべきrevision改変を受理する不合格を発見。V2で修正、独立90 PASS/3 unknown（別のsweep holdout 42 PASS）。正式な汎用保存安全の認定ではない。
- 基準: A90° rev1/B0° rev0、同一要求再送でrev不変。何もしないtick120から独立errand、tick223到着1回。243 tick終了時に同一状態。60/120合成描画243/486回とループ中描画なし、detail違い、標準入力の実行すべて保存＋各tick JSONL完全一致。detailは画像が異なる。保存後別プロセスで再開し同一結果・画像・全trace連結一致。
- 37°の独立保持試験、球接触、開閉途中干渉、権限不足/古いrevision/要求衝突、正しくないGLBの1byte改変を実検査。0/37/90°で実頂点と同じ回転の境界8頂点誤差最大約6.10e-8m。2.035m・半径5mm球は2.02m短葉を非接触、2.05m試験葉と接触。これは高さ比較規定であり本番高さの変更とはしない。
- rootの実W141 SQLite独立試験: 開閉・権限・順序・同一要求、37°など10/10部分集合一致。別のW141保存A37°を検証し、その角・改訂・対応する受理要求だけをこのネイティブfixtureへロードして実render。全状態移行や共通SQLite書戻しではない。
- `WORLD142-native-room.png` と `WORLD142-native-detail.png` は実CPU PPM比較（V1/V2同じ4つの元PPMをバイト比較済み）。原PPMを再現可能なよう `evidence/raw-frames.zip` に全バイト保存し、解凍再読込全件SHA照合。旧V1原証拠も `history-v1/raw-evidence.zip` とmanifestに維持。
- テスト再実行はまず別のクリーンなコピーで `evidence/` の既存原本は移動してから実行すること。原本を再実行で上書きしない。
