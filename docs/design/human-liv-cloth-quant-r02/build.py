import csv,json,math,pathlib,copy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
p=pathlib.Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
d=json.loads((p/'input.json').read_text())
def write(name,header,rows):
    with (p/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
write('fabric-fast.csv',['sample','composition_reported','weave','warp_thread_cm','weft_thread_cm','areal_mass_g_m2','KES_T0_mm','FAST_E100_warp_pct','FAST_E100_weft_pct','FAST_B_warp_uNm','FAST_B_weft_uNm','FAST_G_N_m','FAST_ST_mm','source'],[x+['Materials2021 Tables1,2'] for x in d['fabric']])
cols=['sample','Kd_real','FAST_2mm','FAST_4mm','FAST_6mm','FAST_8mm','KES_2mm','KES_4mm','KES_6mm','KES_8mm']
write('drape-2021.csv',cols,d['drape'])
write('drape-2025.csv',['sample','composition','mass_g_m2','real_F_pct','virtual_F_pct','real_fold_count','virtual_fold_count','source'],[x+['Sustainability2025 Tables2,3'] for x in d['second']])
arr=np.array([x[1:] for x in d['drape']]);err=np.abs(arr[:,1:]-arr[:,0,None]);mae=err.mean(0);mx=err.max(0)
write('drape-error.csv',['published_sim_configuration','MAE_Kd','max_abs_Kd','sample_count'],[[x,float(a),float(b),len(arr)] for x,a,b in zip(cols[2:],mae,mx)])
def pattern(chest,waist,ease_c,ease_w,h,margin):
    a,b=(waist+ease_w)/4,(chest+ease_c)/4
    v=[[-a/2,0],[a/2,0],[b/2,h],[-b/2,h]]
    ed=[math.dist(v[i],v[(i+1)%4]) for i in range(4)]
    def norm(v,w):
        dx,dy=w[0]-v[0],w[1]-v[1];l=math.hypot(dx,dy);return dy/l,-dx/l
    ns=[norm(v[i],v[(i+1)%4]) for i in range(4)]
    def off(i):
        prev=ns[(i-1)%4];n=ns[i];den=1+prev[0]*n[0]+prev[1]*n[1]
        return [v[i][j]+margin*(prev[j]+n[j])/den for j in range(2)]
    cut=[off(i) for i in range(4)]
    panels=[dict(id=k,stitch_vertices=v,cut_vertices=cut,edge_mm=ed,grain=[0,1]) for k in ['P-FL','P-FR','P-BR','P-BL']]
    seams=[dict(a=panels[i]['id']+':east',b=panels[(i+1)%4]['id']+':west',a_mm=ed[1],b_mm=ed[3],reverse=True) for i in range(4)]
    return dict(body=dict(chest=chest,waist=waist),ease=dict(chest=ease_c,waist=ease_w),height=h,seam_allowance=margin,panels=panels,seams=seams,garment_circ=dict(chest=b*4,waist=a*4))
p0=pattern(1000,840,80,60,260,10);p1=pattern(1150,950,80,60,260,10)
def area(poly):
    return abs(sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))/2)
def fit(p,body):return {x:p['garment_circ'][x]-body[x] for x in body}
def act(c,event):
    s=copy.deepcopy(c)
    if event['id'] in s['events']:return s
    s['events'].append(event['id'])
    if event['type']=='wear':s['soil']+=event['soil'];s['wear']+=event['wear']
    elif event['type']=='wash':s['soil']=0;s['wet']=True
    elif event['type']=='dry':s['wet']=False
    elif event['type']=='repair':s['damage']=max(0,s['damage']-event['amount'])
    else:raise ValueError('event')
    return s
start=dict(id='cloth-id-1',size='fixed-pattern',soil=0,wear=0,wet=False,damage=2,events=[])
w=act(start,dict(id='e1',type='wear',soil=3,wear=1));washed=act(w,dict(id='e2',type='wash'));dry=act(washed,dict(id='e3',type='dry'));rep=act(dry,dict(id='e4',type='repair',amount=1))
tests={}
tests['paired_seams']=all(abs(x['a_mm']-x['b_mm'])<1e-9 for p_ in [p0,p1] for x in p_['seams'])
tests['edges_bound']=len({x['a'] for x in p0['seams']}|{x['b'] for x in p0['seams']})==8
tests['circumference']=fit(p0,p0['body'])=={'chest':80.,'waist':60.}
tests['allowance_independent']=p0['garment_circ']==pattern(1000,840,80,60,260,0)['garment_circ'] and area(p0['panels'][0]['cut_vertices'])>area(p0['panels'][0]['stitch_vertices'])
tests['size_mismatch']=fit(p0,p1['body'])['chest']<0 and p1['body']['chest']==1150
tests['resizing']=fit(p1,p1['body'])=={'chest':80.,'waist':60.}
tests['wash_independent']=washed['soil']==0 and washed['wear']==1 and washed['damage']==2
tests['dry_independent']=not dry['wet'] and dry['wear']==washed['wear']
tests['repair_independent']=rep['damage']==1 and rep['wear']==dry['wear'] and rep['soil']==dry['soil']
tests['event_once']=act(rep,dict(id='e4',type='repair',amount=1))==rep
tests['save_reload']=json.loads(json.dumps(p0))==p0
tests['drape_formula_endpoints']=abs((math.pi*90**2-math.pi*90**2)/(math.pi*(150**2-90**2)))<1e-12 and abs((math.pi*150**2-math.pi*90**2)/(math.pi*(150**2-90**2))-1)<1e-12
tests['error_recalc']=len(mae)==8 and np.all(mae>=0) and all(mx>=mae)
assert all(tests.values())
(p/'pattern-fixture.json').write_text(json.dumps({'scope':'synthetic band, not garment or fit simulation','baseline':p0,'resized':p1,'baseline_on_larger_body':fit(p0,p1['body']),'condition_states':[start,w,washed,dry,rep],'tests':{k:bool(v) for k,v in tests.items()}},ensure_ascii=False,indent=2))
fig,axs=plt.subplots(3,1,figsize=(10.8,11.2),dpi=125,facecolor='#f8f7f4',gridspec_kw={'height_ratios':[1,1,1.1]});fig.subplots_adjust(left=.18,right=.93,top=.87,bottom=.10,hspace=.58)
fig.text(.07,.96,'LIVS | 布の物性と垂れ方の比較',fontsize=24,weight='bold',color='#142838')
fig.text(.07,.927,'実測試料9種と論文のシミュレーション誤差。LIVSの描画検証ではない。',fontsize=11,color='#415467')
row=d['fabric'];y=np.arange(len(row));ax=axs[0]
ax.barh(y,[x[5] for x in row],color='#668a99',height=.65);ax.set_yticks(y,[x[0] for x in row]);ax.invert_yaxis();ax.set_xlim(0,415);ax.set_xlabel('g/m²')
for j,x in enumerate(row):ax.text(x[5]+5,j,f'{x[5]:g}',va='center',fontsize=9)
ax.set_title('01 | 面密度（実測、2021年）',loc='left',fontsize=14,weight='bold')
ax=axs[1];ax.barh(y-.16,[x[9] for x in row],height=.32,color='#537a92',label='縦糸方向');ax.barh(y+.16,[x[10] for x in row],height=.32,color='#d89768',label='横糸方向');ax.set_yticks(y,[x[0] for x in row]);ax.invert_yaxis();ax.set_xlabel('μN·m（FAST 曲げ剛性）');ax.legend(loc='upper right',frameon=False);ax.set_title('02 | 同じ布でも方向によって曲がり方が違う',loc='left',fontsize=14,weight='bold')
ax=axs[2];k=np.arange(4);ax.plot(k,mae[:4],'-o',color='#527a92',label='FAST入力');ax.plot(k,mae[4:],'-o',color='#d89768',label='KES入力');ax.set_xticks(k,['2','4','6','8']);ax.set_xlabel('論文本文のメッシュ辺長 mm');ax.set_ylabel('平均絶対誤差 Kd');ax.set_title('03 | 既報の解像度ごとのドレープ誤差（再計算）',loc='left',fontsize=14,weight='bold');ax.legend(frameon=False)
for ax in axs:ax.set_facecolor('white');ax.spines[['right','top']].set_visible(False);ax.grid(alpha=.18)
fig.text(.07,.045,'出典：Materials 2021 14:6259 表1,2,3,6。原著内の辺長表記の不一致は資料に記録。',fontsize=9,color='#415467')
fig.savefig(p/'cloth-measurements.png',bbox_inches='tight');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(11,6.3),dpi=125,facecolor='#f8f7f4');fig.subplots_adjust(top=.79,bottom=.25,left=.10,right=.95,wspace=.35)
fig.text(.07,.96,'LIVS | 体格と衣服サイズを分ける',fontsize=24,weight='bold',color='#142838')
fig.text(.07,.90,'人工4枚の胴帯による型紙・縫合の検査。完成した衣服ではない。',fontsize=12,color='#415467')
from matplotlib.patches import Polygon
for ax,pn,title in zip(axs,[p0,p1],['基準身体の型紙','大きい身体用の型紙']):
    v=pn['panels'][0];ax.add_patch(Polygon(v['cut_vertices'],closed=True,facecolor='#e4d5b6',edgecolor='#d89768',linewidth=2,label='裁断線'));ax.add_patch(Polygon(v['stitch_vertices'],closed=True,facecolor='#9cbac4',edgecolor='#345a70',linestyle='--',linewidth=2,label='縫合線'));ax.set_xlim(-185,185);ax.set_ylim(-20,300);ax.set_aspect('equal');ax.set_title(title,fontsize=13,weight='bold');ax.text(0,130,'同一パネル×4',ha='center',fontsize=12);ax.annotate('布の方向',xy=(0,240),xytext=(0,185),ha='center',arrowprops={'arrowstyle':'->','color':'#345a70'});ax.set_xlabel(f"完成周径：胸 {pn['garment_circ']['chest']:.0f}／腰 {pn['garment_circ']['waist']:.0f} mm");ax.set_ylabel('mm')
axs[0].legend(loc='upper center',bbox_to_anchor=(.5,-.19),ncol=2,fontsize=9,frameon=False)
fig.text(.07,.065,'基準型紙を大きい身体に着せると胸ゆとり -70 mm。身体を縮めて合わせない。',fontsize=11,color='#415467')
fig.text(.07,.035,'縫い代10mmは完成周径に加算しない。13/13の数理・状態・縫合検査。布物理は未確認。',fontsize=9,color='#415467')
fig.savefig(p/'cloth-pattern-fixture.png',bbox_inches='tight')
print(f'{sum(bool(v) for v in tests.values())}/{len(tests)} synthetic checks; published drape MAE', [round(float(x),4) for x in mae])

