"""Test the offline facial registration reader through its controls and compare exported readings."""
import argparse
import csv
import io
import json
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from reader import DV, rows, sha, load
from portraits import EDITIONS


def inspect(path,out):
    out.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as api:
        br=api.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        ctx=br.new_context(viewport=dict(width=1440,height=975),accept_downloads=True,offline=True)
        errors=[];remote=[]
        html=path.read_text()
        def opened(s=''):
            p=ctx.new_page()
            p.set_default_timeout(100000)
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('request',lambda r:remote.append(r.url[:100]) if r.url.startswith(('http:','https:')) else None)
            if s:p.evaluate("s=>location.hash=s",s)
            p.set_content(html,wait_until="load")
            p.wait_for_selector('html[data-ready=true]')
            return p
        page=opened()
        def image(file):
            page.screenshot(path=str(out/(file+'.png')),full_page=True)
        def sel(k,v):
            page.select_option('#'+k,v)
            page.wait_for_selector('html[data-ready=true]')
        def val(k):return page.locator('#'+k).input_value()
        def label(k):return page.locator('#'+k).text_content()
        def pixels():
            return page.evaluate("""() => {
              const w=ctx.canvas.width,h=ctx.canvas.height;
              const q=ctx.getImageData(0,0,w,h).data;
              let sum=0,n=0;
              for(let y=0;y<h;y+=5)for(let x=0;x<w;x+=5){
                const j=4*(y*w+x);
                if(q[j+3]===255){n++;sum+=q[j]+q[j+1]+q[j+2];}
              }
              return [sum,n];
            }""")
        assert val("who")=="M01" and val("rhs")==EDITIONS[-1]
        assert [label(k) for k in ['visible','guess','unknown']]==['32 / 32','3 / 3','4 点']
        assert pixels()[1]>1000
        image('male')
        sel("marks","all");page.click("#clean")
        assert val("marks")=="off"
        page.click("#clean");assert val("marks")=="all"
        sel("lhs",EDITIONS[-2])
        page.click("#focus")
        assert page.evaluate("mag>2")
        image('male-revisions')
        page.click("#board")
        page.keyboard.press("0")
        page.keyboard.press("+")
        assert page.evaluate("mag>1")
        sel("who","F01");sel("lhs","art")
        assert [label(k) for k in ['visible','guess','unknown']]==['24 / 24','6 / 7','8 点']
        sel("feature","cheek_outline_screen_right")
        assert '195' in label("comment") and '中' in label("status")
        sel('rhs','r07')
        assert '外' in label("status") and label("guess")=='4 / 7'
        sel('rhs',EDITIONS[-1])
        assert '中' in label("status")
        assert page.evaluate("C.getImageData(811,399,28,10).data.some((v,i)=>i%4===3 && v>0)")
        image('female')
        sel("feature","ear_rim_outer_screen_right")
        assert '同じ場所' in label('comment') and '外' in label('status')
        page.click('#next')
        assert val('feature')=='ear_lobe_screen_right' and '中' in label('status')
        page.click('#prev')
        assert val('feature')=='ear_rim_outer_screen_right'
        sel('feature','ear_root_left')
        assert page.locator('#focus').is_disabled() and page.locator('#values').is_hidden()
        assert '対応なし' in label('status')
        sel('feature','nose_wing_screen_left');sel('marks','one')
        sel('view','wipe');page.click('#focus')
        page.locator('#mix').focus()
        page.keyboard.press("Home")
        right=pixels()
        page.keyboard.press("End")
        left=pixels()
        assert left!=right
        page.keyboard.press("Home")
        for i in range(5):page.keyboard.press("PageUp")
        image('wipe')
        sel('view','fade');sel('marks','off')
        page.keyboard.press("Escape")
        page.locator('#mix').focus()
        page.keyboard.press("Home");original=pixels()
        page.keyboard.press("End");target=pixels()
        assert original!=target
        page.keyboard.press('PageDown')
        assert val('mix')=='90'
        page.click("#help")
        assert page.locator("dialog").is_visible()
        page.keyboard.press("Escape")
        sel("view","pair");sel("marks","one")
        page.set_viewport_size(dict(width=390,height=844))
        sel('width','.5')
        image('mobile')
        over=page.evaluate("document.documentElement.scrollWidth-innerWidth")
        assert over<=0
        deep=page.url.split('#',1)[1]
        ref=rows(DV/'views'/EDITIONS[-1]/'face-reading-widths.csv')
        exported=0;tests=0
        page.set_viewport_size(dict(width=1360,height=970))
        for pid in ('M01','F01'):
            sel('who',pid)
            for rev in EDITIONS:
                sel('rhs',rev)
                assert page.evaluate('cache[who()+$("rhs").value].width===1000')
                for width in ['0','.5','1']:
                    sel('width',width)
                    ok=sum(int(label(k).split()[0]) for k in ('visible','guess'))
                    q=next(r for r in ref if r['person']==pid and r['group']=='all' and r['revision']==rev
                           and float(r['render_uncertainty_fraction'])==float(width))
                    assert ok==int(q['within']),(pid,rev,width,ok)
                    tests+=1
            sel('width','.5')
            with page.expect_download() as req:page.click('#save')
            table=list(csv.DictReader(io.StringIO(req.value.path().read_text())))
            assert len(table)==41*len(EDITIONS)
            for rev in EDITIONS:
                root=DV/pid/rev
                reads=load(root/'render-points.json')
                values=rows(root/'comparison/face.csv')
                for q in [t for t in table if t['revision']==rev]:
                    assert q['person']==pid and q['render_sha256']==reads['render_sha256']
                    r=next(t for t in values if t['feature']==q['id'])
                    if q['observation'] in ['visible','estimate_visible','reference']:
                        assert [int(q['native_x']),int(q['native_y'])]==reads['pixels'][q['id']]
                        assert all(float(q[k])==float(r[f]) for k,f in [('source_u','source_x'),('source_v','source_y'),
                            ('source_width','source_read_px'),('read_width','render_read_px'),('read_u','render_u'),
                            ('read_v','render_v'),('du','du'),('dv','dv')])
                        if q['observation']!='reference':
                            assert q['saved_interval']==r['within_read_interval']
                            assert q['selected_interval']==str(max(abs(float(q[j])) for j in ('du','dv'))<=
                               float(q['source_width'])+float(q['read_width'])*.5+1e-6)
                    else:
                        assert not (q['source_u'] or q['read_v'] or q['saved_interval'])
                    exported+=1
        page.close()
        page=opened(deep)
        assert val("who")=="F01" and val("feature")=="nose_wing_screen_left" and val("width")==".5"
        assert not errors and not remote,(errors,remote)
        result=dict(browser=br.version,sha256=sha(path),bytes=path.stat().st_size,editions=len(EDITIONS),people=2,
            interval_checks=tests,csv_rows=exported,remote_requests=len(remote),js_errors=len(errors),
            delivery='Chromium, offline set_content from exact HTML. Direct file launch not tested.',
            mobile_overflow_px=over,restored=deep,checks=['linked zoom','wipe and opacity endpoints',
            'unobserved features','hidden ear vs visible lobe','fixed camera','facial reading intervals','export to CSV'])
        br.close()
        return result


if __name__=='__main__':
    parse=argparse.ArgumentParser()
    parse.add_argument('file',type=Path)
    parse.add_argument('screens',type=Path)
    arg=parse.parse_args()
    print(json.dumps(inspect(arg.file,arg.screens),ensure_ascii=False,indent=2))
