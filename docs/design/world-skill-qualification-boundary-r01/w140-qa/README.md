# WORLD140 独立監査（実行した限定契約のみ）
W139固定092ca98cbf5685bade291ecf20afba33b4389968・tree4f8ea2ea2dc0a954158c9ca706e14f332e277796、267設計path+index=268、全W139manifest・独立QA gzip、177国/5億候補とゲーム0/115保全、基準507合格。
- P03 ZIP照合：独自の正常/負例45検査、固定GitとSHA1が一致する268ローカル原本のSHA256を独立manifestへ。実W139 ZIPは268件/31,204,820 bytes全量照合、Unicode・空/バイナリ、STORE/DEFLATE、改変・欠落・重複・予約名/絶対/親/リンク・不正サイズ/型/JSON/非有限・破損・未対応形式等を実CLIで拒否。R0の壊れたDEFLATEは構造化結果なしで独立不合格。R1修正後同一契約・独立全件合格。旧失敗保存。限定P03の内容照合候補のみ、アーカイブの真正性/安全性・中身の内容品質を保証しない。
- M25静的GLB：A/B/H＋別担当がゼロからBlenderで作った不等辺四面体2部品、非等方スケール/階層・材質・UV。別のGLB読取器で実world行列、向き付きtriangle、法線/UV/PBR再構成。実候補CLIで独自入力受理、単位/軸/範囲外index変異拒否。静的メッシュ限定。一般rig/texture/runtime未検証。
- E15/E16：実SQLiteの独立手動シナリオ、36乱数状態oracle、直接SQLハッシュ、6同時retry、3実プロセス中断/再実行、anchorと改竄、未来の拒否時刻が正しい時計を進めないことを確認。単一ローカルDB候補。運用サーバー・ネット・実ゲーム・権限の意味/本人承認なし。
- V06：36×4実視点の独立同次座標と逆行列barycentric maskピクセル再計算、別形状の斜め視点と変形拒否。256x256固定正投影、既知非人体図形のみ。実写真、自由camera、スタイル/人体外観の合格には使わない。
- 人体候補U/V/W：実meshはW139 Tの全XZ・face接続、変形外を完全保持、宣言内のみ後面Y変更、閉鎖性・非縮退・Blender非隣接BVH0を独立検査。組織支持、自然後面外観、個体差、実ゲームは不合格/未検証。
- 大気：W109元配列のP/E物理単位、角度求積による日射、代表27列の圧力と乾燥質量、14日季節2刻みの全エネルギー/水、固定T仮定の外部熱量診断。91.25日季節2刻みはC7-I −80°C域外で明示停止、棄却。現実の大気・供給は未採用。
再現：check.py --baseline、check.py zip/asset/ledger/visual/body/hydro。独立assetは `blender -b -t 1 --factory-startup --python w140-qa/asset-create.py -- <絶対出力先>`、BVHは `blender -b -t 1 --python w140-qa/bvh.py`。merge.pyで台帳作成し圧縮・展開SHA確認。原本の品質不合格と限定データ契約合格を分ける。
