import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as p
from matplotlib.patches import Rectangle
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent; D=json.loads((P/'district-input.json').read_text())
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def box(ax,r,fc='none',ec='#26445c',**kw):
 a,b,c,d=r;ax.add_patch(Rectangle((a,b),c-a,d-b,facecolor=fc,edgecolor=ec,**kw))
def line(ax,coords,**kw):ax.plot(*zip(*coords),**kw)
def label(ax,x,z,s,size=8,**kw):ax.text(x,z,s,fontproperties=font,fontsize=size,ha='center',va='center',**kw)
J={'EX01':'独立試験室','bedroom':'寝室','living_kitchen':'居間・台所','bath':'浴室','core':'階段・昇降機','bedroom_A':'寝室A','bedroom_B':'寝室B','bedroom_C':'寝室C','study':'書斎','retail':'売場','stock':'倉庫','checkout':'会計','staff':'職員室','workshop':'工房','materials':'材料室','office':'事務室','classroom_A':'教室A','classroom_B':'教室B','hall':'集会','toilets':'洗面・便所','study_A':'学習A','study_B':'学習B','library':'図書室','exam':'診察','treatment':'処置','waiting':'待合','desk':'窓口','movement':'運動検証'}
def draw_floor(ax,b,f,large=False):
 r=b['bbox'];box(ax,r,'#263f52',lw=.8);box(ax,f['hall'],'#e0eef2',lw=0)
 if 'approach'in f:box(ax,f['approach'],'#e0eef2',lw=0);box(ax,f['portal_connector'],'#e0eef2',lw=0)
 for room in f['rooms']:
  a,z,c,e=room['bbox'];box(ax,room['bbox'],'#f6e9d5',lw=.3)
  if room['name']!='movement':label(ax,(a+c)/2,(z+e)/2,J[room['name']],9 if large else 6.5,color='#163045')
  box(ax,room['turn_zone'],'none','#51a5b3',lw=.65,ls='--')
  dc=room['door']['center'];w=room['door']['clear_width']; 
  if 'side' in room:
   line(ax,[[dc[0],dc[1]-w/2],[dc[0],dc[1]+w/2]],lw=2,color='#fff')
  else:line(ax,[[dc[0]-w/2,dc[1]],[dc[0]+w/2,dc[1]]],lw=2,color='#fff')
  for obj in room['items']:
   box(ax,obj['bbox'],'#765a43',lw=.3); box(ax,obj['service_clear'],'none','#a18b68',lw=.4,ls=':')
  if 'EX01'in room:
   e=room['EX01'];box(ax,e['outside_wall_bbox'],'#42778a',lw=.75);box(ax,e['bbox'],'#e2edf1',lw=.55)
   for i,(low,hi) in enumerate(e['partitions_x_local']):
    for zl,zh in [(0,.8),(e['openings_z_local']['G'+str(i+1)][1],3.2),(3.78,5)]:
     box(ax,[15+low,112+zl,15+hi,112+zh],'#263f52',lw=0)
   box(ax,[16.8,112.8,17.2,113.28],'#b44b41',lw=.5)
   label(ax,18,116.3,'6×5m',7)
  if 'vertical_core'in room:
   v=room['vertical_core'];box(ax,v['stairs'],'#b99e77',lw=.6);box(ax,v['lift_shaft'],'#a1b8bc',lw=.6)
  if 'movement_zones'in room:
   for n,r2 in room['movement_zones'].items():
    box(ax,r2,'#b9d5b5','#47745f',lw=.6);label(ax,(r2[0]+r2[2])/2,(r2[1]+r2[3])/2,{'flat':'平地','steps':'段差','slope':'坂','contact':'接触'}[n],7)
 for e in f['exits']:
  x,z=e['center'];line(ax,[[x-.75,z],[x+.75,z]],lw=2.5,color='#fff')
  if e['primary']:ax.plot(x,z,'v',color='#048a86',ms=4)
 ax.set_xlim(r[0]-1,r[2]+1);ax.set_ylim(r[1]-1,r[3]+1);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);ax.set_title(b['label']+' F'+str(f['floor'])+f'｜{r[2]-r[0]:g}×{r[3]-r[1]:g} m',fontproperties=font,fontsize=12)
 for sp in ax.spines.values():sp.set_visible(False)
fig,axs=p.subplots(3,3,figsize=(14,12),facecolor='#f8f7f2')
fs=[(b,f) for b in D['buildings'] for f in b['floorplans']]
for ax,(b,f) in zip(axs.flat,fs):draw_floor(ax,b,f)
fig.suptitle('LIVS / WORLD131   街区・実寸平面設計候補',fontproperties=font,fontsize=21,y=.98)
fig.text(.5,.02,'薄青＝廊下2.4m　茶色＝家具・設備　破線＝操作／転回余地　白＝開口　緑▽＝主入口　※実装・採用前',ha='center',fontproperties=font,fontsize=11)
fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(P/'WORLD131-floorplans.png',dpi=150);p.close(fig)
fig,ax=p.subplots(figsize=(12,10),facecolor='#f8f7f2');ax.set_facecolor('#e5eee4')
box(ax,D['road'],'#697780',lw=0)
for path in D['footpaths']:
 a,b=[D['nodes'][path[k]] for k in ['from','to']];line(ax,[a,b],color='#f7f5e7',lw=3 if path['kind']!='crossing' else 4)
for b in D['buildings']:
 r=b['bbox'];box(ax,r,'#dbe2df' if b['floors'] else '#b8d5b1',lw=1)
 if b['floors']:
  for room in b['floorplans'][0]['rooms']:box(ax,room['bbox'],'none','#698898',lw=.45)
 else:
  g=b['garden'];box(ax,g['pond'],'#5da6b4');box(ax,g['planting'],'#5b9f61')
  for r2 in g['path_boxes']:box(ax,r2,'#f7f5e7',lw=0)
 label(ax,(r[0]+r[2])/2,(r[1]+r[3])/2,b['label'],9,color='#23384a',bbox=dict(facecolor='white',alpha=.85,edgecolor='none',pad=1))
for R in D['utilities']['routes']:line(ax,R['points_xz'],color='#167da5' if R['type']=='water' else '#d18329',ls='--',lw=.9,alpha=.9)
ax.set_xlim(-2,202);ax.set_ylim(-2,162);ax.set_aspect('equal');ax.set_xticks(range(0,201,20));ax.set_yticks(range(0,161,20));ax.grid(lw=.2);ax.set_xlabel('X east [m]');ax.set_ylabel('Z north [m]')
ax.set_title('WORLD131 街区の実寸配置と埋設経路候補　200×160m',fontproperties=font,fontsize=17)
ax.text(3,5,'青破線＝水　橙破線＝電力　白＝歩行路\n地盤・施工・配管容量・避難の成立は未検証',fontproperties=font,fontsize=10,bbox=dict(facecolor='white',alpha=.85,edgecolor='none'))
fig.savefig(P/'WORLD131-district-services.png',dpi=150,bbox_inches='tight');p.close(fig)
fig,(a,b,c)=p.subplots(1,3,figsize=(16,6),facecolor='#f8f7f2')
home=D['buildings'][0];draw_floor(a,home,home['floorplans'][0],True);draw_floor(b,home,home['floorplans'][1],True)
# dimensioned vertical section schematic, not structural design
box(c,[0,-.2,10,0],'#26445c');box(c,[0,2.7,10,3.2],'#26445c');box(c,[0,5.9,10,6.4],'#26445c')
for x in [0,9.8]:box(c,[x,0,x+.2,5.9],'#26445c')
line(c,[[2,0],[4,1.6],[2,3.2]],color='#b88640',lw=3);box(c,[7,0,8.8,5.9],'#a1b8bc'); 
label(c,5,1.5,'F1  天井2.70m',12);label(c,5,4.8,'F2  天井2.70m',12)
label(c,3.5,.65,'階段候補\n20段×160mm',8);label(c,7.9,3.2,'昇降機\n予約域',9)
for y in [0,3.2,6.4]:line(c,[[10.2,y],[11,y]],color='#26445c',lw=.7);label(c,11.4,y,f'{y:g}m',9)
c.set_xlim(-.5,12.5);c.set_ylim(-.3,6.9);c.set_aspect('equal');c.axis('off');c.set_title('階高・上下移動の断面候補',fontproperties=font,fontsize=12)
fig.suptitle('住宅＋EX01　平面／断面の接続条件',fontproperties=font,fontsize=19);fig.tight_layout(rect=(0,.02,1,.92));fig.savefig(P/'WORLD131-home-section.png',dpi=170);p.close(fig)
H=D['ordinary_home_alternative'];fig,ax=p.subplots(figsize=(9,7),facecolor='#f8f7f2')
box(ax,H['bbox'],'#263f52');box(ax,H['corridor'],'#deedf0');box(ax,H['entry_connector'],'#deedf0')
for r in H['rooms']:
    a,z,c,e=r['bbox'];box(ax,r['bbox'],'#f3e3ce',lw=.4)
    label(ax,(a+c)/2,(z+e)/2,{'bedroom_1':'寝室1（2人）','bedroom_2':'寝室2（1人）','living_kitchen':'居間・台所','bath':'洗面・便所'}[r['name']],10)
    x,z=r['door_center'];line(ax,[[x-.45,z],[x+.45,z]],lw=4,color='white')
    for o in r['furn']:
        box(ax,o['bbox'],'#765a43',lw=.5);box(ax,o['service_clear'],'none','#b3986e',ls=':',lw=1)
        a,z,c,e=o['bbox'];label(ax,(a+c)/2,(z+e)/2,{'bed':'ベッド','double_bed':'ダブル','shelf':'棚','desk':'机','kitchen':'台所','table':'食卓','sink':'洗面','toilet':'便器'}[o['type']],7,color='white')
ax.set_xlim(24.9,36);ax.set_ylim(107.95,116.95);ax.set_aspect('equal');ax.set_xlabel('X east [m]');ax.set_ylabel('Z north [m]');ax.grid(lw=.2)
ax.set_title('住宅比較候補｜試験施設の一室だけで78.4m²',fontproperties=font,fontsize=18)
fig.text(.5,.02,'9.8×8.0m／廊下1.5m／2寝室＋居間・台所＋洗面便所　既存家具と併存しない比較案',fontproperties=font,fontsize=10,ha='center')
fig.savefig(P/'WORLD131-ordinary-home.png',dpi=160,bbox_inches='tight');p.close(fig)
