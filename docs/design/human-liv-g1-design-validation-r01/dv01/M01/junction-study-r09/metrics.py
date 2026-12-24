"""局所断面の傾き差と実レンダーの明度を再計算する。画像は読取専用。"""
import csv
from pathlib import Path
from argparse import ArgumentParser
import json
from hashlib import sha256

import numpy as np
from PIL import Image


def rows(path,header,content):
    with path.open('w',newline='',encoding='utf-8') as handle:
        table=csv.writer(handle,lineterminator='\n')
        table.writerow(header.split())
        for row in content:
            table.writerow([round(float(x),6) if isinstance(x,(float,np.floating)) else x for x in row])


def turn(y,steps,d):
    a=np.degrees(np.arctan2(y[steps:]-y[:-steps],d))
    return a[steps:]-a[:-steps]


def shoulders(root):
    cases={}
    for name in ('R07','R08','PD'):
        path=root/'diagnostics'/name/'axilla.csv'
        a=np.genfromtxt(path,names=True,dtype=None,delimiter=',',encoding='utf-8')
        for pose in ('rest','open'):
            for q in np.arange(11)/10.:
                hit=a[(a['pose']==pose)&(a['frac']==q)]
                assert np.array_equal(hit['cross_mm'],np.arange(-48,49))
                cases[name,pose,q]=(turn(hit['depth_mm'],6,6.),hit['pose_dy'][6:-6])
    for pose in ('rest','open'):
        for q in np.arange(11)/10.:
            for i,p in enumerate(range(-42,43)):
                yield [pose,q,p]+[a[i] for trial in ('R07','R08','PD') for a in cases[trial,pose,q]]


def profiles(base,root):
    cases={'R08':root/'R08','HF':base/'support-study-r08'/'inner'/'HF',
           'nose':root/'nose','chin':root/'chin','HI':root/'diagnostics'/'HI',
           'form':root/'form','R09':root/'R09'}
    for name,folder in cases.items():
        with np.load(folder/'face-cuts.npz') as data:
            for s in ('R','L'):
                for x in (0,6,9,12,16,19,23,29,36):
                    a=data[f'{s}_face{x}']
                    assert np.array_equal(a[:,0],np.arange(1570.,1740.1,.5))
                    depths=a[:,1]
                    for j,value in enumerate(turn(depths,6,3.),start=6):
                        z,y,p=a[j]
                        # 面が前後で切り替わる眼裂は角度として扱わない。
                        if (x>=16 and 1676<=z<=1702) or (x>=6 and 1633<=z<=1654):
                            continue
                        if z>1718. or not (z in (1576.,1584.,1585.,1594.,1603.,1642.,1649.,1657.,1678.,1683.5,1684.,1699.,1704.) or
                                x==12 and 1675.<=z<=1715. or x==16 and 1606.<=z<=1614.):
                            continue
                        yield name,s,x,z,y,int(p),depths[j]-depths[j-2],value


def luminance(path):
    d=json.loads((path.parent/'views.json').read_text())['views'][path.stem]
    assert sha256(path.read_bytes()).hexdigest()==d['sha256']
    with Image.open(path) as im:
        pixels=np.asarray(im.convert('L'))
    assert pixels.shape==(d['n'],d['n'])
    return pixels


def light(root):
    for design,path in (('R08',root/'R08'),('PD',root/'diagnostics'/'PD')):
        for view in ('open','reverseOpen','rest'):
            a=luminance(path/(view+'.png'))
            for x,y in ([(457,371)] if view=='rest' else [(405,350),(385,360)]):
                for r in (3,5,7):
                    values=[]
                    for t in (y,y+20):
                        u,v=[round((m+.5)*len(a)/768.-.5) for m in (x,t)]
                        values.append(int(np.median(a[v-r:v+r+1,u-r:u+r+1])))
                    yield [design,view,x,y,2*r+1,*values,values[1]-values[0]]


def border(root):
    for key in ('R08','form','value','both','lowerOnly'):
        a=luminance(root/key/'brow.png')
        for side in ('R','L'):
            for y in (249,256,266,275,284,293,302,306,310,314,318):
                band=np.median(a[y-2:y+3],axis=0)
                if side=='L':
                    band=band[::-1]
                for level in (95,116,140):
                    below=np.flatnonzero(band[168:264]<level)+168
                    rim=int(below[-1]) if below.size else None
                    yield key,side,y,level,rim,np.median(band[222:234]),np.median(band[234:243])


def nose(root):
    for key,path in (('R08',root/'diagnostics'/'R08'),('nose',root/'nose'),('R09',root/'R09')):
        a=luminance(path/'side.png')
        for y in range(326,357):
            for threshold in (118,128,138):
                samples=[int(np.flatnonzero(row>threshold)[-1]) for row in a[y-1:y+2]]
                yield key,y,threshold,samples[1],np.mean(samples)


def main():
    p=ArgumentParser()
    p.add_argument('prev8',type=Path)
    p.add_argument('study',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    out,study=args.out,args.study
    out.mkdir(parents=True,exist_ok=True)
    rows(out/'axilla-turn.csv','pose frac cross_mm R07_deg R07_dy R08_deg R08_dy PD_deg PD_dy',shoulders(study))
    rows(out/'front-depth.csv','design side abs_X Z Y mesh_face_id Y_diff_1mm turn_3mm_deg',profiles(args.prev8,study))
    rows(out/'axilla-light.csv','design camera x_768 y_768 box center below20 below_minus_center',light(study))
    rows(out/'eyebrow-light.csv','design side y_600 threshold inner_px_from_outer L222_233 L234_242',border(study))
    rows(out/'nose-edge.csv','design y_584 threshold last_x last_x_mean3',nose(study))


if __name__=='__main__':
    main()
