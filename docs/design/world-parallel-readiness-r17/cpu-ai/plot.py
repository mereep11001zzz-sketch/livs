import pathlib,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence'
fig,ax=plt.subplots(2,1,figsize=(11,7),layout='constrained')
t=list(range(35,43));q=[5832827075+24*i-5832828000 for i in t]
ax[0].plot(t,[x/185 for x in q],marker='o',lw=2.5,color='#23819f')
ax[0].axhline(0,color='#777',ls='--')
ax[0].annotate('tick38\n開催地 2301年12月31日\n23:59:59 + 172/185秒',(38,q[3]/185),xytext=(35,-.5),arrowprops={'arrowstyle':'->'},fontsize=10)
ax[0].annotate('tick39\n開催地 2302年1月1日\n00:00:00 + 11/185秒\n表示側 −03はまだ旧年',(39,q[4]/185),xytext=(40,.05),arrowprops={'arrowstyle':'->'},fontsize=10)
ax[0].set(xlabel='共通物理tick',ylabel='開催地年境界からの世界秒',title='年は異なって見えても同じ絶対時刻',xticks=t,ylim=(-.65,.65));ax[0].grid(alpha=.2)
for case,col,label in [('finish','#27856d','既予約継続が明示許可'),('strict','#b37b54','厳格終了'),('revoke','#956eb6','継続許可を撤回'),('late-start','#777','未予約・新規遅延開始')]:
 rows=[json.loads(x) for x in (D/f'A-{case}/trace.jsonl').read_text().splitlines()]
 ax[1].plot([r['tick'] for r in rows],[r['window'][6]/185 for r in rows],color=col,lw=2,label=label)
ax[1].axvline(350,color='#333',ls='--');ax[1].text(348,14,'開催地年境界／新規入場終了',rotation=90,va='top',ha='right')
ax[1].axhline(1440/185,color='#779',ls=':',label='必要作用時間')
ax[1].axvline(409,color='#27856d',ls=':');ax[1].text(411,13,'既予約だけ物理証拠で確定',fontsize=9)
ax[1].set(xlabel='共通物理tick（60Hz）',ylabel='実行世界秒',title='同じ実物理・時刻から、明示規則だけで結果が分岐',xlim=(260,440));ax[1].legend(loc='upper left',fontsize=9);ax[1].grid(alpha=.2)
fig.savefig(H/'R17-local-year-occurrence.png',dpi=150)
