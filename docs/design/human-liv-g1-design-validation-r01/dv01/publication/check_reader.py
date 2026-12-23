"""Offline acceptance test, through a real browser at desktop and handset widths."""
import argparse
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
        page = ctx.new_page()
        errors = []
        remote = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda r: remote.append(r.url[:60]) if r.url.startswith(('http:', 'https:')) else None)
        html = f.read_text(encoding="utf8")
        page.set_content(html, wait_until="load")
        page.wait_for_selector('html[data-ready=true]', timeout=24000)
        assert not errors, errors
        latest = page.locator('#revision').input_value()
        page.select_option('#compare', 'M01r011')
        page.screenshot(path=str(cache / 'first.png'), full_page=True)
        page.select_option('#person', 'F01')
        page.select_option('#region', 'sagittal')
        page.select_option('#plane', 'S_eye_R')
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
        page.wait_for_selector('html[data-ready=true]', timeout=24000)
        assert page.locator('#plane').input_value() == 'F_index_R_1'
        assert page.locator('#person').input_value() == 'F01'
        totals = page.evaluate("""() => {
            let n=0, m=0, pointsUsed=0, maxError=0;
            for(let entry of Object.values(B.book)) {
              for(let p of Object.values(entry.planes)) {
                n++;
                for(let r of p.curves) {
                  const xy=arr(r.pos);
                  if(!xy.length) throw Error(p.id);
                  m++;pointsUsed+=xy.length/2;
                  let sum=0, prev=xy.length-2;
                  for(let i=0;i<xy.length;i+=2){
                    sum+=Math.hypot(xy[i]-xy[prev],xy[i+1]-xy[prev+1]);prev=i;
                  }
                  maxError=Math.max(maxError,Math.abs(sum-r.d[2]));
                }
                for(let v of p.eye||[]){pointsUsed+=arr(v).length/2;}
              }
            }
            return {editions:B.editions, planes:n,bodyCurves:m,points:pointsUsed,expected:B.points,
                    maxPerimeterDiffMm:maxError,sha256:B.digest};
        }""")
        assert totals['points'] == totals['expected']
        assert totals['maxPerimeterDiffMm'] < 0.02, totals
        assert not remote and not errors, (remote, errors)
        totals.update(csv_points=n, mobile_overflow_px=over, restored=saved.split('#')[-1], browser=browser.version,
                      remote_requests=len(remote),js_errors=len(errors))
        browser.close()
    return totals


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument('html', type=Path)
    ap.add_argument('cache', type=Path)
    a = ap.parse_args()
    print(json.dumps(check(a.html, a.cache), ensure_ascii=False, indent=2))
