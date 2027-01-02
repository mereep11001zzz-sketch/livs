#!/usr/bin/env python3
from pathlib import Path
import csv,json,sys,math
from PIL import Image,ImageDraw,ImageFont
C=Path(sys.argv[1]);O=Path(sys.argv[2]);E=C/'evidence'
def F(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1380,1450),'#13202b');d=ImageDraw.Draw(im)
def txt(x,y,s,size=20,col='#cad7e5',bold=False):d.text((x,y),s,font=F(size,bold),fill=col)
txt(25,17,'R21 ｜ 2人の支持力は、実際の荷重と釣り合うか',34,'white',True)
txt(25,65,'1mの剛体梁、下向き120N、重心 x=0.70m。物理・権限台帳の実値を表示。',20)
txt(25,97,'青緑：左支持  橙：右支持  灰：ベンチ接触反力  赤：重力120N',18)
cases=[('normal','正常：弱い左・強い右'),('swapped','逆配置：右が不足'),('alt-fresh','支持点変更：左を x=0.5m'),('withdraw-right','右支持の離脱'),('early-reposition','早すぎる位置変更：不成立'),('late-recovery','時間をかけた立て直し')]
for i,(n,title) in enumerate(cases):
 x=24+(i%2)*680;y=138+(i//2)*425;P=E/f'support-{n}21'
 rows=list(csv.DictReader((P/'render-ledger.tsv').open(),delimiter='\t'));r=rows[-1]
 task=json.load(open(P/'task-stats.json'));outcome=task['sessions'][-1]['group'][7] if task['sessions'] else 0
 d.rounded_rectangle((x,y,x+650,y+410),radius=12,fill='#1b2d3a',outline='#4b6576',width=1)
 txt(x+14,y+10,title,23,'white',True)
 # Fixed crop of exact D endpoint PPM, no reprojected/invented anatomy.
 frame=Image.open(P/'render-last.ppm').convert('RGB').crop((120,20,520,380))
 frame=frame.resize((300,270),Image.Resampling.NEAREST);im.paste(frame,(x+15,y+49))
 f=lambda k:float(r[k])
 txt(x+322,y+64,f'実tick {r["tick"]}',18)
 txt(x+322,y+99,f'重心高さ {f("z_m"):.3f}m',18)
 txt(x+322,y+131,f'傾き {math.degrees(f("theta_rad")):+.1f}°',18)
 txt(x+322,y+170,f'左 {f("avg_left_N"):.1f} / 上限{f("cap_left_N"):.0f}N',18,'#71d4c1')
 txt(x+322,y+202,f'右 {f("avg_right_N"):.1f} / 上限{f("cap_right_N"):.0f}N',18,'#f2b75d')
 txt(x+322,y+234,f'ベンチ {f("avg_bench0_N")+f("avg_bench1_N"):.1f}N',18,'#a5a9bd')
 txt(x+322,y+273,f'共同結果 {outcome or "なし"}',19,'#a6ebcc' if outcome else '#e6a09a',True)
 txt(x+16,y+344,f'支持点 x={f("x_left_m"):.2f} / {f("x_right_m"):.2f}m',17)
 txt(x+16,y+373,'矢印＝直前物理tickの平均反力',16)
txt(25,1420,'※ 模式支持柱・線幅は表示用。手指・筋力・人体把持、3D深度の合格ではない。共同結果は同期台帳で別検証。',16)
im.save(O)
