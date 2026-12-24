"""Offline acceptance test, through a real browser at desktop and handset widths."""
import argparse
import csv
import csv
import io
import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(f, cache):
    cache.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=shutil.which('chromium'), headless=True)
        ctx = browser.new_context(viewport={"width": 1360, "height": 940}, accept_downloads=True, offline=True)
        ctx.set_default_timeout(150000)
        page = ctx.new_page()
        errors = []
        remote = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda r: remote.append(r.url[:60]) if r.url.startswith(('http:', 'https:')) else None)
        html = f.read_text(encoding="utf8")
        page.set_content(html, wait_until="load")
        page.wait_for_selector('html[data-ready=true]')
        assert not errors, errors
        latest = page.locator('#revision').input_value()
        page.select_option('#compare', 'M01r011')
        page.screenshot(path=str(cache / 'first.png'), full_page=True)
        assert page.locator('#tracks').is_visible()
        page.select_option('#point','0')
        assert '面内' in page.locator('#tracknote').text_content()
        page.select_option('#point','none')
        page.select_option('#region','torso')
        page.select_option('#plane','T06')
        page.select_option('#axis','0')
        assert '線の長さ' in page.locator('#chordValue').text_content()
        assert '同じ輪郭に入る高さ' in page.locator('#bridge').text_content()
        if int(latest[1:])>=4:
            assert '上腕' in page.locator('#warning').text_content()
            ledger=Path(__file__).resolve().parents[1]/'M01'/latest/'measure/local/anchor-chords.csv'
            with ledger.open() as fp:
                row,=[r for r in csv.DictReader(fp) if r['plane']=='T06' and r['frame']=='1']
            assert f"{float(row['u_chord_mm']):.2f}" in page.locator('#chordValue').text_content()
        page.screenshot(path=str(cache / 'bridge.png'), full_page=True)
        page.select_option('#region','foot')
        if latest=='r09':
            page.select_option('#plane','FT4_L')
            assert '基準の輪郭' in page.locator('#warning').text_content()
            anchor=page.locator('#loop').input_value()
            aux=page.evaluate("cut.curves.findIndex(c=>c.role==='aux' && Math.abs(worldHeight(c)[0]-1572.85)<.01)")
            assert aux>=0
            page.select_option('#loop',str(aux))
            warning=page.locator('#warning').text_content()
            assert '補助輪郭' in warning and '1572.85' in warning and '1580.39' in warning
            page.screenshot(path=str(cache/'remote-section.png'),full_page=True)
            page.select_option('#loop',anchor)
            assert '基準の輪郭' in page.locator('#warning').text_content()
        page.select_option('#plane','FT0_R')
        assert '床' in page.locator('#axis option:checked').text_content()
        assert '足の幅' in page.locator('#warning').text_content()
        page.select_option('#axis','1')
        foot=page.locator('#chordValue').text_content()
        page.screenshot(path=str(cache / 'slice.png'), full_page=True)
        page.select_option('#axis','2')
        assert page.locator('#chordValue').text_content()!=foot
        assert page.evaluate("measuredLines().length>0")
        page.select_option('#person', 'F01')
        page.select_option('#region','UA')
        page.select_option('#plane','UA2_R')
        assert page.locator('#density').is_visible()
        original=page.locator('#scenario').text_content()
        page.select_option('#skin','2.2')
        page.select_option('#adipose','2')
        altered=page.locator('#scenario').text_content()
        assert '2.2' in altered and original!=altered
        page.select_option('#point','0')
        page.screenshot(path=str(cache / 'arm.png'), full_page=True)
        page.select_option('#region', 'sagittal')
        fixed_count=0
        if page.evaluate('B.editions.includes("r06") && B.editions.includes("r07")'):
            for edition,peer in [('r07','r06'),('r06','r07')]:
                page.select_option('#revision',edition)
                for side in ['R','L']:
                    page.select_option('#plane','S_ala_'+side)
                    page.select_option('#compare','F01'+peer+'1')
                    assert page.locator('#align').is_visible()
                    assert page.locator('#which').input_value()=='fixed'
                    assert '再切断' in page.locator('#vs').text_content()
                    assert '同じ原点' in page.locator('#units').text_content()
                    assert page.evaluate('cmp.curves === cut.fixed.curves && cmp.center === cut.center')
                    keep = page.locator('#loop').input_value()
                    if side=='R' and edition=='r07':
                        page.screenshot(path=str(cache / 'recut.png'),full_page=True)
                    page.select_option('#which','moving')
                    assert '別々の断面' in page.locator('#message').text_content()
                    assert 'align=moving' in page.url
                    assert '変化量には使えません' in page.locator('#units').text_content()
                    assert page.evaluate('cmp.curves !== cut.fixed.curves && Math.abs(cmp.center[0]-cut.center[0])>.8')
                    assert page.locator('#loop').input_value()==keep
                    page.select_option('#which','fixed')
                    assert 'align=' not in page.url
                    fixed_count+=1
            page.select_option('#revision',latest)
        page.select_option('#plane', 'S_eye_R')
        assert page.locator('#align').is_hidden()
        page.select_option('#compare', 'F01r011')
        page.screenshot(path=str(cache / 'eye.png'), full_page=True)
        assert page.locator('#eye').is_visible()
        page.click('#plus')
        page.click('#ruler')
        box = page.locator('#chart').bounding_box()
        for x in [320, 405]:
            page.mouse.click(box['x'] + x, box['y'] + 179)
        r = page.locator('#reading').text_content()
        assert "２点間" in r and "再測定" in r, r
        page.keyboard.press('Escape')
        page.click('#fit')
        page.click('#focus')
        page.click('#help')
        assert page.locator('dialog').is_visible()
        page.keyboard.press('Escape')
        page.select_option('#pose', '2')
        page.select_option('#region', 'UA')
        page.select_option('#plane', 'UA2_R')
        page.select_option('#compare', 'F01' + latest + '1')
        assert "同版" in page.locator('#vs').text_content()
        with page.expect_download() as req:
            page.click('#save')
        data = req.value.path().read_bytes().decode()
        rr = list(csv.DictReader(io.StringIO(data)))
        p = Path(__file__).resolve().parents[1] / 'F01' / latest / 'measure'
        with (p / 'sections-2.csv').open(encoding='utf8') as db:
            n = sum(int(r['points']) for r in csv.DictReader(db) if r['plane'] == 'UA2_R')
        assert len(rr) == n and all(row['frame'] == '2' for row in rr)
        with (p / 'sections-2.json').open(encoding='utf8') as db:
            pl = next(t for t in json.load(db)['planes'] if t['id'] == 'UA2_R')
        for r in rr:
            for a, key in enumerate(['x_mm','y_mm','z_mm']):
                x=pl['center'][a]+pl['u'][a]*float(r['u_mm'])+pl['v'][a]*float(r['v_mm'])
                assert abs(x-float(r[key])) < .000001
        page.click('#prev')
        page.click('#next')
        assert page.locator('#plane').input_value() == 'UA2_R'
        page.set_viewport_size({'width':390, 'height':844})
        page.select_option('#pose','1')
        page.select_option('#region', 'fingers')
        page.select_option('#plane', 'F_index_R_1')
        page.screenshot(path=str(cache / 'handset.png'), full_page=True)
        over = page.evaluate('document.documentElement.scrollWidth - innerWidth')
        assert over <= 0, over
        saved = page.url
        assert '#' in saved, saved
        page = ctx.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda r: remote.append(r.url[:60]) if r.url.startswith(('http:', 'https:')) else None)
        page.evaluate("hash => location.hash = hash", saved.split('#')[-1])
        page.set_content(html, wait_until="load")
        page.wait_for_selector('html[data-ready=true]')
        assert page.locator('#plane').input_value() == 'F_index_R_1'
        assert page.locator('#person').input_value() == 'F01'
        totals = page.evaluate("""() => {
            let n=0, m=0, recuts=0, pointsUsed=0, maxError=0;
            for(let entry of Object.values(B.book)) {
              for(let p of Object.values(entry.planes)) {
                n++;
                m+=p.curves.length;
                if(p.fixed)recuts++;
                for(let r of [...p.curves,...(p.fixed?.curves||[])]) {
                  const xy=arr(r.pos);
                  if(!xy.length) throw Error(p.id);
                  pointsUsed+=xy.length/2;
                  let sum=0, prev=xy.length-2;
                  for(let i=0;i<xy.length;i+=2){
                    sum+=Math.hypot(xy[i]-xy[prev],xy[i+1]-xy[prev+1]);prev=i;
                  }
                  maxError=Math.max(maxError,Math.abs(sum-r.d[2]));
                }
                for(let v of p.eye||[]){pointsUsed+=arr(v).length/2;}
              }
            }
            return {editions:B.editions, planes:n,bodyCurves:m,recuts,points:pointsUsed,expected:B.points,
                    stored:B.stored,maxPerimeterDiffMm:maxError,sha256:B.digest};
        }""")
        assert totals['points'] == totals['expected']
        assert totals['recuts'] == fixed_count
        assert totals['maxPerimeterDiffMm'] < 0.02, totals
        assert not remote and not errors, (remote, errors)
        totals.update(csv_points=n, mobile_overflow_px=over, restored=saved.split('#')[-1], browser=browser.version,
                      checks=['internal intersection', 'arm and trunk', 'foot chord', 'skin and SAT',
                              'eye section', 'ruler', 'compare poses', 'downloaded XYZ', 'hash restore']
                             +(['same X and tracked ala on both sides in both directions'] if fixed_count else [])
                             +(['FT4_L auxiliary loop height and anchor restoration'] if latest=='r09' else []),
                      delivery='Chromium offline set_content from the exact HTML. Direct file navigation not tested.',
                      remote_requests=len(remote),js_errors=len(errors))
        browser.close()
    return totals


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument('html', type=Path)
    ap.add_argument('cache', type=Path)
    a = ap.parse_args()
    print(json.dumps(check(a.html, a.cache), ensure_ascii=False, indent=2))
