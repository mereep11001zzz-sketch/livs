import os,json,numpy as np,pathlib
os.environ.setdefault('MPLCONFIGDIR','/tmp/livs-w106-central/mpl')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
D=pathlib.Path(__file__).parent
v=np.load(D/'work-variants.npz');refs=np.load(D/'reanchor-proposals.npz');res=json.load(open(D/'validation.json'))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP'})
rows,cols=v['rows'],v['cols'];base=v['base'];raw=v['raw'];cut=v['cut'];ext=[cols[0]-.5,cols[-1]+.5,rows[-1]+.5,rows[0]-.5]
codes=json.load(open(D/'reference-summary.json'))['codes']
fig,axs=plt.subplots(2,2,figsize=(14,13),dpi=145,facecolor='#FAF7F1');fig.subplots_adjust(left=.055,right=.96,top=.87,bottom=.19,hspace=.40,wspace=.12)
labels={'base':'現行｜中央海峡・旧3島','A':'A｜局所海岸修復（全地理参照）','B':'B｜海岸維持、参照領域の再配置試験','C':'C｜対象地理優先の海岸修復＋再配置検証'}
for ax,name in zip(axs.flat,['base','A','B','C']):
 l=v[name];rgb=np.zeros((*l.shape,3),float);rgb[:]=to_rgb('#D7E7EA');rgb[base]=to_rgb('#798C73');rgb[l&~base]=to_rgb('#E6B86E')
 ax.imshow(rgb,extent=ext,interpolation='nearest')
 ax.contour(cols,rows,cut,[.5],colors=['#785A55'],linestyles=['--'],linewidths=.75)
 for code,col in [('PAN','#AF4F46'),('CRI','#71589A')]:
  source=raw==codes.index(code)
  ax.contour(cols,rows,source,[.5],colors=[col],linewidths=1.15)
 if name in ('B','C'):
  tag='B_joint_translation' if name=='B' else 'C_local_joint_translation'
  for code,col in [('PAN','#AF4F46'),('CRI','#71589A')]:
   k=tag+'_'+code
   if k in refs.files:
    ax.contour(cols,rows,refs[k],[.5],colors=[col],linestyles=[':'],linewidths=1.35)
 ax.scatter([800,780],[590,670],s=23,marker='o',facecolors='#F7F6F1',edgecolors='#1A7988',zorder=4)
 r=res['variants'][name]
 ax.set_title(labels[name],loc='left',fontsize=14,fontweight='bold',color='#284246')
 ax.set_xlim(694,906);ax.set_ylim(755,520);ax.set_aspect('equal');ax.tick_params(labelsize=8,length=3,colors='#627776');ax.set_xlabel('全球格子 列',fontsize=9);ax.set_ylabel('全球格子 行',fontsize=9)
 m=r['local_reference_overlap'];t=r['topology']
 caption=f"PAN {m['PAN']['local_land_overlap']}/692　CRI {m['CRI']['local_land_overlap']}/469　追加 {r['physical_added_cells']:,}セル\n海路接続○　南北分離○　既存3島○　旧ハブ397○"
 if name in ('B','C'):
  p=res['reanchors']['B_joint_translation' if name=='B' else 'C_local_joint_translation']
  caption+=f"\n移動参照の陸上重なり PAN {p['PAN']['overlap']}　CRI {p['CRI']['overlap']}（国境未採用）"
 ax.text(0,-.13,caption,transform=ax.transAxes,fontsize=10,va='top',ha='left',color='#34494A')
fig.text(.06,.958,'LIVS｜中央海峡・群島と地理参照の再整合',fontsize=24,weight='bold',color='#263D40')
fig.text(.06,.917,'R03作者cutとR04/W71有効陸地を直接比較。海を埋めて南北を接続する案は除外。',fontsize=12,color='#51686A')
handles=[Patch(facecolor='#798C73',label='既存陸地'),Patch(facecolor='#E6B86E',label='追加陸候補'),Patch(facecolor='#D7E7EA',label='海'),Line2D([],[],color='#AF4F46',label='PAN地理参照'),Line2D([],[],color='#71589A',label='CRI地理参照'),Line2D([],[],color='#785A55',ls='--',label='R03 cut'),Line2D([],[],color='#46596E',ls=':',label='移動参照候補')]
fig.legend(handles=handles,ncol=4,loc='lower left',bbox_to_anchor=(.061,.045),frameon=False,fontsize=10)
fig.text(.96,.025,'格子トポロジー比較のみ／海底深度・航行・地質・国境・正式採用は未検証',ha='right',fontsize=9,color='#5D6E6F')
fig.savefig(D/'central-comparison.png',facecolor=fig.get_facecolor());plt.close(fig)
