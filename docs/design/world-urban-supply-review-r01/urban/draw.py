import json,numpy as np
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
mpl.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'savefig.facecolor':'#f8f6f0'})
doc=json.loads((P/'urban-review.json').read_text());z=np.load(P/'urban-grid-candidate.npz')
COL=['#c98682','#508eab','#cda767','#83aa81','#8e84be']; OCEAN='#dee8eb'; INK='#273f47'
def draw_one(c):
 id=c['country_id'];title='日本 → ミナシロ' if id=='N08' else 'ドイツ → エルヴァン'
 m=z[id+'_landmask'];y0,y1,x0,x1=c['native_crop'];sub=c['fine_sample_subdivision']
 elev=z[id+'_height_sample'];em=np.repeat(np.repeat(m,sub,0),sub,1)
 fig=plt.figure(figsize=(13.6,7.8),dpi=160)
 fig.text(.04,.942,title+'｜都市拠点と地形接続の候補',fontsize=23,fontweight='bold',color=INK)
 fig.text(.043,.902,f"旧拠点{c['existing_hubs']}維持＋新候補{c['proposal_hubs']}　全都市人口{c['urban_population_target']:,}／非都市{c['rural_population_target']:,}（W105計数）",fontsize=12,color='#426069')
 ax=fig.add_axes([.045,.25,.41,.60]);b=fig.add_axes([.535,.25,.41,.60])
 for a in (ax,b):
  a.set_facecolor(OCEAN);a.set_xticks([]);a.set_yticks([]);a.set_xlim(x0-.5,x1-.5);a.set_ylim(y1-.5,y0-.5)
  for s in a.spines.values():s.set_edgecolor('#b7c5c0')
 ext=[x0-.5,x1-.5,y1-.5,y0-.5]
 cmap=mpl.colormaps['terrain'].copy();cmap.set_bad(OCEAN)
 im=ax.imshow(np.where(em,elev,np.nan),extent=ext,cmap=cmap,vmin=(0 if id=='N08' else 100),vmax=(3000 if id=='N08' else 1500),interpolation='nearest')
 cbar=fig.colorbar(im,ax=ax,fraction=.04,pad=.023);cbar.set_label('標高候補 m',fontsize=9)
 ax.set_title('地形候補（旧拠点の座標は不変）',loc='left',color=INK,fontsize=12,weight='bold')
 k=z[id+'_catchment_grade6'];b.imshow(np.where(m,k,np.nan),extent=ext,cmap=ListedColormap(COL[:len(c['hubs'])+1]),vmin=-.5,vmax=len(c['hubs'])+.5,interpolation='nearest')
 b.set_title('6%勾配試験：陸上格子の候補割当',loc='left',color=INK,fontsize=12,weight='bold')
 for a in (ax,b):
  for i,q in enumerate(c['hubs']):
   yy,xx=divmod(q['cell_id'],3000)
   a.scatter(xx,yy,marker='o' if q['existing'] else '*',s=83 if q['existing'] else 170,fc=COL[i+1],ec='white',lw=1.2,zorder=5)
   text=q['id'].split(id+'-')[1]+'  '+(q['name_ja'] or ('追加' if not q['existing'] else '維持'))
   # labels offset away from adjacent coast; map annotation is not new data
   offsets={'N08-U01':(8,12),'N08-U02':(-10,15),'N08-U03':(-28,-12),'N08-W105-P01':(12,-18),
            'N10-U01':(12,-15),'N10-W105-P01':(14,11),'N10-W105-P02':(12,11)}
   dx,dy=offsets[q['id']]
   a.annotate(text,(xx,yy),(dx,dy),textcoords='offset points',fontsize=9.5,color=INK,ha='right' if dx<0 else 'left',va='center',arrowprops=dict(arrowstyle='-',lw=.7,color='#334b55'),bbox=dict(boxstyle='round,pad=.17',fc='white',ec='none',alpha=.86),zorder=6)
 # show grid path, not constructed road
 for rr in doc['routes']:
  if rr['country_id']!=id:continue
  if rr['status']=='conditional_grid_path':
   yy,xx=np.divmod(np.array(rr['native_cell_ids']),3000);b.plot(xx,yy,'-',lw=1.05,color='#284652',alpha=.75,zorder=3)
  if 'ocean_path_native_cells' in rr:
   yy,xx=np.divmod(np.array(rr['ocean_path_native_cells']),3000);b.plot(xx,yy,'--',lw=2,color='#435eaa',zorder=4)
   for key in ('from_land_connector','to_land_connector'):
    yy,xx=np.divmod(np.array(rr[key]['native_cell_ids']),3000);b.plot(xx,yy,ls=':',lw=1.5,color='#435eaa',zorder=4)
   pp=[rr['from_port_native_land_cell'],rr['to_port_native_land_cell']];yy,xx=np.divmod(np.array(pp),3000);b.scatter(xx,yy,marker='s',s=24,fc='#435eaa',ec='white',lw=.7,zorder=5)
 un=[t['unassigned']['urban_population'] for t in c['catchment_comparison']]
 yy=.175
 for i,t in enumerate(c['catchment_comparison']):
  if i==0:fig.text(.044,yy,'未割当都市人口（勾配閾値は道路設計値ではない）',fontsize=10.5,weight='bold',color=INK)
  x=.05+i*.30;y=.122
  p=t['unassigned']['urban_population']/c['urban_population_target']
  a=fig.add_axes([x,y,.245,.025]);a.barh([0],[100],color='#dde0d8',height=.7);a.barh([0],[p*100],color=COL[0],height=.7);a.set_xlim(0,100);a.set_ylim(-.5,.5);a.axis('off')
  fig.text(x,y-.03,f"{t['max_sample_edge_grade_pct']:g}%：{t['unassigned']['urban_population']:,}人（{p:.1%}）",fontsize=10,color=INK)
 fig.text(.045,.050,'● 既存候補　★ 新規候補　赤褐＝陸上未割当　色別＝到達可能な候補圏　実線＝陸上格子経路　破線＝港未確認の海セル経路',fontsize=10,color=INK)
 note='地形はW104 R4診断（未採用）、細分格子を使用。海路は都市圏割当から除外。' if id=='N08' else '地形はW51未細分。W60との区別を保持。高地候補・水供給・実道路の成立を今後検証。'
 fig.text(.045,.021,note+'  実施設・実道路・通勤圏・容量の検証ではない。',fontsize=9.2,color='#536c72')
 fig.savefig(P/(id+'-hub-catchment.png'),dpi=160);plt.close(fig)
for c in doc['countries']:draw_one(c)
