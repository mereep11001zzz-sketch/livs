# LIVS 177国 畜産・漁業・養殖・飼料・冷凍供給 R01
設計試験。既存地形・人口・暦・農業原本を上書きしない。旧パッケージは同じ親ディレクトリに置いて再現。
順に resources.py / husbandry.py / south_survey.py / life_tests.py / cold_plan.py。
日別比較：cold_dispatch.py COLD_30_CURRENT、COLD_70_CURRENT、COLD_70_WILD_SCREEN、COLD_70_WILD_HIGH、cold_dispatch.py COLD_70_CURRENT --planned-diet。各runはcase-*下へ保存。初回2条件の原本はルートにも保存。audit.py は同一ケースを重複集計しない。targets.py、draw.py。
全5条件の質量差0kg、最良高条件97.14%（条件付き）、残約545万t。実気候・資源・栄養・設備・生産・稼働検証はなし。
