"""Compose and test an offline PDF from real DV01 camera frames and section data."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys

import fitz
from playwright.sync_api import sync_playwright
from layout import Atlas, PEOPLE, DV, INDEX, ROOT, digest
from plates import front, faces
from body import bodies


def compose(rev, commit, draft, plates_only):
    assert re.fullmatch(r'[0-9a-f]{40}',commit)
    assert re.fullmatch(r'r[0-9]{2}',rev)
    b = Atlas(rev, commit)
    front(b)
    if b.n==9:
        from revision9 import first_look, body_changes, anatomy
        first_look(b)
    for pid in PEOPLE:
        faces(b,pid,draft)
    for pid in PEOPLE:
        bodies(b,pid,draft)
        if b.n==9:
            body_changes(b,pid)
    if plates_only:
        assert draft
        b.index = {k:v for k,v in b.index.items() if any(k==p['id'] for p in b.pages)}
    else:
        from chapters import references, measurements, verdict
        references(b)
        measurements(b)
        if b.n==9:
            anatomy(b)
        verdict(b)
    assert not b.pending
    return b


# Rectangles are in the same CSS print grid as the PDF. Convert CSS pixels to points below.
MEASURE = """() => {
 const bad=[],links=[],panels=[];
 const pages=[...document.querySelectorAll('main > section')];
 function overflow(id,n,msg){
   bad.push([id,n.tagName,n.className?.baseVal||n.className||'',msg,(n.innerText||'').slice(0,34)])
 }
 for (const [i,s] of pages.entries()){
   const id=s.id,b=s.getBoundingClientRect();
   if(Math.abs(b.y-i*900)>.5 || b.width!=1440 || b.height!=900) overflow(id,s,"page");
   for(const n of s.querySelectorAll('img')) {
     if(!n.complete || !n.naturalWidth) overflow(id,n,'decode');
   }
   for(const n of s.querySelectorAll('.content,.grid,.portraits,article,.focus,.heading,.caption,header,footer,figcaption,.contents-list')){
     if(n.scrollHeight>n.clientHeight+2||n.scrollWidth>n.clientWidth+2)
       overflow(id,n,[n.scrollHeight-n.clientHeight,n.scrollWidth-n.clientWidth]);
     let children=[...n.children];
     for(const c of children){
       const a=c.getBoundingClientRect(),d=n.getBoundingClientRect();
       if(a.top<d.top-2||a.bottom>d.bottom+2||a.left<d.left-2||a.right>d.right+2)
         overflow(id,c,'outside '+n.className);
     }
   }
   for(const n of s.querySelectorAll('.img')) {
     const a=n.getBoundingClientRect();
     if(a.width<65 || a.height<65) overflow(id,n,[a.width,a.height]);
     panels.push([id,Math.round(a.width),Math.round(a.height)]);
   }
   for(const n of s.querySelectorAll('a[href]')) {
     for (const a of n.getClientRects()) {
       links.push({pid:i,ref:n.getAttribute('href'),
        area:[a.left-b.left,a.top-b.top,a.right-b.left,a.bottom-b.top]});
     }
   }
 }
 return {bad,links,panels,images:document.images.length,plots:document.querySelectorAll('svg').length};
}"""


def print_pages(book,strict):
    html=book.html()
    print('Composition',len(book.pages),len(html),'characters',flush=True)
    with sync_playwright() as api:
        browser=api.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        ctx=browser.new_context(viewport={'width':1440,'height':900},locale='ja-JP',offline=True)
        ctx.set_default_timeout(240000)
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.emulate_media(media='print')
        page.set_content(html,wait_until='load')
        page.evaluate('document.fonts.ready')
        page.evaluate("Promise.all([...document.images].map(im=>im.decode()))")
        result=page.evaluate(MEASURE)
        assert not errors,errors
        issues=result['bad']
        if issues:
            for e in issues:
                print('Layout',e,flush=True)
        if strict:
            assert not issues
        pdf=page.pdf(print_background=True,prefer_css_page_size=True,tagged=True)
        result['chromium']=browser.version
        browser.close()
    print('Print',len(pdf),'bytes',result['images'],'images',result['plots'],'plots',flush=True)
    return pdf,result


def wire(raw,stats,book,out):
    indices={p['id']:i for i,p in enumerate(book.pages)}
    with fitz.open(stream=raw,filetype='pdf') as pdf:
        assert len(pdf)==len(indices),(len(pdf),len(indices))
        for i,p in enumerate(pdf):
            assert abs(p.rect.width-1080)<1 and abs(p.rect.height-675)<1,(i,p.rect)
            for old in list(p.get_links()):
                p.delete_link(old)
        for entry in stats['links']:
            p=pdf[entry['pid']]
            xy=fitz.Rect(*(k*0.75 for k in entry['area']))
            assert p.rect.contains(xy) and not xy.is_empty
            ref=entry['ref']
            if ref.startswith('#'):
                setting=dict(kind=fitz.LINK_GOTO,page=indices[ref[1:]],to=fitz.Point(0,0),zoom=0)
            else:
                assert ref.startswith((INDEX+'/',book.raw+'/')),ref
                setting=dict(kind=fitz.LINK_URI,uri=ref)
            p.insert_link({'from':xy,**setting})
        pdf.set_toc([[1,q['title'],i+1] for i,q in enumerate(book.pages)])
        pdf.set_metadata({
            'title':f'ヒトリヴ G1　立体と断面　DV01 第{book.n}稿',
            'author':'LIVS',
            'subject':'成人二人の独立した設計検証原本と計測資料。外観未合格。',
            'keywords':f'M01 F01 {book.commit}',
            'creator':'DV01 / publication/atlas.py',
            'producer':'Chromium + PyMuPDF'
        })
        pdf.save(out,garbage=3,deflate=True,use_objstms=1)


def simple(s):
    return re.sub(r'\s+','',s)


def verify(path,book,stats,check_data=True):
    expected={q['id']:i for i,q in enumerate(book.pages)}
    ninternal=nweb=0
    external=set()
    with fitz.open(path) as pdf:
        assert len(pdf.get_toc())==len(expected)==len(pdf)
        for i,p in enumerate(pdf):
            text=simple(p.get_text())
            name=book.pages[i]['title']
            assert len(text)>45 and simple(name) in text,(i+1,name,text[:85])
            assert '\ufffd' not in text and '\u25a1' not in text,i+1
            targets=[l for l in stats['links'] if l['pid']==i]
            actual=p.get_links()
            assert len(actual)==len(targets),(i,len(actual),len(targets))
            for a,t in zip(actual,targets):
                dest=t['ref']
                if dest.startswith('#'):
                    assert a['kind']==fitz.LINK_GOTO and a['page']==expected[dest[1:]],(i,dest,a)
                    ninternal+=1
                else:
                    assert a['kind']==fitz.LINK_URI and a['uri']==dest
                    external.add(dest)
                    nweb+=1
            pix=p.get_pixmap(matrix=fitz.Matrix(.32,.32),colorspace=fitz.csGRAY,alpha=False)
            assert min(pix.samples)<112 and max(pix.samples)>234,i
        for x in {im[0] for p in pdf for im in p.get_images()}:
            assert pdf.extract_image(x)['width']>0
    if check_data:
        files=[str(Path('docs/design')/key) for key in book.files]
        paths=[DV.parents[3]/f for f in files]
        shas=subprocess.check_output(['git','-C',DV,'hash-object','--stdin-paths'],
                                     input=''.join(str(p)+'\n' for p in paths),text=True).splitlines()
        entries=subprocess.check_output(['git','-C',DV.parents[3],'ls-tree','-r','-z',book.commit,'--',*files])
        lookup={e.split(b'\t',1)[1].decode():e.split(b'\t',1)[0].split()[-1].decode()
                for e in entries.split(b'\x00') if e}
        for f,s in zip(files,shas,strict=True):
            assert lookup.get(f)==s,(f,s,lookup.get(f))
        for link in sorted(external):
            folder=INDEX+'/tree/'+book.commit+'/'+ROOT
            if link==folder:
                kind,rel='tree',ROOT
            else:
                prefix=next((p+'/' for p in (book.raw,book.web) if link.startswith(p+'/')),None)
                assert prefix and '..' not in link and '#' not in link,link
                kind,rel='blob',ROOT+'/'+link[len(prefix):]
            actual=subprocess.check_output(['git','-C',DV.parents[3],'cat-file','-t',book.commit+':'+rel],text=True).strip()
            assert kind==actual,(link,kind,actual)
    return dict(sha256=digest(path),bytes=path.stat().st_size,pages=len(expected),toc=len(expected),
                pinned_git_targets=len(external) if check_data else 0,
                internal_links=ninternal,pinned_links=nweb,layout=stats['bad'],panels=len(stats['panels']),
                images=stats['images'],plots=stats['plots'],chromium=stats['chromium'],
                pymupdf=fitz.VersionBind,pinned_sources=len(book.files) if check_data else 0)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('--rev',required=True)
    cli.add_argument('--commit',required=True)
    cli.add_argument('--draft',action='store_true',help='Internal print test. Omit alternate lights and relax layout and source checks.')
    cli.add_argument('--plates-only',action='store_true',help='Internal incomplete print test.')
    args=cli.parse_args()
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    dest=out/'review.pdf'
    book=compose(args.rev,args.commit,args.draft,args.plates_only)
    raw,stats=print_pages(book,not args.draft)
    wire(raw,stats,book,dest)
    results=verify(dest,book,stats,not args.draft)
    doc=book.proof()
    doc['verification']=results
    doc['draft']=args.draft
    (out/'sources.json').write_text(json.dumps(doc,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(results,flush=True)


if __name__=='__main__':
    main()
