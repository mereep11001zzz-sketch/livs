#!/usr/bin/env python3
import pathlib,csv,sys,subprocess,tempfile,os,math
from PIL import Image,ImageDraw,ImageFont
E=pathlib.Path(sys.argv[1]);bench=pathlib.Path(sys.argv[2]).resolve();out=pathlib.Path(sys.argv[3])
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1480,1130),'#14222b');d=ImageDraw.Draw(im)
def tx(x,y,s,size=20,col='#d5e0eb',b=False):d.text((x,y),s,font=font(size,b),fill=col)
tx(24,14,'R24 ｜ 実際に動いている最中の水平力と障害物',34,'white',True)
tx(26,68,'E3 単独物理の実測時刻を抽出。水平の矢印は手から梁、床から身体、環境から梁の合力。Dの自律経路や権限とは別。',17)
cases=[('x','X方向運搬：加速'),('diagonal','斜めに運搬：加速'),('blocked','物理障害物：接触停止'),('withdraw','片側解除：落ち着くまで')]
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp)
 for i,(n,title) in enumerate(cases):
  rows=list(csv.DictReader((E/(n+'.csv')).open()))
  if n=='blocked':row=max(rows,key=lambda v:math.hypot(float(v['a76']),float(v['a77'])) if float(v['a86']) else -1)
  elif n=='withdraw':row=max(rows[1101:1200],key=lambda v:math.hypot(float(v['a76']),float(v['a77'])))
  else:row=max(rows,key=lambda v:math.hypot(float(v['a68'])+float(v['a70']),float(v['a69'])+float(v['a71'])))
  a=[float(row[f'a{k}'])for k in range(92)];p=t/(n+'.csv')
  with p.open('w') as f:w=csv.DictWriter(f,fieldnames=row);w.writeheader();w.writerow(row)
  # Ledger one actual row; standalone diagnostic; no state mutation.
  ob=pathlib.Path(__file__).parent/'results/e3-obstacle.tsv' if n=='blocked' else '-'
  subprocess.run([str(bench),str(p),str(t/n),str(ob)],check=True,env={**os.environ,'R24_ENDPOINT_ONLY':'1'})
  x=19+(i%2)*730;y=104+(i//2)*505
  d.rounded_rectangle((x,y,x+711,y+488),radius=10,fill='#20323f',outline='#536978')
  tx(x+12,y+10,f'{title}  tick {int(a[0])}',24,'white',True)
  pp=list((t/n).glob('frame-*.ppm'));assert len(pp)==1
  frame=Image.open(pp[0]).convert('RGB');frame.thumbnail((688,370));im.paste(frame,(x+12,y+47))
  tx(x+12,y+405,f'位置 ({a[64]:+.3f},{a[65]:+.3f})m　速度 ({a[66]:+.3f},{a[67]:+.3f})m/s',17)
  tx(x+12,y+436,f'手合力 ({a[68]+a[70]:+.1f},{a[69]+a[71]:+.1f})N　環境 ({a[76]:+.1f},{a[77]:+.1f})N',17)
  tx(x+12,y+463,f'衝突 {int(a[86])} ／ 移動成立状態 {int(a[91])}',14,'#e6a09a' if a[86] else '#d5e0eb')
tx(24,1110,'※ 赤：環境合力（支持面摩擦を含む）、紫：手→梁の水平力。反力表示は診断尺度、人体・3D・製品FPSではない。',14)
im.save(out)
