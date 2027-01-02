#!/usr/bin/env python3
import pathlib,csv,sys,subprocess,tempfile,os,math,json
from PIL import Image,ImageDraw,ImageFont
E=pathlib.Path(sys.argv[1]);bench=pathlib.Path(sys.argv[2]).resolve();out=pathlib.Path(sys.argv[3])
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1540,1170),'#14222b');d=ImageDraw.Draw(im)
def tx(x,y,s,size=20,col='#d5e0eb',b=False):d.text((x,y),s,font=font(size,b),fill=col)
tx(24,14,'R26 ｜ 再接触した瞬間の手・台の実測インパルス',34,'white',True)
tx(26,68,'上面の小バーは各側の実測閉じ速度、手／台の力積、仕事、散逸、圧縮、ピーク、終了時相対速度・実接触。',18)
tx(26,100,'赤印は力発生の記録を終了時の材質点に添えた診断表示。サブステップ発生の正確な座標や人体ではない。',17)
cases=[('slow','緩やか：両手の再接触'),('rapid','急な指令：速度制限下の再接触'),('no-cap','支持力なし：力発生なし'),('one-hand','片側のみ：片側の力発生')]
manifest=[]
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp)
 for i,(n,title) in enumerate(cases):
  rows=list(csv.DictReader((E/(n+'.csv')).open()))
  cand=[v for v in rows if float(v['a0'])>=1600 and float(v['a110'])+float(v['a111'])>0]
  row=cand[0]if cand else next(v for v in rows if int(float(v['a0']))==1767)
  a=[float(row[f'a{k}'])for k in range(136)];p=t/(n+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=row,lineterminator='\n');w.writeheader();w.writerow(row)
  subprocess.run([str(bench),str(p),str(t/n),'-'],check=True,env={**os.environ,'R26_ENDPOINT_ONLY':'1'})
  x=19+(i%2)*760;y=135+(i//2)*510
  d.rounded_rectangle((x,y,x+741,y+493),radius=10,fill='#20323f',outline='#536978')
  tx(x+12,y+10,f'{title}　tick {int(a[0])}',21,'white',True)
  pp=list((t/n).glob('frame-*.ppm'));assert len(pp)==1
  frame=Image.open(pp[0]).convert('RGB');frame.thumbnail((715,345));im.paste(frame,(x+12,y+46))
  tx(x+12,y+392,f'接触閉じ速度 L/R {a[108]:.4f}/{a[109]:.4f}m/s、発生回数 {int(a[110])}/{int(a[111])}',16)
  tx(x+12,y+420,f'手力積 {a[112]+a[113]:.3f}N·s、台力積 {a[122]+a[123]:.3f}N·s',16)
  tx(x+12,y+448,f'平均手支持 {a[5]+a[6]:.1f}N、平均台反力 {a[7]+a[8]:.1f}N',16)
  tx(x+12,y+473,f'最終サブステップの手接触 L/R {int(a[124])}/{int(a[125])}、台 L/R {int(a[133])}/{int(a[134])}',14)
  manifest.append({'profile':n,'tick':int(a[0]),'actual_state':a,'checks':json.loads((t/n/'checks.json').read_text())})
tx(24,1150,'※ 固定下限面と手先の代理、完全な人体・3D・製品FPSではない。物理の力・画像から権限を推定しない。',14)
im.save(out)
(out.parent/'results/contact-image-samples.json').write_text(json.dumps(manifest,indent=2)+'\n')
