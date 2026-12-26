import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;A=json.load(open(O/'service-coverage-independent.json'))['summary'];B=json.load(open(O/'center-basin-audit.json'))['summary']
fig,ax=plt.subplots(1,3,figsize=(12.6,5.0))
fig.subplots_adjust(left=.075,right=.987,bottom=.16,top=.76,wspace=.34)
colors=['#8e9bb1','#1d8c8e','#283f66'];x=np.arange(2); w=.23
for i,k in enumerate(['old_single','candidate_single','dual']):
 vals=[A[n]['6']['20'][k]['urban']/1e6 for n in ['K5','Hstrict']];bars=ax[0].bar(x+(i-1)*w,vals,width=w,label=['Old only','Service only','Dual union'][i],color=colors[i]);ax[0].bar_label(bars,fmt='%.2f',fontsize=8,padding=2)
ax[0].set_xticks(x,['K5','Hstrict']);ax[0].set_ylim(0,7.4);ax[0].set_ylabel('Existing urban population (millions)');ax[0].set_title('50 matched hub catchments\n20 km / 6% grade screen',loc='left',fontweight='bold',fontsize=11);ax[0].legend(frameon=False,fontsize=8)
for i,k in enumerate(['old','service']):
 vals=[B[n][k]['positive_spill_centers'] for n in ['K5','Hstrict']];bars=ax[1].bar(x+(i-.5)*.32,vals,width=.3,label=['Old center','Service center'][i],color=colors[i]);ax[1].bar_label(bars,fontsize=9,padding=2)
ax[1].set_xticks(x,['K5','Hstrict']);ax[1].set_ylim(0,52);ax[1].set_ylabel('Centers with positive D8 spill proxy');ax[1].set_title('Center-site drainage screen\nNot measured flood depth',loc='left',fontweight='bold',fontsize=11);ax[1].legend(frameon=False,fontsize=8)
for i,k in enumerate(['dual','old_alt_dual']):
 vals=[A[n]['6']['20']['six_service_dual_comparison'][k]['urban']/1e6 for n in ['K5','Hstrict']];bars=ax[2].bar(x+(i-.5)*.32,vals,width=.3,label=['Original service + old','Low-spill alternate + old'][i],color=colors[i]);ax[2].bar_label(bars,fmt='%.2f',fontsize=8,padding=2)
ax[2].set_xticks(x,['K5','Hstrict']);ax[2].set_ylim(0,1.4);ax[2].set_ylabel('Existing urban population (millions)');ax[2].set_title('Six flagged service sites\nAlternate changes coverage',loc='left',fontweight='bold',fontsize=11);ax[2].legend(frameon=False,fontsize=8)
for a in ax:a.spines[['top','right']].set_visible(False);a.grid(axis='y',alpha=.2);a.set_axisbelow(True)
fig.suptitle('LIVS WORLD122 | Native geometry and drainage-proxy comparison',fontweight='bold',fontsize=15,y=.96)
fig.text(.5,.045,'No population reassignment. Graph reach is not a road, travel-time, utility capacity or flood-safety estimate.',ha='center',fontsize=10,color='#4d596a');fig.savefig(O/'WORLD122-center-ecology.png',dpi=160);plt.close(fig)
