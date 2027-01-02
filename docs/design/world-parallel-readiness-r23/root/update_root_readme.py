"""Replace only working branch latest milestone section after immutable audit."""
from pathlib import Path
import sys,re
P=Path(__file__).resolve().parent;commit=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',commit)
prior=(P/'GITHUB-ROOT-README-before.md').read_text()
start=prior.index('## 最新完了検証：R22');end=prior.index('- [現行設計・採用判断',start)
base=f'https://github.com/mereep11001zzz-sketch/livs/blob/{commit}/docs/design/world-parallel-readiness-r23/'
new=f'''## 最新完了検証：R23（2027-01-03 JST）
- **現在地：03 世界成立＋04 代表実証／7系統。** [R23の統合報告・原本索引]({base}README.md) ／ [保存・再取得・実行監査]({base}FINAL-VERIFICATION.json)。
- 異なる寸法・荷重の物体、閉境界LOS、手から脚・地面への反力と共同成果を実計算で比較。支持不足・未知の経路は成果を認めない。最新の検証と残課題は上の固定版から進める。実人体・全球気候・実供給・全世界・製品未成立。
- 下記の2027-01-01設計復旧は**採用済み設計・原本への基準入口**であって、最新実行結果の代替ではない。旧レビュー・mainの初期履歴を現行仕様に戻さない。

'''
(P.parent/'GITHUB-root-README-final.md').write_text(prior[:start]+new+prior[end:])
