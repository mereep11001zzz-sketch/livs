#!/usr/bin/env python3
import pathlib,csv,sys,subprocess,tempfile,os,math
from PIL import Image,ImageDraw,ImageFont
E=pathlib.Path(sys.argv[1]);bench=pathlib.Path(sys.argv[2]).resolve();out=pathlib.Path(sys.argv[3])
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1480,1150),'#14222b');d=ImageDraw.Draw(im)
def tx(x,y,s,size=20,col='#d5e0eb',b=False):d.text((x,y),s,font=font(size,b),fill=col)
tx(24,14,'R25 ｜ 推進と保護制動、下ろし動作を分離する',34,'white',True)
tx(26,68,'E3の実測時刻を抽出。右上バー：物理モード／推進率／両支持率／保護率／予測可／下ろし成立。',18)
tx(26,100,'金色：保護制動時の手→梁の合力、青：下ろしモード。実力を描画するだけで、矢印から合意や権限を推定しない。',17)
cases=[('normal-x','制動：実反力で運動エネルギーを減らす','brake'),('normal-x','下ろし：支持を保ったまま低下','lower'),('no-brake-cap','制動力なし：惰性移動','coast'),('weak-support','能力不足：推進を拒否','weak')]
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp)
 for i,(n,title,kind) in enumerate(cases):
  rows=list(csv.DictReader((E/(n+'.csv')).open()))
  if kind=='brake':row=min((v for v in rows if int(float(v['a92']))==2),key=lambda v:float(v['a96'])+float(v['a97']))
  elif kind=='lower':row=max((v for v in rows if int(float(v['a92']))==3),key=lambda v:float(v['a102']))
  elif kind=='coast':row=rows[1250]
  else:row=rows[1100]
  a=[float(row[f'a{k}'])for k in range(108)];p=t/(kind+'.csv')
  with p.open('w') as f:w=csv.DictWriter(f,fieldnames=row);w.writeheader();w.writerow(row)
  subprocess.run([str(bench),str(p),str(t/kind),'-'],check=True,env={**os.environ,'R25_ENDPOINT_ONLY':'1'})
  x=19+(i%2)*730;y=135+(i//2)*500
  d.rounded_rectangle((x,y,x+711,y+485),radius=10,fill='#20323f',outline='#536978')
  tx(x+12,y+10,f'{title} tick {int(a[0])}',20,'white',True)
  pp=list((t/kind).glob('frame-*.ppm'));assert len(pp)==1
  frame=Image.open(pp[0]).convert('RGB');frame.thumbnail((688,345));im.paste(frame,(x+12,y+46))
  tx(x+12,y+390,f'位置 ({a[64]:+.3f},{a[65]:+.3f})m 高さ {a[1]:.3f}m　水平速 {math.hypot(a[66],a[67]):.3f}m/s',16)
  tx(x+12,y+418,f'手力 ({a[68]+a[70]:+.1f},{a[69]+a[71]:+.1f})N　手仕事 {a[96]+a[97]:+.5f}J/tick',16)
  tx(x+12,y+447,f'実推進率 {100*a[93]:.0f}% ／ 保護率 {100*a[104]:.0f}% ／ 予測可 {int(a[106])} ／ 下ろし成立 {int(a[101])}',15)
tx(24,1130,'※ 固定下限面の代理であり、完全な人体動作・3D・製品FPSではない。値は実際の物理台帳。',14)
im.save(out)
