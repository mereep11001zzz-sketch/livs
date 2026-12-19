# LIVS｜フェーズ別の採用資料と合格証拠

P2の各資料で確認した範囲、利用条件と検査への対応は[資料台帳](../../game/p2/PROTOCOL.md)で管理する。

[実行仕様](phase-spec.md) · [ヒトリヴの資料台帳](../design/01-human-liv.md#作風と資料)

P0〜P7の目的ごとに公開ソース、配布データ、制作側の動画、公式仕様・一次研究を調査し、合格条件に効くものを選定した。**「参考に採用」「試験用に採用」「本編に同梱」は別。** 以下の採用は参考・試験用途であり、外部資産の同梱、エンジン選定、ゲーム内検証、配布完了を意味しない。OSSでない公式仕様や動画も、参考資料として区別して使う。

| フェーズ | 採用資料と用途 | LIVSで必ず確認すること |
| --- | --- | --- |
| **P0 起動・更新** | [Godot公式3Dデモ集（MIT）](https://github.com/godotengine/godot-demo-projects)と[Windows出力](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_windows.html)：Cloudからの小さな比較対照。第一候補側は[EpicのWin64パッケージ公式](https://dev.epicgames.com/documentation/unreal-engine/packaging-your-project)を使用。[KhronosのglTFサンプル](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/Models-core.md)：Simple Skinとアニメーションの例で、それぞれ別の正例を作る。[MicrosoftのShell Links](https://learn.microsoft.com/en-us/windows/win32/shell/links#link-resolution)：固定起動先の試験。[DOGWALK制作講演](https://media.ccc.de/v/godotfest2025-making-of-dogwalk-blender-studio-s-game-project)：Blender→ゲームの反復工程の見本。 | 既存のアニメなし試験と、クリップ再生試験を別に行う。Win64をエディターなしで起動し、ID・色・実行元の固定パスをA/Bで確認。更新でA専用ファイルが残らず、破損や中断時に旧版とテストセーブが戻る。比較対照の成功だけでエンジンを採用しない。 |
| **P1 検証室** | [公式Platformer 3D Demo（MIT）](https://store.godotengine.org/asset/godot-foundation/platformer-3d-demo/)：入力とカメラ設計の参考。[Quaterniusの公開モーション](https://quaternius.com/packs/universalanimationlibrary2.html)と[作者のビューア](https://quaternius.com/animviewer.html)：版の条件が確認できた歩行クリップを試験用候補にする。 | 同じカメラと操作を仮リヴで再現。床と、先に寸法を固定した道具への接触を確認。既成モーションを再生できても、任意の操作・把持・保存が通らなければ不合格。 |
| **P2 ヒトリヴ** | [Blender公式男女の外形モデル](https://www.blender.org/download/demo-files/)・[公式紹介動画](https://www.youtube.com/watch?v=qSR-qK2vRQY)：顔・耳・手足までの外形。[Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy/)・[男女のVisible Human断面](https://www.nlm.nih.gov/research/visible/full_color_png.html)・[HRAの3D](https://humanatlas.io/3d-reference-library)：内部の付着と断面。[上肢OpenSim](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim/pages/53087772)・[動く人体のD-FAUST](https://dfaust.is.tuebingen.mpg.de/)：関節と体表変形の比較。 | 男女とも皮膚つき全身→同部位の層→同姿勢のゲーム内比較。顔・耳・手足、単独・複合・中間の骨格／筋肉／脂肪、任意ポーズと実接触、保存、軽量版を別判定。研究標本の利用制限・個人差に注意。r18の映像だけで合格にしない。 |
| **P3 一場面の遊び** | [inkの公開実装（MIT）](https://github.com/inkle/ink)・[作者の公式チュートリアル](https://www.inklestudios.com/ink/web-tutorial/)・[作者によるGDC講演](https://www.youtube.com/watch?v=3eYHtDGOM8U)：条件によって選択と結果を変える書き方の参考。[FreeSO公開コード](https://github.com/riperiperi/FreeSO)：生活シミュレーションの比較資料のみ。元ゲームのデータや既存キャラは取り込まない。 | 同じ初期条件でA／B／何もしないを実際に試す。相手の事情が反応に出て、次の選択に結果が残る。分岐会話だけでリヴの自律や物理的な行動を合格にしない。 |
| **P4 継続・負荷** | [Chickensoft GameDemo公開コード](https://github.com/chickensoft-games/GameDemo)：保存・読込の試験例。[SQLiteのファイル形式と復旧](https://www.sqlite.org/appfileformat.html)・[原子的なコミット](https://sqlite.org/atomiccommit.html)：永続化方式を比較する資料。DB採用は未決定。[Microsoft PIX解説動画](https://developer.microsoft.com/en-us/games/articles/2023/12/using-pix-to-optimize-your-pc-builds-and-diagnose-issues/)：対応するWindows構成の計測例。 | 再起動・旧セーブの読込・中断後の復旧・再会の整合を分けて検証。画面外人数、可視人数、体型の種類、1人更新を独立に変えて測る。平均値だけでなくフレーム時間の上位側、ピーク、RAM/VRAMと条件を残す。 |
| **P5 本編の制作・統合** | [DOGWALKの公開ソースと資産（CC BY 4.0の配布物）](https://blenderstudio.itch.io/dogwalk)・[制作工程記事](https://studio.blender.org/blog/our-workflow-with-blender-and-godot/)・[制作動画](https://media.ccc.de/v/godotfest2025-making-of-dogwalk-blender-studio-s-game-project)：小さな制作単位とBlenderからの再取り込みの実例。[Xboxアクセシビリティガイド](https://learn.microsoft.com/en-us/xbox/accessibility/guidelines)：入力・字幕・読みやすさを設計と試験に反映。 | 追加した場所・衣装・道具ごとに、体型差、操作、接触、保存を回帰。入力変更、字幕、色だけに頼らない伝達を実機で確認。外部ゲームの造形や世界をLIVSの完成品として混ぜない。 |
| **P6 試遊・発売候補** | [Valveのレビュー要件](https://partner.steamgames.com/doc/store/review_process)・[発売前のテスト手順](https://partner.steamgames.com/doc/store/testing)・[Valveの公式アップロード文書に掲載された動画](https://partner.steamgames.com/doc/sdk/uploading)を参照。オープンな回帰試験例はP4のGameDemoを再利用する。 | 新規Windows環境で導入・初回起動・入力・主要な遊び・長時間・更新後のセーブ復元をチェック。Steam経由の合格は、承認後に実際のテスト経路から入れた場合だけ。重大な未達が残れば発売しない。 |
| **P7 配布・運用** | [Steamの正式リリース手順](https://partner.steamgames.com/doc/store/releasing)・[ブランチ管理](https://partner.steamgames.com/doc/store/application/branches)・[Steam Cloud](https://partner.steamgames.com/doc/features/cloud)・[ValveのSteamPipe動画と運用資料](https://partner.steamgames.com/doc/sdk/uploading)。Steamは配布サービスの公式仕様で、OSSではない。 | 承認された経路で初回インストール、差分更新、セーブ引継ぎ、更新停止・復旧、お知らせを試す。Steam Cloudを採用する場合、別端末と競合する記録はテスト用セーブで確認。成功前に本番公開しない。 |

## 着手時とレビュー時の必須手順

1. 上の候補だけで不足する項目は、部位・機能・試験条件を絞って追加検索。検索日、検索語、一次資料、比較候補と不採用理由を記録する。網羅性は「合格項目に資料または自作の検証根拠があること」で判定し、検索結果の件数では測らない。
2. 資料ごとに「出典／版またはコミット／該当箇所・動画時刻／使う理由／ライセンス／参照・試験・同梱の別」を保存。外部ファイルを使う場合はその実物のライセンスと依存先、必要なクレジットを照合し、条件が不明なら参照のみ。テスト素材と製品素材を分ける。
3. **既存の[実行仕様](phase-spec.md)の合格条件を、資料と実物に対応付ける。** 各条件に、試験ID、ビルドID、操作、期待、実結果、画像・動画またはログ、判定を添える。動画やソースを見ただけではLIVSの合格にしない。未達の必須条件が一つでもあれば、そのフェーズを未完了にし、原因を直して再検証する。
4. 修正前後は同じ条件で比較し、影響箇所と通っていた機能の両方を確認。途中で止まる場合は、最後に動いた原本・ビルド・失敗例・再開点を残す。GitHubレビュー用ブランチへの記録と、公式採用・公開・main反映は分ける。
