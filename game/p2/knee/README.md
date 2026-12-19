# P2-01・02・03・06　膝蓋骨と膝の伸展機構

開始時点のレビュー枝、作業ツリーとも[P2.37](https://github.com/mereep11001zzz-sketch/livs/tree/9de7e4418a16b927a08e752ad9ad91e58c53452b/game/p2)と一致。未コミットなし。成人男女の通常原本と専用前腕の原本を対象にする。成長比較、髪、顔とP0・P1の原本は維持。

## 参照と条件

- [Gray 1918年版、図255](https://commons.wikimedia.org/wiki/File:Gray255.png)の右膝蓋骨前面と[図256](https://commons.wikimedia.org/wiki/File:Gray256.png)の後面を実物で確認。幅のある上縁、下端の頂点、後面の非対称な関節面、膝蓋靱帯側と大腿四頭筋側を区別する。両図はパブリックドメイン。図は参照のみ。
- [Coxほか、StatPearls、NCBI Bookshelf NBK519534](https://www.ncbi.nlm.nih.gov/books/NBK519534/?report=reader)の構造・機能の記述。上面に大腿四頭筋腱、下端から脛骨粗面に膝蓋靱帯がつながるよう別々の付着点を用意。掲載版の記述のみ参照。図1への直リンクは認証画面で未確認。上記Grayの両図を使用。
- [Nhaほか、J Orthop Res 2008、26巻1067〜1074頁](https://pmc.ncbi.nlm.nih.gov/articles/PMC3740383/) の結果と図4A・Bの説明。8人の荷重下ランジでの屈曲に伴うわずかな内側移動と、それに続く外側移動を参考にする。姿勢ごとの移動を大腿骨基準で測る。
- [Hamaiほか、Int Orthop 2013、37巻1477〜1482頁](https://pmc.ncbi.nlm.nih.gov/articles/PMC3728417/) の結果と図3〜5の説明。健康な9膝の動的屈曲で計測された大腿骨に対する膝蓋骨の回転比を参考に、安静からの膝屈曲の約0.66倍を試作。関節中心の定義や骨端の大きさはLIVS側の個体に合わせ、被験者の移動量をそのまま男女の基準にしない。両論文とも参照のみ。図表、計測データ、外部実装の同梱なし。PMC1945121 の本文は認証画面で未確認。

## 旧版の実測と見直し

[以前の安静時検査](../evidence/toes37/knee.csv)と[実行中の姿勢](before.csv)。[Godotのヘッドレス採取](probe.gd)と[旧版の検査](previous.py)。M/F、近遠、両側でしゃがみ11段階、歩行36画面、低い姿勢の歩行36画面。旧版は膝蓋骨が下腿と同角度で回転し、通常歩行で288膝全件が皮膚と交差。低い姿勢の歩行では三角面の交差0だが、288膝とも膝蓋骨の中心が外に出ていた。大腿骨基準で膝蓋骨方向へ測った前方外皮は、約85度屈曲した女性の軽量版で関節中心から約2.4 mmしかなかった。

P2-01・03は膝蓋骨と両端の付着、骨と外皮、骨同士、外皮の折れを検査。外皮との面の交差0に加え、横方向3本のレイの多数決で中心が外皮内にあること。P2-02は大腿・下腿・骨盤と筋量などの変更に支点が追従すること。P2-06は近遠・歩行と静止・低い姿勢を区別し、足元、手の把持と実行負荷の回帰も調べる。組織の変形は試作で、実際の関節圧を推定しない。

## 変更と再現

成人男女と専用前腕に左右の Patella と Wrap を追加。前者は大腿骨基準で回転し、膝蓋骨下端から脛骨粗面への距離を維持。後者は前側を膝の半角で駆動する。大腿骨の二顆と溝、脛骨上端、腓骨頭、膝蓋骨、膝蓋靱帯、大腿四頭筋腱、既存の大腿前面筋束の遠位端を編集。専用前腕には従来通り内部層はない。計測単位は身長の一括倍率を掛ける前のモデル mm。局所の長さ変更は含む。軟骨、半月板、膝窩の筋組織全般、膝蓋大腿関節の接触圧や実人の皮膚の動きは検査外。

- 1回目は基本664膝中4膝で脛骨の交差。体型変更1,496膝中55膝に問題。脛骨後面を見直し、前側の外皮が曲げた時に失う厚みを補正。
- 2回目は骨・腱・靱帯と外皮の交差が消えたが、F軽量版の膝内側に長い斜めの辺ができ、基本41膝、体型変更41膝で外皮同士が交差。Fでは膝から下108 mm、上105 mmの頂点を保護し、上半身の削減数を維持。
- 3回目は両試験で交差0。初回の描画では骨の頂点色が未定義で層切り替えに失敗。皮膚の色を維持し、内部用に白を初期化して、膝蓋骨を琥珀色で識別。修正後623画面の入力と描画を再実行し、両膝の再計算と照合。次はWin64で同じ操作と独立した追加体型の検査。

`game/p2` から実行。既存の編集原本を使う場合、最初のループは不要。変更前のP2.37の2原本を別途 $old に置いた場合のみ、空の $dest に編集工程を再現する。Blender 4.4.0、Godot 4.5.1 stable と同版テンプレートを使用。

```powershell
foreach ($s in 'Adults','Forearm') {
    blender --factory-startup -b -Y "$old/$s.blend" --python-exit-code 1 --python src/knee_rig.py -- "$dest/$s.blend"
}
python build.py --godot $godot --out $export
```

[生成する断面](../src/knee_form.py)・[編集工程](../src/knee_rig.py)・[実行時拘束](../app/knee_track.gd)・[入力と採取](../app/knee_run.gd)。左右の支点、骨・付着点、外皮ごとの検査は [replay.py](replay.py)。中央の大腿筋束は上端側の接続距離だけを測り、四つの骨と二つの腱・靱帯の衝突検査とは分ける。膝中心の上下142 mmに全頂点が入る内部三角面、上下218 mmの外皮を検査。cap_vertex_gap は骨頂点から三角面までの最小距離。面間の厳密な最小距離を表す値ではない。

## Win64で見つかった追加の問題

[P2.38の実行](trial/result.json)で交差を防げても、[しゃがみの735画面目（0始まり）](trial/0735.jpg)で男性の膝の辺長比p05が0.721となり、従来の0.75超という基準を外れた。[同じフレームの計測](trial/full-frame.json)。[この版](trial/LIVS-P2.38-Win64.json)は試行記録のみ。比較できるよう画面IDも修正版と区別する。

修正版では外皮の厚み補正後に48回の局所的な辺長調整を加えた。3.8 mmまで動かす初回調整では細身のM軽量版で骨頂点と外皮の最短距離が1.886 mmに縮んだ。比較の余裕を2 mm超に取るため、前方のみ移動量を最大半分にする。これは造形上の検査値で、人体の皮膚厚基準ではない。角度の検証には、最終行列から下腿の3次元回転の軸と角度を取り直す。矢状面に投影したときの差を別に報告する。

## 同じ膝を同じ姿勢で比較する

| 状態 | 皮膚 | 骨 | 伸展機構 |
|---|---|---|---|
| 安静 | ![安静時の皮膚](../evidence/knee38/knee-rest-skin.jpg) | ![安静時の骨](../evidence/knee38/knee-rest-bone.jpg) | ![大腿四頭筋腱と膝蓋靱帯](../evidence/knee38/knee-rest-tendon.jpg) |
| 中間 | ![屈曲途中](../evidence/knee38/knee-mid-skin.jpg) | ![膝蓋骨の角度](../evidence/knee38/knee-mid-bone.jpg) | ![屈曲途中の腱と靱帯](../evidence/knee38/knee-mid-tendon.jpg) |
| しゃがみ | ![しゃがみ](../evidence/knee38/knee-deep-skin.jpg) | ![屈曲時の骨](../evidence/knee38/knee-deep-bone.jpg) | ![屈曲時の腱と靱帯](../evidence/knee38/knee-deep-tendon.jpg) |
| 斜め | ![斜め](../evidence/knee38/knee-oblique-skin.jpg) | ![斜めの骨](../evidence/knee38/knee-oblique-bone.jpg) | ![斜めの腱と靱帯](../evidence/knee38/knee-oblique-tendon.jpg) |
| 正面 | ![正面](../evidence/knee38/knee-front-skin.jpg) | ![正面の骨](../evidence/knee38/knee-front-bone.jpg) | ![正面の腱と靱帯](../evidence/knee38/knee-front-tendon.jpg) |
| 歩行中に一時停止 | ![一時停止](../evidence/knee38/knee-frozen-skin.jpg) | ![一時停止の骨](../evidence/knee38/knee-frozen-bone.jpg) | ![一時停止の腱と靱帯](../evidence/knee38/knee-frozen-tendon.jpg) |

各行は層を切り替えた27画面で、外皮と姿勢行列のハッシュが一致。[実行ログ](../evidence/knee38/knee-run.jsonl)・[対応表](../evidence/knee38/knee-stills.json)。しゃがみ約84.8度に対し両者とも膝蓋骨は約56.0度。旧版は同じ角度だけ下腿と共に回っていた。

[基本664膝](../evidence/knee38/pose.csv)・[体型変更1,496膝](../evidence/knee38/edge.csv)・[固定後12組480膝](../evidence/knee38/extra.csv)・[Win64の623画面2,492膝](../evidence/knee38/live.csv)で、対象の内部同士、外皮との交差、外皮の非隣接面同士の交差は0。膝蓋骨の中心が外に出た例も0。実機の骨頂点から皮膚まで最小2.673 mm、付着のずれ最大0.227 mm未満。両膝の最終姿勢から算出。左右の膝が同時に映っているわけではなく、画面はMとFの左膝を並べる。

**伸び縮みは未達。** [辺長の再計算](strain.py)では、同じ体型・解像度で膝中心から80 mm以内に中点がある安静時1 mm以上の辺を追跡する。全身のしゃがみで下位5％点は男性0.863、女性0.886に改善。上位95％点は男性1.322、女性1.300で、P2.37の1.119、1.126より伸びが強い。[全画面の記録](../evidence/knee38/strain.csv)では通常歩行の3件が下位5％点で0.75以下。最も縮む辺は0.416倍、最大に伸びる辺は1.554倍。姿勢ごとの辺長比で、実在する皮膚のひずみを表す値ではない。

| 276　左 | 291　右 | 292　右 | 338　局所最小 | 511　局所最大 |
|---|---|---|---|---|
| ![左膝](../evidence/knee38/motion-276.jpg) | ![右膝の計測と同時刻](../evidence/knee38/motion-291.jpg) | ![同・次の画面](../evidence/knee38/motion-292.jpg) | ![しゃがみ途中](../evidence/knee38/motion-338.jpg) | ![軽量版](../evidence/knee38/motion-511.jpg) |

[問題の辺と安静時の位置](witness.csv)を左右の実行用メッシュで特定した。276、291、292画面で0.75倍以下の延べ103辺はすべて支点から後方43.475〜60.446 mm。338画面で縮む7辺も後方。511画面で1.30倍以上に伸びる36辺は前方にある。次は膝裏の歩行中の縮みを減らし、しゃがみ用の補正、膝蓋骨と皮膚の余裕、接地を再検査する。軽量版の拡大表示では切断端のぎざつきも残る。膝の断面と発達段階、全身の組織層、頭髪の生え際・艶・毛先は引き続き別の検証が必要。

## 同じ検査を繰り返す

試験前のカーソルの実描画と終了後の画像を確認。P1と同じ検査で矢印・文字選択が異常なら画面操作はしない。実際に使った先は D ドライブの LIVS-P2-bb2e74f 内にある trial 専用。常設のショートカット・保存先と分離している。P2.37、P2.38、P2.38aは同じ試験用リンクで、ZIP内の全5ファイルを照合してフォルダー単位で交換。初回のP2.38は上記の失敗記録だけを残す。P2.38aの実行結果は [試験ごとのPID・パス・ハッシュ](../evidence/knee38/audit.log) と各 result.json に記録。以下はリポジトリ直下から実行する。$godot は 4.5.1 stable の console 版、$ff は ffmpeg 実行ファイル。$link と $exe は展開・照合済みの使い捨て試験先だけを指定する。$run は試験専用の空ディレクトリ。

```powershell
$g='game/p2'
$ev="$g/evidence/knee38"
foreach ($job in 'body/knee','body/restore','leg/foot','full','restore','perf/bench') {
    $suite=Split-Path -Leaf $job
    python "$g/play_win.py" $link $exe P2.38a "$run/$job" --suite $suite
    if ($LASTEXITCODE) {throw $job}
}
```

実機は起動、F12、終了をWin32メッセージ、各操作をゲーム内の入力イベントで実行。bench 以外は入力を毎秒30ステップで記録し、動画の1フレームと1対1に対応させた。負荷は画像記録を止めた別プロセスの壁時計時間。Windows操作なしで既存証拠を再検査する場合は次の通り。$bake は空の作業ディレクトリ。

```powershell
python "$g/knee/audit.py" $ff
foreach ($s in 'Adults','Forearm','Growth') {
    blender --factory-startup -b -Y "$g/master/$s.blend" --python-exit-code 1 --python "$g/src/bake.py" -- $bake
}
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/src/correct.py" -- $bake
foreach ($s in 'Hair','Oral') {
    $script=$s.ToLowerInvariant()+'_bake.py'
    blender --factory-startup -b -Y "$g/master/$s.blend" --python-exit-code 1 --python "$g/src/$script" -- $bake
}
python "$g/knee/check.py" $bake --godot $godot --jobs 3 --gait
blender --factory-startup -b -Y --python-exit-code 1 --python "$g/knee/strain.py" -- $bake "$ev/knee-run.jsonl" "$ev/knee.npz" strain.csv witness.csv
```

[check.py](check.py)は12ファイルを検証し、別の一時プロジェクトで[基本](probe.gd)・[境界と追加体型](bounds.gd)・歩行を再実行。追加の12組には修正版ソースの先頭12桁を種に使用。実機の表面と行列は各フレームのSHA-256をキーに同一データを一度だけ [膝](../evidence/knee38/knee.npz) と [足](../evidence/knee38/foot.npz) に保存。再解析では記録した入力と姿勢行列を使用し、頭から順に11表を照合する。[collect.py](collect.py)は新規記録に対する動画、代表画面、ログの収録用。保存済みの動画は上書きしない。
