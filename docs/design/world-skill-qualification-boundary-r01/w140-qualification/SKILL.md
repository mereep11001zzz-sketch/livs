---
name: livs-verify-fixed-bundle
description: LIVS固定成果の通常ZIPを、別途信頼した固定マニフェストのパス・バイト数・SHA256に全件照合する。ZIPを開封・編集せず、欠落・追加・破損・曖昧なパスを拒否する必要がある場合に使用する。成果物の見た目・物理・ゲーム品質の評価ではない。
---
# LIVS固定成果ZIP照合（限定認定）
基準は同じフォルダの `contract.json`（固定版の契約SHA256 a6b4ec55500219496decd8c05dae6577bb022612fb1fd81cb990a37f8f477497）。対象外を勝手に許可しない。受入側は信頼したマニフェストのSHA256を別ルートで取得し、ZIPから期待値を作らない。マニフェストの形式は `{"schema":"livs.bundle.sha256.v1","files":[{"path":"relative/path","bytes":123,"sha256":"64桁小文字SHA256"}]}`。
1. 原本ZIP、期待マニフェスト、外部ピンを確認。通常単一ディスクZIP、STORE/DEFLATE、非暗号、ZIP64/個別extra/comment/明示dir/descriptorなし、個別256MiB・合計512MiB・20000件以下。別形式はエラーを伝え、勝手な再圧縮は行わない。
2. `python verify_bundle.py ARCHIVE MANIFEST MANIFEST_SHA256 contract.json a6b4ec55500219496decd8c05dae6577bb022612fb1fd81cb990a37f8f477497` を実行する。exit0かつ eligible_by_bundle_content trueを必要条件とする。exit1/2またはJSON欠落は拒否・調査。
3. 出力の件数、バイト数、各ファイルハッシュを記録。ファイル集合・ハッシュの一致はZIP内3D/ソフトウェア・権利・安全・品質の成立を意味しない。
4. 別版の原本を扱う時も同じCLIで再実行し、欠陥を発見したら比較結果を保存し認定をその範囲で取り消す。契約変更は結果に合わせず新revisionを事前定義。
