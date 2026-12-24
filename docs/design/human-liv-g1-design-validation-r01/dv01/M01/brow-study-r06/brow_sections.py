"""同じ正投影断面で高さ、前後差、広がり、接線を比較する。"""
from pathlib import Path
import csv,json,sys
import numpy as np

def read(folder):
    with np.load(folder/'planes.npz',allow_pickle=False) as p:
        return p['x'],p['z'],p['y']


def measure(d):
    x,z,y=d
    xi=x==0.
    sel=(z>=1688.)&(z<=1699.)
    mid=(z>=1700.)&(z<=1712.)
    center=y[:,xi].ravel()
    def turn(col):
        k=(z>=1688.)&(z<=1718.)&(np.mod(z,1.)==0.)
        slope=np.arctan(np.diff(col[k]))
        return np.max(abs(np.diff(np.degrees(slope))))
    peak=lambda y: np.flatnonzero(mid)[np.argmax(y[mid])]
    pit=lambda y: np.flatnonzero(sel)[np.argmin(y[sel])]
    profile=np.nanmax(y,axis=1)
    result={}
    for title,col in [('mid',center),('front_envelope',profile)]:
        imax=peak(col)
        imin=pit(col)
        result[title]={'peakZ':z[imax],'peakY':col[imax],'rootZ':z[imin],
                       'rootY':col[imin],'rise_mm':col[imax]-col[imin],
                       'max_angle_turn_1mm_deg':turn(col)}
    # 縦断面の曲率と、真横から見た外周の曲率は混同しない。
    # 最前の投影線について半径2 mm 内の高さ9点に二次式を当て、符号を追う。
    samples={}
    for h in np.arange(1697.,1707.1,.5):
        k=abs(z-h)<=2.
        a,b,c=np.polyfit(z[k]-h,profile[k],2)
        curvature=2.*a/(1.+b*b)**1.5
        i=np.flatnonzero(z==h)[0]
        slope=(profile[i+1]-profile[i-1])/(z[i+1]-z[i-1])
        samples['outlineZ'+str(h)]={'tangent_deg':np.degrees(np.arctan(slope)),
                       'curvature_per_mm':curvature,
                       'sample_Y_mm':profile[i],'sample_X_mm':x[np.nanargmax(y[i])]}
    result.update(samples)
    band=[samples['outlineZ'+str(h)] for h in np.arange(1699.,1705.1,.5)]
    angles=np.array([v['tangent_deg'] for v in band])
    result['profile_1699_1705']={'rebound_deg':max(angles-np.minimum.accumulate(angles)),
                                'curvature_max_per_mm':max(v['curvature_per_mm'] for v in band),
                                'curvature_min_per_mm':min(v['curvature_per_mm'] for v in band)}
    for pt in (0.,6.,8.,10.,14.,16.):
        line=y[:,x==pt].ravel()
        k=(z>=1695.)&(z<=1705.)
        slopes=np.degrees(np.arctan(np.diff(line[k])/.5))
        j=np.argmax(slopes)
        result['X'+str(pt)]={'Z_of_steep_ascent':z[k][j]+.25,'angle_deg':slopes[j]}
    for level in (1692.,1694.,1696.,1698.,1701.,1704.,1708.,1713.):
        k=z==level
        p=y[k].ravel()
        valley=(x>=4.)&(x<=10.)
        imin=np.flatnonzero(valley)[p[valley].argmin()]
        result['Z'+str(level)]={'sideX':x[imin],'center_to_side_mm':p[xi][0]-p[imin],
                               'center_to_14_mm':p[xi][0]-p[x==14.][0],
                               'brow14_to_side_mm':p[x==14.][0]-p[imin]}
    return {name:{k:round(float(v),5) for k,v in row.items()} for name,row in result.items()}


def save_plot(root,curves):
    colors=['#5f6c7d','#c46526','#006b78','#713999','#007948']
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="756" viewBox="0 0 1120 756">',
         '<rect width="1120" height="756" fill="#fff"/>',
         '<g font-family="Noto Sans CJK JP, sans-serif" fill="#22323e">',
         '<text x="32" y="43" font-size="24" font-weight="bold">M01　眉頭・鼻根・内眼窩の連続面</text>',
         '<text x="32" y="73" font-size="15">表面の最前方 Y を 0.5 mm 刻みで採取。前方が上。横断の +X は本人の右。全図の横軸と縦軸は等倍。</text>']
    for i,k in enumerate(curves):
        col=colors[i]
        svg+=['<line x1="%d" x2="%d" y1="35" y2="35" stroke="%s" stroke-width="3"/>'%(650+i*90,682+i*90,col),
              '<text x="%d" y="40" font-size="16">%s</text>'%(688+i*90,k)]
    for j,(name,a,b) in enumerate((('正中縦断　X = 0 mm','x',0.),('本人右の縦断　X = 14 mm','x',14.),
                                   ('鼻根横断　Z = 1698 mm','z',1698.),('眉頭横断　Z = 1704 mm','z',1704.))):
        x0=66+(j%2)*547
        y0=141+(j//2)*305
        left=1680 if a=='x' else -24
        right=left+48
        xx=lambda t: x0+(t-left)*9.9
        yy=lambda t:y0+(158.-t)*9.9
        svg.append('<text x="%d" y="%d" font-size="17" font-weight="bold">%s</text>'%(x0,y0-17,name))
        for v in (136,140,144,148,152,156):
            svg+=['<path d="M%.2f %.2f H%.2f" stroke="#d8e0e4" stroke-width="1"/>'%(xx(left),yy(v),xx(right)),
                  '<text x="%d" y="%.2f" font-size="13" text-anchor="end">%d</text>'%(x0-9,yy(v)+4,v)]
        for u in range(left,right+1,8):
            svg+=['<path d="M%.2f %.2f V%.2f" stroke="#e1e6e9" stroke-width="1"/>'%(xx(u),yy(158),yy(135)),
                  '<text x="%.2f" y="%.2f" font-size="13" text-anchor="middle">%d</text>'%(xx(u),yy(133.8),u)]
        svg.append('<text x="%.2f" y="%.2f" font-size="12" text-anchor="end">%s (mm)</text>'%(xx(right),yy(131.8),'Z' if a=='x' else 'X'))
        for i,(title,(x,z,y)) in enumerate(curves.items()):
            u,v=(z,y[:,x==b].ravel()) if a=='x' else (x,y[z==b].ravel())
            ok=(u>=left)&(u<=right)&(v>=135.)
            pts=' '.join('%.3f,%.3f'%(xx(t),yy(h)) for t,h in zip(u[ok],v[ok]))
            svg.append('<polyline points="%s" stroke="%s" stroke-width="2.25" stroke-linejoin="round" fill="none"/>'%(pts,colors[i]))
    svg.append('<text x="32" y="736" font-size="14">画像の塗りや影から深さは測れない。各曲線は同じ R05 から試した局所編集と、そのままの比較原本の実断面。</text></g></svg>')
    (root/'planes.svg').write_text('\n'.join(svg)+'\n')


def main(folder,*versions):
    root=Path(folder)
    planes={name:read(root/name) for name in versions}
    result={name:measure(p) for name,p in planes.items()}
    (root/'section-metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with (root/'sections.csv').open('w',newline='') as f:
        wri=csv.writer(f,lineterminator='\n')
        wri.writerow(('design','cut','X_mm','Y_mm','Z_mm'))
        for name,(x,z,y) in planes.items():
            for i,zz in enumerate(z):
                for j,xx in enumerate(x):
                    if not np.isfinite(y[i,j]):
                        continue
                    cut='XZ_grid'
                    if abs(xx) in (0.,6.,8.,10.,12.,14.,16.):
                        cut='constant_X'
                    elif zz in (1692.,1694.,1696.,1698.,1700.,1702.,1704.,1708.,1713.):
                        cut='constant_Z'
                    else:
                        continue
                    wri.writerow((name,cut,xx,round(y[i,j],5),zz))
    save_plot(root,planes)
    for name,row in result.items():
        print(name,row['mid'],row['front_envelope'],row['Z1704.0'])


if __name__=='__main__':
    main(*sys.argv[1:])
