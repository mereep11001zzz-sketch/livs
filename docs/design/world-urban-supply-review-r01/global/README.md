# WORLD105 世界都市拠点・陸地接続候補 R01
比較候補。地形・交通容量・居住能力の正式合格ではない。W104のスクリーン済75%人口配分をそのまま入力し、W105の人口格子を用いた。

## 結果
- 全172国の既存356拠点を全ID・位置固定。W73予算式の増加国30に41候補を追加、合計397。予算式で減少する41国も既存拠点を削除しない。
- 同国陸地4近傍接続（経度シーム接続を含む）323成分。都市人口3.5億のうち、陸続きの同国内拠点がない比較対象は既存880万7334人→追加後338万5685人（約61.56%減）。航路が存在しないという判定ではない。
- N08 日本→ミナシロ: 3→4拠点、第三主島23万8866都市人口を同国陸続き候補に追加。旧25万3022→1万4156。R4地形の勾配を使った厳しい局所検証は別資料で、6%診断でなお192万6659人が未割当。
- N10 ドイツ→エルヴァン: 1→3、陸地のみの距離加重平均151.777→48.017km。直線でなく陸地4近傍の球面距離最短経路。ただし道路・実所要時間とは無関係。旧中心ベルクレアとIDを維持。
- N09 インドネシア→サロマヤ：陸続き同国拠点なし139万9005人が残る。多島国家は単一の陸続き居住圏ではなく、港湾・渡航・独立生活圏を合わせて設計する。新規割当で母集団が変わるため平均距離の旧新差は同一人の短縮ではない。
- N08/N10の3追加位置は局所地形班から正確なセルで受領。残る38は地形の詳細な道路成立性を検証していない全球候補。いずれも新規設計ID（W105）、現存世界のLive実IDではない。

## データ
countries.json 172国、hubs.json 397拠点、components.json 321件（人口あり又は拠点あり、323成分のうち2成分は人口・拠点なし）、catchment-maps.npz (old_hub_index/new_hub_index uint16) は都市人口があるセルだけを地理接続で割当、0は割当なし又は人口なし。map_indexはhubs.jsonと照合。位置・名称・世界内の役割は変更しない。W85既存同国道路/航路候補IDは情報として記載、運行有無はすべて未確定。

## 再現
資料階層を展開して以下を実行（DESIGN_ROOTはdocs/design）:

    python global/build-global-hubs.py "$DESIGN_ROOT" population/population-candidate.npz "$DESIGN_ROOT/world-population-urban-visual-r01/city-audit/W73-hub-budget-regression.json" "$DESIGN_ROOT/world-population-urban-visual-r01/population/country-comparison.csv" "$DESIGN_ROOT/world-resources-r01/resources-candidate.npz" global global/local-hubs-import.json
    python global/validate-global.py "$DESIGN_ROOT" population/population-candidate.npz "$DESIGN_ROOT/world-population-urban-visual-r01/population/country-comparison.csv" global
    python global/draw-global-hubs.py "$DESIGN_ROOT" population/population-candidate.npz global

W101 recovered原本のmaterializeが必要な場合はそちらの手順を先に実行。12%・6%等の勾配制約を導入した候補は局所都市資料に分離。

## 次の依存
都市数の算定ではなく既存356＋追加41の候補拠点。採用後にW73の領域契約（172国＋356拠点=528）を移行する場合、単純に397＋172=569という基本数になるが、未接続生活圏・地方・島の独立区分も明示して再計算。古い地区IDの再割当は禁止。交通・水・食料・電力・教育・医療・住宅等の供給能力、W78ブランド配置・歴史・生活開始候補は別途照合。P063とその他参照陸形の不一致により、人口の正式採用は保留。
