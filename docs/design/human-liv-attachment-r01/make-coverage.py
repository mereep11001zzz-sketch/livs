from pathlib import Path
import csv,re
P=Path(__file__).parent
M=P.parent/'livs-muscle-r01'
if not M.exists():M=P.parent/'human-liv-muscle-r01'
with (M/'attachment-ledger.csv').open(encoding='utf-8-sig') as f:
 rows=list(csv.DictReader(f))
assert len(rows)==71
def map_group(n):
 if n in (1,2,3,4):return 'CP03','IF03','頸椎/肋骨と頭蓋の基準面;脊柱連動'
 if n==5:return 'CP02','IF01;IF02','咀嚼筋は顔表情筋と別;顎関節経由'
 if 6<=n<=17:return 'CP04;CP05','IF04;IF05;IF06;IF16','肩甲帯・胸郭・上腕の骨局所面;腱板と滑走'
 if n in (18,19):return 'CP05;CP06','IF17','肋骨局所面;横隔膜中心腱;呼吸で曲面変形'
 if 20<=n<=26:return 'CP07','IF18','腹壁・脊柱・骨盤の面/腱膜;臓器空間'
 if n==27:return 'CP08','IF19','骨盤内側・床筋支持面;正中構造と左右別'
 if 28<=n<=33:return 'CP09','IF07','上腕/肩甲/橈尺骨の起始停止;肘・肩の経路'
 if 34<=n<=38:return 'CP10','IF08','橈尺骨回転と筋経路;支帯'
 if 39<=n<=47:return 'CP10;CP11','IF08;IF09','指別腱経路と手根・滑車;母指独立'
 if 48<=n<=52:return 'CP08;CP12','IF10;IF11','股関節局所面・滑液包・骨盤支持'
 if 53<=n<=58:return 'CP12;CP13','IF11;IF12;IF13','左右大腿独立;各筋頭・膝蓋腱・膝関節'
 if n in (59,60):return 'CP14;CP15','IF14','下腿三頭筋の腱束と踵骨付着面'
 if n==61:return 'CP13;CP14','IF13','大腿外側顆・脛骨後面の関節回旋'
 if 62<=n<=71:return 'CP14;CP15','IF15','足根・中足・趾骨;腱支帯/足弓と接地'
 raise ValueError(n)
with (P/'muscle-coverage.csv').open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['旧筋群ID','筋群候補','CP','参照IF','追加する局所接続条件','個体展開','状態'])
 for a in rows:
  id=a['ID']; n=int(id[2:]);cp,ifs,local=map_group(n)
  # Group-level connectivity indices, not individual muscle or attachment geometry.
  w.writerow([id,a['筋・筋群'],cp,ifs,local,'M01/F01；左右対/正中別。筋頭・指/趾・椎骨単位は分離してID化','接続方針のみ・位置/面積/経路/筋頭分割 未検証'])
print('71 existing groups linked; no inferred xyz')
