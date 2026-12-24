"""Bounded, auditable pages for DV01. All raster sources are real paintings, plots or studio cameras."""
from __future__ import annotations
import base64
import hashlib
import io
import json
from pathlib import Path
from functools import lru_cache
from html import escape
import sys

from PIL import Image

from plots import DV, load, rows

PUB = DV/'publication'
DES = DV.parents[1]
sys.path[:0] = [str(DV/'views'), str(DV/'shared')]
from details import render, longer_arm
from register import master
from facial import source as artwork
from checkpoint import face_crop
from identity import digest, ORIG
from optic import FULL_XY, SOURCE, HEIGHT


PEOPLE = ('M01', 'F01')
NAMES = dict(M01='成人男性', F01='成人女性')
LABELS = dict(front='正面', left='本人左', right='本人右', back='背面', top='上面', bottom='下面')
MIST = '#e8eae5'
INDEX = 'https://github.com/mereep11001zzz-sketch/livs'
ROOT = 'docs/design/human-liv-g1-design-validation-r01/dv01'
RAW = 'https://raw.githubusercontent.com/mereep11001zzz-sketch/livs'


def grid(items, columns, nr=1, gap=12, rr=None):
    c = f'repeat({columns},minmax(0,1fr))' if isinstance(columns, int) else columns
    rr = rr or f'repeat({nr},minmax(0,1fr))'
    return (f'<div class="grid" style="grid-template-columns:{c};grid-template-rows:{rr};gap:{gap}px">'
            + ''.join(items) + '</div>')


def v(*items, rr=None, gap=12):
    return grid(items,1,len(items),gap,rr)


def t(text, style=''):
    return f'<p class="{style}">{text}</p>'


def note(title, text, warn=False):
    return f'<div class="focus{" alert" if warn else ""}"><h4>{title}</h4><p class="small">{text}</p></div>'


def prose(*items, extra=''):
    return f'<article class="{extra}">'+''.join(items)+'</article>'


def table(head, data, style='', emphasis=()):
    data = list(data)
    assert all(len(r)==len(head) for r in data)
    result = [f'<table class="{style}"><thead><tr>']
    result.extend(f'<th>{key}</th>' for key in head)
    result.append('</tr></thead><tbody>')
    for i, row in enumerate(data):
        result.append('<tr class="highlight">' if i in emphasis else '<tr>')
        result.append(f'<th>{row[0]}</th>')
        result.extend(f'<td>{c}</td>' for c in row[1:])
        result.append('</tr>')
    return ''.join(result)+'</tbody></table>'


def figure(content, label, extra=''):
    return f'<figure>{content}<figcaption>{label}<small>{extra}</small></figcaption></figure>'


def rel(file):
    return file.relative_to(DES).as_posix()


def crop(im, box):
    if box is None:
        return im
    x0,y0,x1,y1 = box
    assert 0<=x0<x1<=1 and 0<=y0<y1<=1
    return im.crop((round(x0*im.width),round(y0*im.height),round(x1*im.width),round(y1*im.height)))


def encode(im, bg=MIST, maximum=1280, quality=94):
    im = im.convert('RGBA')
    if max(im.size) > maximum:
        im.thumbnail((maximum,maximum), Image.Resampling.LANCZOS)
    p = Image.new('RGB', im.size, bg)
    p.paste(im, mask=im.getchannel('A'))
    raw = io.BytesIO()
    p.save(raw,'JPEG',quality=quality,subsampling=0)
    return 'data:image/jpeg;base64,'+base64.b64encode(raw.getvalue()).decode('ascii')


def img(im, label, transparent=False, maximum=1280):
    color = '#fbfaf5' if transparent else MIST
    src = encode(im,color,maximum)
    return (f'<div class="img{" clear" if transparent else ""}">'
            f'<img src="{src}" alt="{escape(label,quote=True)}"></div>')


def link(url,title):
    return f'<a class="go" href="{escape(url,quote=True)}">{escape(title)}</a>'


def blob(url):
    return hashlib.sha1(b'blob '+str(len(url)).encode()+b'\0'+url).hexdigest()


@lru_cache(12)
def studio(pid,rev):
    root = DV/pid/rev
    meta = load(root/'readback.json')
    assert meta['revision']==rev and meta['person']==pid
    assert digest(root/'study.blend')==meta['blend_sha256']
    assert digest(root/'cameras.json')==meta['cameras_sha256']==digest(root.parent/('r01' if rev=='r01' else 'r02')/'cameras.json')
    return root,meta


class Atlas:
    def __init__(self,rev,commit):
        self.rev = rev
        self.n = int(rev[1:])
        self.commit = commit
        self.pages = []
        self.files = {}
        self.pending = {}
        self.web = f'{INDEX}/blob/{commit}/{ROOT}'
        self.raw = f'{RAW}/{commit}/{ROOT}'
        assert blob(SOURCE.read_bytes())=='c9d777bff939f41ff35353ca043510a573b4aaa0'

    def ref(self, path):
        return self.web+'/'+path

    def track(self,path,kind='render',expected=None):
        key = rel(path)
        if key not in self.files:
            self.files[key] = dict(type=kind,sha256=digest(path))
        if expected:
            assert self.files[key]['sha256']==expected,key
        self.pending[key] = 1

    def add(self,slug,group,title,side,content,caption,foot,cover=False):
        assert slug not in [p['id'] for p in self.pages]
        self.pages.append(dict(id=slug,group=group,title=title,side=side,content=content,
                               caption=caption,foot=foot,cover=cover,files=list(self.pending)))
        self.pending.clear()

    def toc(self):
        links = []
        for n,p in enumerate(self.pages,1):
            k = p['id']
            if k in self.index:
                title, sub = self.index[k]
                links.append(f'<a href="#{k}"><span>{title}　<small>{sub}</small></span>'
                             f'<span class="num">{n:02d}</span></a>')
        assert len(links)==len(self.index)
        return '<div class="contents">'+''.join(links)+'</div>'

    def header(self,p,i):
        group = p['group']
        return (f'<header><a href="#toc">LIVS　/　G1　　＋　　DV01　　{self.rev.upper()}</a>'
                f'<span>{group}</span></header>')

    def html(self):
        style = (PUB/'atlas.css').read_text(encoding='utf-8')
        body = []
        for i,p in enumerate(self.pages,1):
            nav = self.header(p,i)
            foot = (f'<footer><span>{p["foot"]}</span>'
                    f'<a class="page" href="#toc">{i:02d}　/　{len(self.pages):02d}</a></footer>')
            content = p['content'].replace('<!-- NAV -->',self.toc()) if p['id']=='toc' else p['content']
            if p['cover']:
                inner = f'{nav}<div class="content">{content}</div>{foot}'
            else:
                inner = (f'{nav}<div class="heading"><h2>{p["title"]}</h2><small>{p["side"]}</small></div>'
                         f'<div class="content">{content}</div><div class="caption">{p["caption"]}</div>{foot}')
            body.append(f'<section id="{p["id"]}" class="{"cover" if p["cover"] else ""}">{inner}</section>')
        return ('<!doctype html><html lang="ja"><head><meta charset="utf-8">'
                f'<title>LIVS　ヒトリヴ G1 ｜ 設計検証資料　DV01 第{self.n}稿</title>'
                f'<style>{style}</style></head><body><main>'+''.join(body)+'</main></body></html>')

    def proof(self):
        return dict(revision=self.rev,commit=self.commit,
                    pages=[{k:p[k] for k in ('id','group','title','files')} for p in self.pages],
                    figures=self.files)

    def shot(self,pid,key,frame=1,mode='main',rev=None,box=None):
        rev = rev or self.rev
        root,meta = studio(pid,rev)
        prefix = f'{frame}-{key}'
        if mode in ('main','bottom','arm'):
            path = root/('underside' if mode=='bottom' else 'renders')/(prefix+'.png')
            if mode=='arm':
                assert frame==2
                im = longer_arm(pid,rev,key)
                if (root/'arms'/path.name).is_file():
                    path = root/'arms'/path.name
            else:
                im = render(pid,rev,key,frame,aux=mode=='bottom')
            if key in ('head_high','head_low'):
                self.track(root/'window'/(key+'.png'),'window')
            if (root/'window/clip.json').exists():
                cl = load(root/'window/clip.json')
                if cl['clips'].get(prefix,{}).get('loops'):
                    self.track(root/'window/clip.npz','near-plane',cl['npz_sha256'])
            self.track(path,mode)
        elif mode in ('normal','bend'):
            path = root/'relief'/'field'/f'{prefix}-{mode}.png'
            info = load(path.parent/'fields.json')
            assert info['study_sha256']==meta['blend_sha256']
            self.track(path,mode,info['images'][prefix][path.name])
            im = Image.open(path)
        else:
            assert mode in ('saved','mirror','clothed')
            tag = prefix if frame==2 else key
            path = root/'relief'/mode/(tag+'.png')
            info = load(path.parent/'uniform.json')
            assert info['study_sha256']==meta['blend_sha256']
            assert info['views'][tag]['frame']==frame
            self.track(path,mode,info['views'][tag]['sha256'])
            im = Image.open(path)
        return crop(im,box)

    def panel(self,pid,key,label,extra='',**kw):
        im = self.shot(pid,key,**kw)
        return figure(img(im,pid+' '+label),label,extra)

    def face(self,pid,rev=None,box=None):
        if rev=='art':
            self.track(DES/'human-liv-baseline-r03'/f'approved-{pid}-face-crop.png','art')
            im = artwork(pid)
        else:
            root,meta = studio(pid,rev or self.rev)
            path = root/'renders/1-art_head.png'
            self.track(path,'main',load(root/'render-points.json')['render_sha256'])
            im = face_crop(path,pid)
        if box:
            wh = load(DV/'inputs.json')['checks']['people'][pid]['wh']
            return crop(im,[k/wh[i%2] for i,k in enumerate(box)])
        return im

    def body(self,pid,rev=None):
        left, right, _ = ORIG[pid]
        if rev=='art':
            self.track(SOURCE,'art')
            return Image.open(SOURCE).crop((left,0,right,1024))
        im = self.shot(pid,'art_body',rev=rev)
        off = FULL_XY[pid][0]-511.5
        s = im.width/1024
        return im.crop((round((left-off)*s),0,round((right-off)*s),im.height))

    def figure_file(self,path,title):
        self.track(path,'comparison')
        return img(Image.open(path),title,True,2600)
