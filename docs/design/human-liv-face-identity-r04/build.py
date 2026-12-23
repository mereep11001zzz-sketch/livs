from pathlib import Path
import csv,json,hashlib,math
from PIL import Image
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
p=Path(__file__).parent
def read(n):
 with (p/n).open() as f:return list(csv.DictReader(f))
r=read('landmarks.csv');m=read('soft-tissue-method.csv');age=read('soft-tissue-age.csv')
src={'M01':'c4846832b4b6b2951e94a16096f3338a389908ea','F01':'f8ffb3639fa122a7a225a624b7828dd6d9e6dba9'}
def get_image(person):
 f=p/(person+'-source.png')
 if not f.exists():f=p.parent/'human-liv-baseline-r03'/('approved-'+person+'-face-crop.png')
 b=f.read_bytes()
 assert hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==src[person]
 return Image.open(f)
def pt(row):return np.array([float(row['x_px']),float(row['y_px'])])
def rad(row):return float(row['uncertainty_px'])
checks={'unique_ids':len({(x['person'],x['feature']) for x in r})==len(r),'unknown_no_coordinate':all(not x['x_px'] and not x['y_px'] and not x['uncertainty_px'] for x in r if x['visibility'] in ('occluded','unobserved'))}
metrics=[]
pairs=[('eye_open_screen_left','upper_lid_screen_left','lower_lid_screen_left'),('eye_open_screen_right','upper_lid_screen_right','lower_lid_screen_right'),('eye_fissure_screen_left','outer_canthus_screen_left','inner_canthus_screen_left'),('eye_fissure_screen_right','inner_canthus_screen_right','outer_canthus_screen_right'),('inner_canthi','inner_canthus_screen_left','inner_canthus_screen_right'),('outer_canthi','outer_canthus_screen_left','outer_canthus_screen_right'),('nose_width','nose_wing_screen_left','nose_wing_screen_right'),('mouth_width','mouth_corner_screen_left','mouth_corner_screen_right'),('lip_height','lip_contact_mid','lower_lip_bottom'),('cheek_width','cheek_outline_screen_left','cheek_outline_screen_right'),('jaw_turn_width','jaw_turn_screen_left','jaw_turn_screen_right'),('ear_height_screen_left','ear_rim_top_screen_left','ear_lobe_screen_left'),('ear_height_screen_right','ear_rim_top_screen_right','ear_lobe_screen_right')]
colors={'eye':'#4ed8ed','nose':'#ffd26b','mouth':'#fa98c0','contour':'#a5f28d'}
for person in src:
 im=get_image(person);rs=[x for x in r if x['person']==person];d={x['feature']:x for x in rs}
 visible=[x for x in rs if x['visibility'] not in ('occluded','unobserved')]
 checks['bounds_'+person]=all(0<=pt(x)[0]<im.width and 0<=pt(x)[1]<im.height for x in visible)
 P=pt(d['pupil_screen_left']);Q=pt(d['pupil_screen_right']);eye=float(np.linalg.norm(P-Q));eyerr=math.sqrt(2)*(rad(d['pupil_screen_left'])+rad(d['pupil_screen_right']))
 for metric,a,b in pairs:
  if not(d[a]['x_px'] and d[b]['x_px']):
   metrics.append([person,metric,'','','','occluded']);continue
  val=float(np.linalg.norm(pt(d[a])-pt(d[b])));err=math.sqrt(2)*(rad(d[a])+rad(d[b]))
  metrics.append([person,metric,val/eye,max(0,val-err)/(eye+eyerr),(val+err)/(eye-eyerr),'2D observation range'])
 fig,axs=plt.subplots(1,3,figsize=(12.6,5.9),dpi=125,facecolor='#101f2b')
 fig.subplots_adjust(left=.025,right=.98,top=.78,bottom=.16,wspace=.12)
 fig.text(.04,.94,'LIVS | '+person+' 採用原画の局所照合',fontsize=26,weight='bold',color='white')
 fig.text(.04,.88,'同一原画の表示。点は見かけの位置で、3D・実寸・隠れた耳根/後頭部は未確定。',fontsize=12,color='#c4d4df')
 groups=[('eye',),('nose','mouth'),('contour',)]
 titles=['01 | 目・まぶた・眉','02 | 鼻・唇の輪郭','03 | 頬・顎・耳の輪郭']
 for ax,gs,title in zip(axs,groups,titles):
  ax.imshow(im);ax.set_title(title,color='white',fontsize=14,weight='bold');ax.axis('off')
  for x in visible:
   if x['group'] not in gs:continue
   x0,y0=pt(x);c=colors[x['group']]
   ax.scatter(x0,y0,s=22,facecolors=c,edgecolors='#10212b',linewidth=.7,zorder=3)
   ax.add_patch(plt.Circle((x0,y0),rad(x),edgecolor=c,facecolor='none',alpha=.7,linewidth=.8,linestyle='--' if x['visibility']!='visible' else '-'))
  for _,an,bn in pairs:
   if d[an]['group'] in gs and d[bn]['group'] in gs and d[an]['x_px'] and d[bn]['x_px']:
    x1,y1=pt(d[an]);x2,y2=pt(d[bn]);ax.plot([x1,x2],[y1,y2],c=colors[d[an]['group']],lw=.7,alpha=.5)
 fig.text(.04,.08,'円：目視による座標誤差の目安。画面左右で記録し解剖左右に推測変換しない。',fontsize=11,color='#c4d4df')
 fig.text(.04,.04,'原画固定：耳の付け根、頭頂・後頭部、真の奥行きは新規補完として別管理。',fontsize=10,color='#c4d4df')
 fig.savefig(p/(person+'-identity-overlay.png'),bbox_inches='tight');plt.close(fig)
with (p/'metrics.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['person','metric','ratio_to_pupil_spacing','conservative_min','conservative_max','status']);w.writerows(metrics)
checks['all_intervals_valid']=all(x[2]=='' or x[3]<=x[2]<=x[4] for x in metrics)
checks['nonuniform_depth']=max(float(x['MR_mean_mm']) for x in m)/min(float(x['MR_mean_mm']) for x in m)>5
checks['method_difference']=any(abs(float(x['MR_mean_mm'])-float(x['needle_mean_mm']))>=3 for x in m)
checks['no_negative_source_depth']=all(float(x[k])>0 for x in m for k in ['MR_mean_mm','needle_mean_mm'])
checks['no_fixed_age_scale']=any(float(x['M_over46_mean_mm'])>float(x['M_18_24_mean_mm']) for x in age) and any(float(x['M_over46_mean_mm'])<float(x['M_18_24_mean_mm']) for x in age)
assert all(checks.values())
(p/'checks.json').write_text(json.dumps(dict(checks=checks,source_blobs=src,scope='2D image coordinate and published data sanity only'),indent=2))
print(sum(checks.values()),len(checks),'visible',len([x for x in r if x['x_px']]),'total',len(r))
