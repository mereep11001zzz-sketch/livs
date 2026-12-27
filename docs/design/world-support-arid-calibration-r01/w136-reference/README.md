# WORLD136 内部支持・外周の一次資料を同一座標に接続する設計診断
**人体を再建するための独立した集団統計と定義。個人MRI、CT、人体スキャン、既存メッシュを取得・流用していない。** 実測姿勢差・集団差・測定範囲を維持し、数値を人体の厳密な合格値としない。

## 一次資料と数値（引用は集団統計のみ）
1. **Harrington et al. 2007, Prediction of the hip joint centre in adults, children, and patients with cerebral palsy based on magnetic resonance imaging**, J Biomech 40:595–602. [PubMed](https://pubmed.ncbi.nlm.nih.gov/16584737/), [Oxford](https://ora.ox.ac.uk/objects/uuid%3A4bab07c0-b0e5-4a65-a3a0-e57299aab8d8)。成人8、健常小児14、脳性麻痺小児10。大腿骨頭球フィットを骨盤座標系へ配置。既存3回帰の成人最大誤差31mm。予測は骨盤幅だけでなく深さ、脚長と方向で異なる。原論文の全回帰係数までは未確認。
2. **Seidel et al. 1995**, [PubMed](https://pubmed.ncbi.nlm.nih.gov/7673267/)。軟組織を除いた成人骨盤65（女35、男30）。各ASISから内側へ骨盤幅14%、後方へ骨盤深さ34%、下方へ骨盤高さ79%が寛骨臼縁中心の推定、方向別平均誤差5.8/3.0/3.5mm。測定の定義・原点がHarrington MRI大腿骨頭中心と同一ではないため適用せず診断参考。
3. **Mullaji et al. 2010**, [PubMed](https://pubmed.ncbi.nlm.nih.gov/19730854/)。医療目的の横断CT成人200。両ASIS間227±16mm、両大腿骨頭中心間160±8mm、骨盤正中から頭中心80±4mm。両者相関0.35。男女差あり。皮膚臀幅をASIS幅や股関節中心幅に置換しない。
4. **Arand et al. 2019 (3D statistical model of the pelvic ring)** [原論文](https://pmc.ncbi.nlm.nih.gov/articles/PMC6365482/), [PDF](https://onlinelibrary.wiley.com/doi/epdf/10.1111/joa.12928)。日本人・外傷なし骨盤CT 50（30M/20F）、平均74.9±16.9歳。Table1実測集団中央値：M/F両ASIS234.6/236.6mm、AIIS192.2/184.9、坐骨棘94.9/100.7、仙骨岬角–恥骨結合108.6/118.8。モデル平均と原測定中央値を分離。高齢集団、若年P0の直接基準にしない。
5. **Maden-Wilkinson et al. 2014** [原論文PDF, Tables1–3](https://elib.dlr.de/87974/1/2014%20P.152%20Maden-Wilkinson%20Thigh%20and%20femur%20volume.pdf)：若年M20（22.4±4.5歳、1.81m、72.8kg）/F18（22.1±4.5歳、1.67m、61.7kg）、高齢M25/F28。優位側大腿のMRI体積積算とDXA大腿骨長（大転子近位→外側顆遠位）。若年M/F femur454±16/415±17mm、近位から60%断面骨面積6.3±.8/4.9±.5cm²。名目骨体積285/200cm³は特定面積×長さで真の骨体積ではない。大腿筋体積4549±740/2905±407cm³、四頭筋2240±366/1368±204、その他2309±431/1536±238。筋の測定区分とLIVSの切断範囲は照合必要。
6. **Reference values for volume, fat content and shape of the hip abductor muscles in healthy individuals from Dixon MRI**, [UCL著者受理稿 pp5–13,23](https://discovery.ucl.ac.uk/id/eprint/10139241/1/GlutealMusclesInHealthyIndividuals_accepted.pdf), [DOI](https://doi.org/10.1002/nbm.4636)。健常M31/F20、M平均32.5歳/180cm/74.3kg、標準仰臥位、3T Dixon腸骨稜～小転子（GMAX/TFL遠位は範囲外）。筋ごとの側別ラベルから集団統計を公表。GMAX/GMED/GMIN/TFL男性中央値742/387/97/55cm³、女性585/266/71/36。全群平均CSA/最大CSA=.64/.52/.35/.40。最大CSA断面の等二次モーメント楕円長径166/114/85/39、短径46/47/23/18mm。各筋軸50正規化位置で面積・脂肪信号比（FF）を測定。異なる筋長、異なる軸・位置を同一Zと誤認しない。FFは筋内画像信号割合で皮下脂肪体積・質量とは別。公開アトラスは引用元のみ、DL/利用なし。
7. **Specific characterization of regional storage fat in upper and lower limbs of young healthy adults (2015)** [原論文](https://pmc.ncbi.nlm.nih.gov/articles/PMC4529424/), [DOI](https://doi.org/10.1186/s40064-015-1181-6)。健康男女各11、22/23歳、M173.8cm64.5kg、F159.3cm51.8kg。仰臥位、右大腿大転子～膝裂隙の1.5T・10mm連続断面の中央50%位置。SAT皮下脂肪面積M32.1±10.0、F67.2±15.7cm²、SM筋M129.7±15.7、F88.2±10.2cm²。骨・結合組織・血管を可能な限り除外。これは局所面積、均質皮下脂肪層の厚み・全体積・体脂肪率ではない。
8. **Krkoska et al.**, [Assessment of lumbar paraspinal muscle morphology using mDixon Quant MRI](https://qims.amegroups.org/article/view/126986/html)。健常90、男女各45、18–70歳。3T 6-point Dixon、両側をTh12/L1～L5/S1の範囲で全断面手動分離、MF（多裂筋）はES（脊柱起立筋）の内側、PS（大腰筋）はその前、PSから腸骨筋を除外。集団中央値: ES555（430–700）/MF211（184–243）/PS374（272–486）cm³、FF8.3/11.1/6.1%。腰部範囲の統計で、局所腰端の体積ではない。
9. **World135 AIST/HQL 2003** [原統計](https://www.airc.aist.go.jp/dhrt/fbodydb/2003_Statistics.pdf), [相同断面測定定義](https://www.airc.aist.go.jp/dhrt/fbodydb/model/index.html)。青年男女97人の立位採寸。腰最狭・腸骨稜・臀突・臀溝・股下・大腿最大囲は別面。AISTの個別データはクラウド投入不可のFAQを継続遵守。全資料に関して数値・方法のみ引用し、画像・アトラス・モデルの再配布ライセンスは本作業では未確認。

## 外包・内部の接続契約（設計提案）
- 世界床のZ、骨盤局所の原点・左右軸・前後軸・上下軸を明示する。座標変換を保存し、左右ASIS/PSIS/恥骨付近、腸骨稜、坐骨、大腿骨頭球中心、大転子、膝顆、外包表面の臀突・臀溝等を別IDで登録。
- 股関節中心＝骨頭の中心と寛骨臼で整合する対象。皮膚の股下の頂点や円筒の切断リングではない。骨頭と大腿骨軸はオフセット・角度を持つ。将来的には関節面マッチを別の誤差として計測する。
- 大腿骨は皮質/髄腔の境界を区別し、局所軸に直交する断面と世界水平断面を区別。筋群は骨格との付着、軸方向断面プロファイル、長さ、占有体積、筋内脂肪割合を個別に定義する。大殿筋・中殿筋・小殿筋・TFL、前方大腿四頭筋、後方ハムストリング、内側内転筋、腰部多裂筋/脊柱起立筋/大腰筋を同じ座標内の別区画にする。
- 内部組織を先に成立させ、皮下脂肪と外皮が包含するよう同時調整する。SATは部位・方向で変化し、骨や筋に食い込ませない。各組織の重複・空隙・物質収支・体積・質量・重心を分ける。筋体積×密度の質量算定は、入力密度/組織／筋内脂肪扱いの仮定を明記。
- 仰臥位MRIの外包と立位写真は重力/姿勢が異なり、同一人物・同一姿勢のデータではない。公表集団の中央値を混ぜた仮想個体は人工診断の入力のみ。人体の物理的支持/接触/姿勢運動・組織包含・生理学的真値・作風の合格は別々。

10. **Knapik et al. 1996**, [Validity of an anthropometric estimate of thigh muscle cross-sectional area](https://pubmed.ncbi.nlm.nih.gov/8970148/)。活動的健常若年男女18（23±5歳）の同一資料でMRI筋断面121.9±35.1cm²、同心円で脂肪＋皮膚・筋・骨に分ける人体寸法推定149.1±34.1cm²。集団平均の過大率22.3%（149.1/121.9−1）、総断面の過大・脂肪＋皮膚層の過小が原因。よって旧P0の同心閉殻計算が数値的成立を示しても人体構造を証明しない。測定位置と被験者がH/I/Jとは対応しないため補正係数を直接適用しない。

## 独立視覚判定
[旧F/Gと新H/I/Jの同条件の実外周比較](WORLD136-matched-wide.jpg)・[内部/外周同座標15断面](WORLD136-internal-horizontal.png)・[実外周縦断3面](WORLD136-vertical.png)・[詳しい独立判定](visual-findings.md)。H/I/J全て外観不合格。J/I外包配列同一を独立確認。Jの内部更新で一部の突出は改善するが、未包含の筋・骨が断面に残る。旧外包への局所嵌め込みだけでは成立しない。
