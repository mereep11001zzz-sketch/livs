"""Generate navigation-only branch root README after final audited immutable commit."""
from pathlib import Path
import sys,re
P=Path(__file__).resolve().parent
commit=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',commit)
prior=(P/'GITHUB-ROOT-README-before.md').read_text()
needle='**通常の開発継続ブランチ: `codex/livs-native-engine`。**'
assert prior.count(needle)==1
base=f'https://github.com/mereep11001zzz-sketch/livs/blob/{commit}/docs/design/world-parallel-readiness-r21/'
intro=f'''

## 最新完了検証：R21（2027-01-02 JST）
- **現在地：03 世界成立＋04 代表実証／7系統。** [R21の統合報告・原本索引]({base}README.md) ／ [保存・再取得・実行監査]({base}FINAL-VERIFICATION.json)。
- 有限力の同時荷重、途中離脱、同一物体の連続再支持を比較。最新の検証・残課題は上記固定版から進める。人体・全球気候・実供給・全世界・製品の正式成立は未達。
- 下記の2027-01-01設計復旧は**採用済み設計・原本への基準入口**であって、最新実行結果の代替ではない。旧レビュー・mainの初期履歴を現行仕様に戻さない。
'''
text=prior.replace(needle,needle+intro,1).replace('全球湿潤大気・海流・海氷の連成は次の検証工程。','全球湿潤大気・海流・海氷の連成は上記の並行検証に含む。',1)
(P.parent/'GITHUB-root-README-final.md').write_text(text)
