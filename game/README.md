# ゲーム本体

ここにはゲームのソースコード、実行用素材、テストを置く。エンジンは未決定で、起動できるゲームはまだない。

- [設定資料集](../docs/design/README.md)：何を体験できるようにするか、その判断と合格条件の正本。
- [実装フェーズ](../docs/implementation/README.md)：作る順番、対象の設定IDと参照コミット、起動手順と検証結果の記録先。

同じ仕様は両方に書かない。試作中に設定を変えたほうがよいと分かった場合は、差分と理由を設定側のレビューへ戻し、採用された変更だけを正本に反映する。

## Codex CloudでP0を始める

対象はこのリポジトリの `codex/hl-00-review` ブランチ。まず [実装フェーズ](../docs/implementation/README.md) の P0 を確認する。手元PCのファイル・ソフトやアカウント情報を前提にしない。

1. ChatGPTのCodexで **Cloud → Default environment** を選ぶ。LIVSを選択できる環境なら対象リポジトリを選ぶ。リポジトリなしで始める場合は、Codexに `mereep11001zzz-sketch/livs` の `codex/hl-00-review` を取得させる。Cloud設定作成のために公開範囲や組織権限を広げない。
2. Linuxクラウドで Python 3 と Blender の有無を確認。Blenderがなければ環境で許可される公式配布・パッケージを使う。不可なら未実施と記録する。購入・GPU契約・UE5導入を前提にしない。
3. リポジトリ直下で `python3 tools/p0_cloud_smoke.py --require-blender`。 `LIVS_CHECKOUT_PASS` と `LIVS_FIXTURE_PASS` の両方を確認する。試験は仮メッシュで、実行するたび一時作業域にGLBを生成する。書き出し、空のBlenderに再読込、単位・骨と重み、曲げと安静復帰を確認する。人物原本を上書きしない。
4. 最初に残すログは実行環境、Python・Blenderの版、ブランチとコミット、コマンド、結果。成功後、同じ経路を仮リヴと小物1つに適用し、エンジン候補への取り込み・再取り込み・Win64パッケージを試す。準備済みの環境設定を繰り返し使う場合は、Webまたはデスクトップの [Codex Cloudの環境設定](https://learn.chatgpt.com/docs/environments/cloud-environments) から個人用として保存する。

初回記録：DotのLinuxクラウド上のBlender 4.3.2で仮メッシュのGLB往復に合格。Codex Cloudの保存環境での実行、エンジン取り込み、Win64起動、実プレイはいずれも未確認。ゲーム本体のP0合格ではない。
