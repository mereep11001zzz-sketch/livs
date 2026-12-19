# P2-03・06　解放時の撮影範囲

起点 [e4c7a29](https://github.com/mereep11001zzz-sketch/livs/tree/e4c7a29bd38d292653ce787fd768c662b6484c9b/game/p2) はリモート先端と同一。P2.33で[小物が床に落ちた後の頭頂](../evidence/limb33/extremities-FX1-release.jpg)が切れた。通常の解放で使用する正投影の高さが1.76 m、中心が床上0.70 mのため。小物の安静表示と同じ2.44 m・中心1.04 mに揃える。Gで解放した瞬間に小物の寄りのズームを戻す。明示的に選んだ腕・肘の拡大と解放後の手動ズームは対象外。

Godot 4.5.1の[Camera3Dの正投影とunproject_position](https://docs.godotengine.org/en/4.5/classes/class_camera3d.html#class-camera3d-method-unproject-position)の仕様を適用。参照のみ。画面座標は1152×648、人物領域は左の884×648。投影の上下左右と、実際の映像で抽出した輪郭の余白を別に計測する。上下左右24 px以上を今回の試作基準とする。把持と落下の位置、指の接触、操作と保存状態をP2.33と照合する。
