"""Vector figures made from measured DV01 loops and first-intersection tables."""
import csv
import json
from functools import lru_cache
from html import escape
from pathlib import Path

import numpy as np

DV = Path(__file__).resolve().parents[1]
INK, SUB, TEAL, HOT, NAVY, CELL = '#172b2b', '#526665', '#006762', '#b34722', '#1d5686', '#d2ddd9'


def rows(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


class Plot:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.items = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']

    def label(self, x, y, t, color=INK, size=16, anchor='start', bold=False):
        weight = 700 if bold else 400
        self.items.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(t))}</text>')

    def line(self, x0, y0, x1, y1, color=CELL, thick=1, dash=''):
        self.items.append(f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" fill="none" '
                          f'stroke="{color}" stroke-width="{thick}" stroke-dasharray="{dash}"/>')

    def point(self, x, y, r, color=TEAL, edge='none'):
        self.items.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" '
                          f'fill="{color}" stroke="{edge}" stroke-width="1.4"/>')

    def curve(self, xy, color=TEAL, thick=2.1, dash='', closed=False, fill='none'):
        assert np.isfinite(xy).all()
        d = 'M'+' '.join(f'{x:.2f},{y:.2f}' for x, y in xy)+('Z' if closed else '')
        self.items.append(f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{thick}"'
                          f' stroke-dasharray="{dash}" stroke-linejoin="round" stroke-linecap="round"/>')

    def finish(self):
        return '<div class="img clear">'+''.join(self.items)+'</svg></div>'


def graph(pid, revs):
    """Displacement is anatomical Y, not a grayscale difference. Eyes include pupil/iris."""
    male = pid == 'M01'
    g = Plot(790, 340)
    title = '鼻根の奥行き差　中央から左右へ 12 px の平均  /  mm' if male else '見えている眼球の縦幅　両眼平均  /  px'
    g.label(12, 24, title, TEAL, 18, bold=True)
    border = (134, 174) if male else (-20, 26)
    h = 18 if male else 22
    series = []
    for rev in revs:
        source = DV/pid/rev/'visibility'
        if male:
            d = rows(source/'bridge-lines.csv')
            x = np.array([int(q['v_px']) for q in d])
            y = np.array([np.mean([float(q['mid_minus_screen_'+s+'_12px_mm']) for s in ['left','right']]) for q in d])
        else:
            d = rows(source/'eye-aperture.csv')
            sides = [[(float(q['outward_from_reference_pupil_px']),float(q['visible_height_px']))
                      for q in d if q['side'] == sd] for sd in ['R', 'L']]
            t = np.array(sides)
            assert np.array_equal(t[0,:,0], t[1,:,0])
            x, y = t[0,:,0], t[:,:,1].mean(axis=0)
        take = (x >= border[0]) & (x <= border[1])
        series.append((rev, x[take], y[take]))
    floor = min(0, 2*int(np.floor(min(v.min() for _,_,v in series)/2)))
    h = max(h, 2*int(np.ceil(max(v.max() for _,_,v in series)/2)))
    def xx(val):
        return 54+(val-border[0])/(border[1]-border[0])*700
    def yy(val):
        return 272-(val-floor)/(h-floor)*200
    for k in range(floor, h+1, 4):
        g.label(39, yy(k)+5, str(k), SUB, 15, 'end')
        g.line(54, yy(k), 754, yy(k), SUB if k == 0 else CELL)
    for k in ([134,144,154,164,174] if male else [-20,-10,0,10,20]):
        g.label(xx(k), 295, str(k), SUB, 15,'middle')
        g.line(xx(k), 72, xx(k), 272)
    mark = 157 if male else 20
    g.line(xx(mark), 67, xx(mark), 272, HOT, 1.25, '3 4')
    for i,(rev, x, y) in enumerate(series):
        c = (NAVY, HOT, TEAL)[i]
        dash = ('3 4', '7 4', '')[i]
        width = 2.8 if i == 2 else 2.1
        g.curve(np.column_stack([xx(x), yy(y)]), c, width, dash)
        v, = y[x == mark]
        g.point(xx(mark), yy(v), 3.4, c, '#ffffff')
        g.line(24+252*i,48,62+252*i,48,c,width,dash)
        g.label(72+252*i, 54, f'第{int(rev[1:])}稿　{mark} px で {v:.2f}', c, 16)
    g.label(403,327,'原画上の高さ v　上から下へ  /  px' if male else
            '瞳からの横位置　目頭側（−） → 目尻側（＋）  /  px',SUB,16,'middle')
    return g.finish()


@lru_cache(12)
def curves(pid, rev, frame=1):
    base = DV/pid/rev/'measure'/f'sections-{frame}'
    planes = load(base.with_suffix('.json'))
    d = load(base.parent/'dimensions.json')
    assert d['frames'][str(frame)]['body_sha256'] == planes['body_geometry_sha256']
    with np.load(base.with_suffix('.npz'), allow_pickle=False) as b:
        return {p['id']:(p,[b[f"{p['id']}__{j}"].astype(float) for j in range(p['loops'])])
                for p in planes['planes']}


def cut(pid, rev, key, title, *, frame=1, rect=None, eye=False, chord=False, compare=None,
        points=False, span=20, w=418, h=289, selected=False, subtitle=None, grid=20, levels=()):
    """No arbitrary axis scaling. rect = explicit (u0,v0,u1,v1) in plane coordinates."""
    p, lines = curves(pid, rev, frame)[key]
    item = p['selected']
    g = Plot(w, h)
    g.label(10,24, title, INK,18,bold=True)
    g.label(w-9,24,key,TEAL,16,'end',True)
    g.line(8,34,w-8,34)
    box = np.vstack(lines if not selected else [lines[item]])
    xmin, ymin, xmax, ymax = rect or (*box.min(axis=0), *box.max(axis=0))
    pu = (xmin+xmax)*.5
    pv = (ymin+ymax)*.5
    area_h = h-85
    factor = min((w-44)/(xmax-xmin), (area_h-12)/(ymax-ymin))
    # The foot study defines local +V toward the floor. Draw world up on
    # the measured height plates. All coordinates in the ledger stay in UV.
    if levels:
        assert key.startswith('FT') and key.endswith('_R') and frame==1
        assert np.allclose(p['v'],[0,0,-1]) and abs(p['u'][2])<1.e-5
    def transform(a):
        return (np.array(a)-[pu,pv])*[factor,factor if levels else -factor]+[w/2,43+area_h/2]
    def coords(x,y):
        return transform([x,y])
    clip = f'dv-{pid}-{rev}-{frame}-{key}-{w}-{h}-{title.encode().hex()}'
    g.items.append(f'<defs><clipPath id="{clip}"><rect x="7" y="39" width="{w-14}" height="{area_h+7}"/></clipPath></defs>')
    g.items.append(f'<g clip-path="url(#{clip})">')
    for i in (0,1):
        half = (w,area_h+30)[i]/(2*factor)
        cent = (pu,pv)[i]
        for q in np.arange(np.floor((cent-half)/grid),np.ceil((cent+half)/grid)+1)*grid:
            x,y = coords(q,q)
            xy = [x,39,x,47+area_h] if not i else [7,y,w-7,y]
            g.line(*xy, '#bacac4' if q == 0 else '#dee7e1', 1.25 if q==0 else .75)
    if compare:
        pp, old = curves(pid, compare, frame)[key]
        assert np.allclose(pp['u'], p['u']) and np.allclose(pp['v'],p['v'])
        assert np.allclose(pp['center'], p['center'], rtol=0, atol=.002)
        for q in old:
            g.curve(transform(q), HOT, 2.1, '5 3', True)
    for j,q in enumerate(lines):
        g.curve(transform(q), TEAL if item is None or j==item else SUB, 1.85,'',True)
    if levels:
        floor_v=-p['center'][2]/p['v'][2]
        floor=coords(0.,floor_v)[1]
        g.line(7,floor,w-7,floor,SUB,1.4,'4 3')
        g.label(12,floor-5,'床',SUB,14)
        for row in levels:
            assert row['plane']==key and row['frame']==str(frame)
            v=float(row['axis_v'])
            assert abs(p['center'][2]+v*p['v'][2]-float(row['z_mm']))<.0002
            ranges=json.loads(row['intervals_u_mm'])
            assert len(ranges)==int(row['pieces'])
            assert abs(sum(b-a for a,b in ranges)-float(row['material_u_mm'] or 0.))<.0006
            for a,b in ranges:
                assert xmin<a<b<xmax and ymin<v<ymax
                g.line(*coords(a,v),*coords(b,v),HOT,2.2)
    if eye:
        assert frame == 1 and key == 'S_eye_R'
        root = DV/pid/rev/'internal'
        info = next(r for r in rows(root/'eye-sections.csv') if r['id']=='R_pupil')
        assert info['plane_uv']=='YZ' and abs(p['center'][0]-float(info['mm'])) < .002
        with np.load(root/'eye-sections.npz') as b:
            for j in range(int(info['loops'])):
                g.curve(transform(b['R_pupil__'+str(j)]), NAVY, 1.6, '', True)
    if chord:
        d = next(r for r in rows(DV/pid/rev/'measure/local/anchor-chords.csv') if r['plane']==key and int(r['frame'])==frame)
        a, b = coords(float(d['u_neg_mm']),0), coords(float(d['u_pos_mm']),0)
        g.line(*a, *b, HOT, 2.3)
        for pt in (a,b):g.point(*pt,3.5,HOT)
        g.point(*coords(0,0),2.8,INK,'#fff')
    if points:
        assert frame == 1
        for row in rows(DV/pid/rev/'internal/sections/crossings.csv'):
            if row['plane'] != key: continue
            pos = coords(float(row['u_mm']), float(row['v_mm']))
            g.point(*pos, 3.3, HOT if row['layer']=='axis' else NAVY,'white')
    g.items.append('</g>')
    y = h-20
    x = 11
    ax = x+span*factor
    assert ax<w*.39,(key,ax,span)
    g.line(x,y,ax,y,INK,1.8)
    g.line(x,y-4,x,y+4,INK,1.8)
    g.line(ax,y-4,ax,y+4,INK,1.8)
    g.label(ax+7, y+5,f'{span} mm',INK,14)
    if subtitle is None:
        if chord:
            subtitle = '弦 '+f"{float(d['u_chord_mm']):.1f} mm"
        elif item is not None:
            u,v = np.ptp(lines[item], axis=0)
            subtitle = f'{u:.1f} × {v:.1f} mm'
        else:
            subtitle = '局所表示' if rect else '全周'
    g.label(w-10,y+5,subtitle,SUB,15,'end')
    return g.finish()


def draw_axis(pid, rev):
    """Coronal projection of proposed paths over the front camera in millimetres."""
    root = DV/pid/rev
    p = load(root/'cameras.json')['body_front']
    assert p['projection']=='ORTHO' and p['uvw'][:2] == [[-1,0,0],[0,0,1]]
    distances = rows(root/'internal/joint-clearance.csv')
    coords = {r['key']:np.array([float(r[k]) for k in ['x_mm','y_mm','z_mm']]) for r in distances}
    # The crop displayed in body.py is [348,1060) of the native 1408 pixels.
    # SVG uses edge coordinates, hence n/2 rather than the pixel-centre (n-1)/2.
    assert p['n']==1408 and p['width_mm']==2080 and p['center_mm']==[0,0,900]
    assert p['shift']==[0,0]
    g = Plot(712,1408)
    def project(k):
        x, _, z = coords[k]
        return 356-x*1408/2080,704+(900-z)*1408/2080
    for side in ['R','L']:
        def ss(name):
            return name+'.'+side
        for keys in [['skull','neck','thorax','lumbar','pelvis'],
                     ['neck',*map(ss,['shoulder','elbow','wrist','palm'])],
                     ['pelvis',*map(ss,['hip','knee','ankle','toe'])]]:
            if keys[0]=='skull' and side=='L':continue
            for k,l in zip(keys,keys[1:]):
                g.line(*project(k),*project(l),TEAL,4.2)
            for k in keys:g.point(*project(k),8.5,HOT,'white')
    return g.finish()
