import json,pathlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
HERE=pathlib.Path(__file__).resolve().parent
def main():
 old=json.load(open(HERE/'FROZEN-R14-REVOKE.json'))['rows']
 new=json.load(open(HERE/'SCHEDULER-TESTS.json'))['evidence']['revoke_regrant']
 fig,ax=plt.subplots(figsize=(10,4.6),layout='constrained')
 ax.step([r['tick'] for r in old],[r['position'] for r in old],where='post',linewidth=3,label='R14（旧版）：再許可しても停止',color='#b45b48')
 ax.step([r['tick'] for r in new],[r['position'] for r in new],where='post',linewidth=3,label='R15：同じ未完タスクを再評価',color='#207d9b')
 ax.axvline(2,color='gray',ls='--');ax.axvline(3,color='gray',ls='--')
 ax.text(1.95,128,'権限撤回',ha='right');ax.text(3.05,128,'権限再付与',ha='left')
 ax.axhline(150,color='#aa3333',ls=':',label='元の目的地（閉塞中・未到達）')
 ax.axhline(100,color='#38885d',ls=':',label='代替目的地（許可された移動のみ）')
 ax.set(title='4セルの否定対照：同じ権限履歴・同じ観測・同じ初期位置',xlabel='権限・決定の時刻（tick）',ylabel='実行位置（mm）',ylim=(-10,160),xticks=range(5));ax.grid(alpha=.2);ax.legend(loc='lower right',fontsize=9)
 fig.savefig(HERE/'R15-revoke-regrant.png',dpi=150)
if __name__=='__main__':main()
