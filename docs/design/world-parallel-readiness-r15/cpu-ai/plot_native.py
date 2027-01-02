import json,pathlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
HERE=pathlib.Path(__file__).resolve().parent
def main():
 cases=['main','approve','ordinary-yield','static','stationary'];colors=['#278285','#638fba','#b789c7','#a3a3a3','#bf7e66']
 fig,ax=plt.subplots(2,1,figsize=(12,7),layout='constrained',gridspec_kw={'height_ratios':[1,1.1]})
 for case,color in zip(cases,colors):
  tr=[json.loads(l) for l in (HERE/f'../contract/evidence/A-{case}/trace.jsonl').read_text().splitlines()]
  if case in ('main','static','stationary'):
   ax[0].plot([r['tick'] for r in tr],[r['bodies'][3]['pose'][2]-tr[0]['bodies'][3]['pose'][2] for r in tr],label={'main':'作用入力・物理成立','static':'静止対照','stationary':'入力無効対照'}[case],color=color,lw=2)
  if case in ('main','approve'):
   ax[1].step([r['tick'] for r in tr],[r['schedule'][0]-15000 if r['schedule'][0] else 0 for r in tr],where='post',label='相談拒否の本線' if case=='main' else '相談承認の対照',color=color,lw=2,alpha=.9)
 ax[0].axvline(197,color='#278285',ls='--');ax[0].text(197,50,'物理証拠あり→receipt確定',rotation=90,va='bottom',ha='right',fontsize=9)
 ax[0].set(ylabel='対象物の相対移動（mm）',title='実ネイティブ：到着だけで作用完了としない');ax[0].legend();ax[0].grid(alpha=.2)
 ax[1].set(xlabel='共通実証tick',ylabel='選択タスクID末尾',title='重要な約束変更は承認・拒否で分岐',yticks=[0,1,2,3,4],xlim=(0,70));ax[1].legend();ax[1].grid(alpha=.2)
 fig.savefig(HERE/'R15-native-schedule.png',dpi=150)
if __name__=='__main__':main()
