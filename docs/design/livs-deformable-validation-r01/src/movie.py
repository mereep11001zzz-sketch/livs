"""Build a silent inspection reel from every consecutively sampled state. No interpolation."""
import json, sys, subprocess as sp, hashlib
from functools import lru_cache
from pathlib import Path as P
from plates import PAPER, WHITE, INK, SUB, GRID, TEAL, RED, GOLD, Image, ImageDraw, txt, rule, B, data, vals
import numpy as np

SCENES=[
    ('CP01  /  Blender','円形布のドレープ','曲げ 3.2','曲げ 25.0','disk_soft','disk_firm'),
    ('CP02 + 05  /  Blender','ピンと二層の接触','ピン布と球','二層の布','pin','layers'),
    ('HP01–03  /  Blender','風の有無で比べる','支持移動と風','支持移動のみ','hair','hair_calm'),
    ('HP04  /  Blender','球をすり抜ける対照','接触あり','接触なし','hair','hair_free'),
    ('DP01 + 03  /  C++','布を同じ状態から分岐','風あり','風なし','cloth_base','cloth_no_wind'),
    ('DP01 + 03  /  C++','毛を同じ状態から分岐','風あり','風なし','hair_base','hair_no_wind')]
@lru_cache(None)
def sample(case,field):return B(case,field)
@lru_cache(None)
def change(kind):
    r=data('evidence/derived/response.csv',kind=kind,trial='no_wind')
    return np.r_[np.zeros(15),vals(r,'max_free_mm')[::2]]
def caption(k,j):
    if k==0:
        return [f"Kd   {sample(c,'drape_Kd')[j]:.3f}    /    {int(sample(c,'lobes')[j])} 山" for c in SCENES[k][-2:]],'直径 300 mm    /    台 180 mm    /    縁の投影'
    if k==1:
        return [f"球とのすき間   {sample('pin','obstacle_gap_mm')[j]:.2f} mm",f"層の上下差   {sample('layers','layer_z_mm')[j]:.2f} mm"],'重力 9.81 m/s²    /    層の初期差 30 mm'
    if k in (2,3):
        return [f"最小すき間   {sample(c,'obstacle_gap_mm')[j]:.2f} mm" for c in SCENES[k][-2:]],'4 ガイド ＋ 描画毛 32 本    /    表示半径 2.6 倍'
    kind='cloth' if k==4 else 'hair'
    return ['960 Hz    /    16 反復',f'最大の位置差   {change(kind)[j]:.1f} mm'],('0.50 秒から分岐    /    橙の線はピン' if k==4 else '0.50 秒から分岐    /    図示用の半径 2.6 mm')
def panel(stills,k,j):
    assert 0<=j<=60
    label,title,l1,l2,a,b=SCENES[k]
    im=Image.new('RGB',(1280,720),PAPER)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1279,83),fill=INK)
    txt(d,32,39,'LIVS   R01',26,WHITE,True,mono=True)
    rule(d,236,18,236,64,TEAL,5)
    txt(d,269,39,title,32,WHITE,True)
    txt(d,1248,40,f'0{k+1} / 06     {label}',22,WHITE,True,align='rm')
    labels,note=caption(k,j)
    for i,(c,name,tag,color) in enumerate(zip([a,b],[l1,l2],labels,[TEAL,RED])):
        x=42+621*i
        imgpath=stills/c/f'{j+1:03d}.png'
        d.rectangle((x,105,x+575,618),fill=WHITE)
        with Image.open(imgpath) as shot:
            im.paste(shot.convert('RGB').resize((465,465),Image.Resampling.LANCZOS),(x+55,105))
        d.rectangle((x,105,x+6,618),fill=color)
        txt(d,x+22,593,name,22,INK,True,limit=218)
        txt(d,x+553,593,tag,21,color,True,align='rm',limit=311)
    txt(d,44,660,'F%02d   %5.3f s'%(j+1,j/30),21,INK,True,mono=True)
    txt(d,315,660,note,22,SUB)
    txt(d,1237,660,'0.5 倍速   /   連続 61 枚',21,SUB,align='rm')
    rule(d,44,697,1235,697,GRID,8)
    x=44+round(1191*j/60)
    if k>3:rule(d,342,683,342,710,GOLD,5)
    rule(d,44,697,x,697,TEAL,8)
    d.ellipse((x-7,690,x+7,704),fill=TEAL)
    return im

def main():
    stills,dest=map(P,sys.argv[1:])
    dest.mkdir(parents=True,exist_ok=True)
    film=dest/'motion.mp4'
    args=['ffmpeg','-hide_banner','-loglevel','error','-n','-f','rawvideo','-vcodec','rawvideo',
          '-pix_fmt','rgb24','-s','1280x720','-r','15','-i','pipe:0','-an','-c:v','libx264','-threads','2',
          '-preset','medium','-crf','16','-g','61','-pix_fmt','yuv420p','-movflags','+faststart',str(film)]
    with sp.Popen(args,stdin=sp.PIPE) as ff:
        for k,record in enumerate(SCENES):
            print(f'{k*61:03d}..{k*61+60:03d}   {k*61/15:7.3f} s    {record[0]}   {record[-2]}   {record[-1]}',flush=True)
            for j in range(61):ff.stdin.write(panel(stills,k,j).tobytes())
        ff.stdin.close()
    if ff.returncode:raise RuntimeError('video assembly failed')
    result=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
                    'stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,nb_frames,duration','-of','json',str(film)]))
    print(json.dumps(result))
    assert len(result['streams'])==1
    s=result['streams'][0]
    assert s['codec_type']=='video' and s['nb_frames']=='366' and float(s['duration'])==24.4
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(film),'-f','null','-'],check=True)
    print('decoded all frames',hashlib.sha256(film.read_bytes()).hexdigest())
if __name__=='__main__':main()
