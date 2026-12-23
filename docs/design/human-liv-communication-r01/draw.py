from pathlib import Path
import json, numpy as np, zipfile, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from PIL import Image, ImageDraw, ImageFont
P=Path(__file__).parent
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
plt.rcParams['axes.unicode_minus']=False
r=json.load(open(P/'loopback-result.json'));cases=r['cases']
BG='#F0F3ED';INK='#244046';TEAL='#2D867C';GOLD='#D3A557';RED='#C34E39'
labels=['正面 1m','正面 4m','左（HRTF off）','右（HRTF off）','ゲイン0.25','聴者の向き変更','左（HRTF on）','右（HRTF on）'][:len(cases)]
fig,ax=plt.subplots(figsize=(12.8,6.8),facecolor=BG)
x=np.arange(len(cases))
left=[max(-60,c['db_L']) for c in cases];right=[max(-60,c['db_R']) for c in cases]
ax.bar(x-.19,np.array(left)+60,bottom=-60,width=.36,color=TEAL,label='左チャンネル')
ax.bar(x+.19,np.array(right)+60,bottom=-60,width=.36,color=GOLD,label='右チャンネル')
for n,c in enumerate(cases):
 if c['db_L']<-60:ax.text(n-.19,-58,'<−60',ha='center',va='bottom',fontsize=9,color=INK,rotation=90)
 if c['db_R']<-60:ax.text(n+.19,-58,'<−60',ha='center',va='bottom',fontsize=9,color=INK,rotation=90)
ax.set_xticks(x,labels,rotation=22,ha='right');ax.set_ylim(-60,-12);ax.set_ylabel('実レンダー RMS (dBFS)');ax.grid(axis='y',alpha=.25);ax.legend(loc='upper right')
ax.set_title('距離・方向・聴取向き・HRTFへの反応を、実際に音声波形で確認',fontsize=16,color=INK,pad=14)
fig.suptitle('OpenAL Soft 1.24.2 ループバック試験｜8出力・10条件検査',fontsize=21,color=INK,weight='bold',y=.97)
fig.text(.5,.025,'人工2音の信号。ゲイン0.25は単純減衰の比較で壁の実測ではない。実会話、STT/TTS、実ゲーム、実ヘッドホンは未検証。',ha='center',fontsize=10,color=RED)
fig.tight_layout(rect=[.025,.07,.98,.91]);fig.savefig(P/'audio-loopback-review.png',dpi=150,facecolor=BG)
plt.close(fig)
# UI mock with exact observed projection
conv=json.load(open(P/'conversation-result.json'));W,H=1440,900
im=Image.new('RGB',(W,H),'#151C1D');d=ImageDraw.Draw(im)
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';B='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(x,y,s,sz=23,c='#F7F4EB',bold=False,anchor='lt'):
 ft=ImageFont.truetype(B if bold else F,sz,index=0);d.text((x,y),s,font=ft,fill=c,anchor=anchor)
 bb=d.textbbox((x,y),s,font=ft,anchor=anchor);assert bb[0]>=0 and bb[1]>=0 and bb[2]<=W and bb[3]<=H,(s,bb)
def box(x,y,w,h,fill='#25302F',out='#4F635F'):
 d.rounded_rectangle((x,y,x+w,y+h),radius=20,fill=fill,outline=out,width=2)
def tag(x,y,w,s,c):
 box(x,y,w,38,'#17211F',c);t(x+15,y+8,s,19,c,True)
def line(x,y,w):d.line((x,y,x+w,y),fill='#4F635F',width=2)
t(40,28,'LIVS',40,'#E7BE75',True);t(175,36,'会話・言語習得・通信の理解',31,'#F7F4EB',True);t(1400,39,'言語UI 設計案',24,'#78D8C4',True,'rt');line(40,94,1360)
t(40,110,'聞こえた音・本人が理解した意味・翻訳された結果・世界の事実を別々に扱う。',21,'#B6C6BE')
box(40,165,700,600);t(65,190,'近くのリヴから聞こえた言葉',26,bold=True)
tag(65,244,155,'聞こえた', '#78D8C4');t(65,303,'luma tava seni',34,bold=True)
t(65,365,'本人が理解できた意味',24,'#E7BE75',True)
for j,(fm,meaning) in enumerate([('luma','水'),('tava','…'),('seni','…')]):
 x=65+j*216;box(x,418,200,110,'#17211F','#78D8C4' if j==0 else '#4F635F')
 t(x+100,438,fm,24,'#B6C6BE',False,'mt');t(x+100,486,meaning,32,'#78D8C4' if j==0 else '#E7BE75',True,'mt')
t(65,571,'不明な語はそのまま不明。',22,'#E7BE75',True)
t(65,615,'1. 聞き返す  2. 調べる  3. 通訳に頼む',22)
t(65,681,'※この言語は人工例。実世界の既存言語ではない。',17,'#B6C6BE')
box(765,165,635,306);t(790,190,'翻訳機器で補った意味',26,bold=True)
tag(790,245,174,'翻訳の結果','#E7BE75')
t(790,310,'あとで水を持ってきて',32,bold=True)
t(790,370,'機器の意味補助。本人の言語能力はまだ変化しない。',19,'#B6C6BE')
box(765,491,635,274);t(790,517,'遮蔽・距離・通信の表示例',26,bold=True)
tag(790,570,175,'近くで聞こえる','#78D8C4')
tag(1000,570,180,'遮蔽で不明','#E7BE75')
tag(790,628,256,'通信の接続を確認','#B6C6BE')
t(790,700,'届かなかった内容は字幕に表示しない。',19,'#B6C6BE')
line(40,835,1360);t(40,852,'会話・知覚 UI R01 ｜ 人物別の認識と学習の境界',18,'#B6C6BE');t(1400,852,'架空データ ・ 実ゲーム未実装',18,'#E7BE75',True,'rt')
im.save(P/'language-ui.png',optimize=True)
# zip actual wav byte outputs; no third-party audio or voice.
with zipfile.ZipFile(P/'loopback-wav.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for c in cases:
  f=P/(c['case']+'.wav')
  assert hashlib.sha256(f.read_bytes()).hexdigest()==c['sha256']
  z.write(f,f.name)
with zipfile.ZipFile(P/'loopback-wav.zip') as z:
 for c in cases:assert hashlib.sha256(z.read(c['case']+'.wav')).hexdigest()==c['sha256']
m={}
for f in ['audio-loopback-review.png','language-ui.png','loopback-wav.zip']:
 p=P/f;m[f]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 if f.endswith('.png'):i=Image.open(p);i.load();m[f]['size']=list(i.size)
(P/'artifact-check.json').write_text(json.dumps(m,indent=2)+'\n')
