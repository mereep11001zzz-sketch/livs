# LIVS 南凪諸島 R02
2027-01-01 JST、けーくんの追加案Bの採用を反映した設計原本。
対象は既存177国のうちN08ミナシロ。初期世界の地理改訂であり、プレイ中の埋立ではない。W108/Hstrictを保存し、別のR02ラスターを出力した。地形・気候・施設・輸送は別々の成立条件を持つ。実ゲームや物理的な地質・気象は未検証。
再現: 親ディレクトリで従来の geography, history-society-r05, eight-sites-minashiro-r01, production-logistics-r01, economy-r01 の原本を保持し、順に python build.py / python network.py / python flow-overlay.py / python detail.py / python draw.py を実行。変更前の原本ハッシュはaudit.json。地形と領域はNPZ、地域データはTSV、細分小島は別NPZ。座標は従来の等面積1500×3000。
