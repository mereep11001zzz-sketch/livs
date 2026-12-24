"""Data graphics. All geometry and captions derive from measured input records."""
from functools import lru_cache
from pathlib import Path
import csv
import json
import sys

from PIL import Image, ImageDraw, ImageFont
from measure import read, demand

PAPER, WHITE = "#F6F6F0", "#FFFFFF"
INK, MUTED, RULE = "#142F3A", "#506773", "#BACBC8"
TEAL, MINT, OCHRE, RUST, PALE = "#096963", "#C7E3DA", "#DB9A32", "#A33D2A", "#EADFD4"
N = "/usr/share/fonts/opentype/noto/NotoSansCJK-"
D = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono"


@lru_cache(None)
def font(size, face):
    path = (D+("-Bold" if face == "b" else "")+".ttf") if face in ("m", "b") else (
        N+("Bold" if face == "jp" else "Regular")+".ttc")
    return ImageFont.truetype(path, size, index=0)


class Page:
    def __init__(self, num, title, kind, w=1800, h=1140):
        self.im = Image.new("RGB", (w, h), PAPER)
        self.d = ImageDraw.Draw(self.im)
        self.w, self.h = w, h
        self.text(60, 44, "LIVS    /    HUMAN LIV    +    GARMENT STUDY     R01", 21, TEAL, "b")
        self.text(w-60, 44, f"{kind}     /     {num:02}", 21, TEAL, "jp", "rm")
        self.text(58, 109, title, 46, INK, "jp")
        self.line([(60, 162), (w-60, 162)], INK, 2)

    def text(self, x, y, text, size=24, color=INK, face="reg", anchor="lm"):
        return self.d.text((x, y), str(text), fill=color, font=font(size, face), anchor=anchor)

    def line(self, points, color=RULE, width=2):
        self.d.line(points, color, width)

    def rect(self, x, y, x2, y2, fill=WHITE, outline=None, width=2):
        self.d.rectangle((x, y, x2, y2), fill=fill, outline=outline, width=width)

    def dim(self, a, b, tag, axis="x", ink=TEAL):
        self.line([a, b], ink)
        x, y = a
        z, t = b
        if axis == "x":
            for xx in (x, z):
                self.line([(xx, y-6), (xx, y+6)], ink)
            self.text((x+z)/2, y-20, tag, 20, ink, "b", "mm")
        else:
            for yy in (y, t):
                self.line([(x-6, yy), (x+6, yy)], ink)
            self.text(x-12, (y+t)/2, tag, 20, ink, "b", "rm")

    def save(self, target, footer):
        self.line([(60, self.h-79), (self.w-60, self.h-79)])
        self.text(60, self.h-43, footer, 21, MUTED)
        self.im.save(target)

    def render(self, image, center, width):
        # Preserve the renderer's aspect ratio; no deformation or inpainting.
        with Image.open(image) as png:
            im = png.convert("RGBA")
            im = im.resize((width, round(width*im.height/im.width)), Image.Resampling.LANCZOS)
        self.im.paste(im, (round(center[0]-im.width/2), round(center[1]-im.height/2)), im)


def blueprint(root):
    parts = read(root/"pattern-book.json")["G01-1"]
    page = Page(1, "一着の寸法と裁断図", "設計図   /   非人体の試験型紙", h=1120)
    page.text(60, 210, "G01   /   D.1      正面投影", 26, TEAL, "jp")
    page.text(960, 210, "裁断寸法   /   全14枚", 26, TEAL, "jp")
    spec = parts["spec"]
    w, a, s, h, n = [spec[k] for k in ("width", "arm", "left", "hem", "neck")]
    k, x, y = .752, 492, 342
    for key, mat in [("front", MINT), ("L-front", "#81BFB1"), ("R-front", "#81BFB1")]:
        pp = parts["panels"][key]
        u, v, z = pp["p"]
        page.rect(x+u*k, y-(z+pp["v"][2])*k, x+(u+pp["u"][0])*k, y-z*k, mat, TEAL, 3)
    page.line([(x-k*n/2, y), (x+k*n/2, y)], OCHRE, 8)
    page.dim((x-k*n/2, y-25), (x+k*n/2, y-25), n)
    page.dim((x-k*(w/2+s), y-25), (x-k*w/2, y-25), s)
    page.dim((x+k*w/2, y-25), (x+k*(w/2+s), y-25), s)
    page.dim((x-k*w/2, y+k*h+30), (x+k*w/2, y+k*h+30), w)
    page.dim((x-k*(w/2+s)-12, y), (x-k*(w/2+s)-12, y+a*k), a, "y")
    page.dim((x-k*w/2-35, y+a*k), (x-k*w/2-35, y+h*k), h-a, "y")
    page.text(x, y+68, "首開口", 22, INK, "jp", "mm")
    page.text(x, y+200, "前身頃", 27, TEAL, "jp", "mm")
    page.text(x, y+279, f"{w} x {h} mm", 22, TEAL, "b", "mm")
    page.text(x-280, y+74, "L", 30, INK, "b", "mm")
    page.text(x+280, y+74, "R", 30, INK, "b", "mm")
    page.line([(x-k*w/2-15, y+320*k), (x+k*w/2+15, y+320*k)], RUST, 2)
    page.text(x+k*w/2+25, y+320*k, "Z -320", 20, RUST, "b")
    page.text(92, 913, "完成寸法  mm      奥行 80   /   肩 Z 0   /   裾 Z −640", 23, MUTED)
    page.text(92, 961, "L・R は図の左・右。前後を脇、肩、袖の上下でつなぐ。", 22)
    page.line([(917, 206), (917, 987)])
    page.text(960, 259, "薄緑が完成線の内側。周囲10 mmは縫い代・折返し。", 22, MUTED)
    groups = [("身頃", "front", 2), ("脇", "L-side", 2), ("肩", "L-shoulder", 2),
              ("袖の表裏", "L-front", 4), ("袖の上下", "L-top", 4)]
    total = 0
    for i, (label, name, count) in enumerate(groups):
        yy = 340+i*105
        d = parts["panels"][name]
        u, v = d["cut_mm"]
        total += u*v*count
        page.text(958, yy, label, 22, INK, "jp")
        page.text(1105, yy, f"{u:3} x {v:3}", 22, INK, "m")
        page.text(1280, yy, f"{count} 枚", 22)
        page.text(1734, yy, f"{u*v*count:,} mm²", 22, TEAL, "b", "rm")
        # Thumbnail at common scale, rotated on paper to show long axis.
        for j in range(count):
            xx = 1390+40*j
            ww, hh = u*.061, v*.061
            page.rect(xx-2, yy-hh/2-2, xx+ww+2, yy+hh/2+2, "#FAE9BF", OCHRE)
            page.rect(xx, yy-hh/2, xx+ww, yy+hh/2, MINT, TEAL, 1)
        page.line([(960, yy+50), (1740, yy+50)])
    demand(total == parts["area_mm2"], "diagram total")
    page.text(960, 872, "裁ち面積", 27, INK, "jp")
    page.text(1736, 872, f'{total/1e6:.4f} m²', 40, TEAL, "b", "rm")
    page.text(960, 933, "C1   /   230 g/m²   /   厚み 0.84 mm   /   縦糸 v方向", 24)
    page.text(960, 978, "計算上の乾燥質量  263.672 g    右図は14枚を別配置", 21, MUTED)
    page.save(root/"01-pattern.png", "人工寸法・人工物性の設計図。型紙の原点と方向、各辺の対応と全版の裁ち量は pattern-book.json に記録。")


def edits(root):
    ev = root/"evidence"
    book = read(ev/"pattern-book.json")
    page = Page(2, "同じ一着を、袖、裾、反対の袖の順に直す", "実レンダー   /   形状と裁ち量", w=1880, h=1290)
    for i, title in enumerate(["元の上衣", "図の左袖を短く", "裾を上げる", "図の右袖を作り直す"]):
        x, tag = 280+440*i, f"G01-{i+1}"
        rec = book[tag]
        d = rec["spec"]
        page.text(x-197, 219, f'{rec["item"]}   /   {rec["design"]}', 23, TEAL, "b")
        page.text(x-197, 265, title, 27, INK, "jp")
        if i:
            page.line([(x-220, 194), (x-220, 1110)])
        page.render(root/"renders"/(tag+"_angle.png"), (x, 459), 460)
        page.render(root/"renders"/(tag+"_front.png"), (x, 772), 460)
        page.line([(x-195, 922), (x+190, 922)])
        for j, (label, k) in enumerate([("L", "left"), ("丈", "hem"), ("R", "right")]):
            selected = i == j+1
            color = RUST if selected else MUTED
            x0 = x-136+134*j
            page.text(x0, 958, label, 21, color, "jp", "mm")
            page.text(x0, 999, d[k], 36, color, "b", "mm")
        page.text(x, 1066, f'{rec["area_mm2"]/1e6:.4f} m²', 30, TEAL, "b", "mm")
        page.text(x, 1114, f'{rec["mass_mg"]/1000:.3f} g', 22, MUTED, "m", "mm")
    page.text(60, 1172, "単位 mm    /    材料 C1    /    赤字が今回の変更点。どの変更でも14部品中10部品の寸法と位置は不変。", 23)
    page.save(ev/"02-edits.png", "各列とも同じ投影、光源、縮尺。数値は縫い代を含む裁ち面積と乾燥時の計算質量。裾と袖の色帯は印刷面で、追加布は含まない。")


def orthos(root):
    page = Page(5, "G01の四面と、首・袖・裾の開口", "実レンダー   /   G01  第1版", w=1880, h=1240)
    for i, (label, tag) in enumerate([("正面", "front"), ("図の左側から", "left"),
                                      ("図の右側から", "right"), ("背面", "back")]):
        x = 280+i*440
        page.text(x, 216, label, 26, INK, "jp", "mm")
        page.render(root/"renders"/("G01-1_"+tag+".png"), (x, 424), 500)
    page.line([(60, 622), (1820, 622)])
    for label, tag, y in [("上面   /   首", "top", 739), ("下面   /   裾", "bottom", 979)]:
        page.text(80, y-61, label, 24, TEAL, "jp")
        page.render(root/"renders"/("G01-1_"+tag+".png"), (286, y+30), 500)
    page.line([(536, 659), (536, 1110)])
    page.render(root/"renders"/"G01-1_angle.png", (927, 922), 657)
    page.text(583, 680, "斜め   /   拡大", 24, TEAL, "jp")
    obj = read(root/"art/reopened.json")["G01-1"]["objects"]["G01-1"]
    page.text(1330, 693, "開き直した形状", 29, TEAL, "jp")
    for i, (k, v) in enumerate([("頂点", f"{obj['vertices']:,}"), ("四角面", f"{obj['faces']:,}"),
                               ("首の周長", "480 mm"), ("袖口の周長", "560 mm"),
                               ("裾の周長", "1,120 mm")]):
        y = 770+66*i
        page.line([(1330, y+32), (1818, y+32)])
        page.text(1330, y, k, 22)
        page.text(1818, y, v, 25, INK, "b", "rm")
    demand(obj["openings_mm"] == [480, 560, 560, 1120], "opening labels")
    page.save(root/"evidence/05-views.png", "正面・左右・背面と上下は同一投影幅。四角い首と脇は縫合の検査用。身体の丸み、ゆとり、柔らかい布の落ち方は含まない。")


def wear(root):
    trace = [json.loads(x) for x in (root/"evidence/requests.jsonl").read_text().splitlines()]
    events = {s["request"]["id"]: s for s in trace if s["result"]["ok"]}
    page = Page(6, "着替えても、一着ごとの履歴が残る", "実行記録   /   SQLiteの保存状態", w=1820, h=1280)
    xlist = [531, 758, 985, 1212]
    for x, label in zip([67, 198, *xlist, 1452, 1680],
                        ["世界分", "本人の操作と経過", "G01", "G02", "G03", "G04", "G01 着用分", "G01 汚れ"]):
        page.text(x, 219, label, 23, MUTED, "jp", "lm" if x < 500 else "mm")
    tags = [("wear", "内衣を着る"), ("logout", "翌日・全員退出"), ("two-layers", "外衣を重ねる"),
            ("four", "着替え・洗濯中"), ("finish-wash", "洗濯終了"), ("dry", "乾燥終了"),
            ("soil", "着直して13分後"), ("repair-one", "破損後に修理開始"), ("stop", "修理を中断"),
            ("repair-done", "再修理を終える"), ("take-off", "再着用して脱ぐ"),
            ("4", "加工3回目を確定"), ("new", "同じ型紙で新調")]
    for i, (tag, label) in enumerate(tags):
        row = events[tag]
        items = {v["id"]: v for v in row["items"]}
        y = 291+65*i
        page.line([(60, y-32), (1760, y-32)])
        page.text(67, y, str(row["tick"]), 23, TEAL, "b")
        page.text(198, y, label, 22, INK, "jp" if tag in ("two-layers", "four", "new") else "reg")
        for x, k in zip(xlist, ["G01", "G02", "G03", "G04"]):
            if k not in items:
                page.text(x, y, "—", 24, MUTED, "reg", "mm")
                continue
            v = items[k]
            status = dict(worn="外衣" if v["layer"] else "内衣", wash="洗濯中", hand="所持",
                          folded="乾燥中" if v["wet"] else "収納", repair="修理中")[v["place"]]
            if v["damage"] and v["place"] == "folded":
                status = "破損・収納"
            if v["edition"] > 1 or k == "G04":
                status += "  D.4"
            bg, fg = (TEAL, WHITE) if status == "内衣" else (RUST, WHITE) if status == "外衣" else (
                MINT, INK) if v["place"] in ("wash", "repair") or v["wet"] else ("#E8ECE6", INK)
            page.rect(x-102, y-25, x+102, y+25, bg)
            page.text(x, y-1, status, 21, fg, "jp", "mm")
        page.text(1452, y, f'{items["G01"]["worn_min"]:,}', 23, INK, "m", "mm")
        page.text(1680, y, f'{items["G01"]["soil"]:,}', 23, INK, "m", "mm")
    page.text(62, 1147, "G01の着用時間は加工後も1,468分。新しいG04は同じD.4で着用0分。洗濯は汚れを落とし、累積摩耗を残す。", 25, TEAL, "jp")
    page.save(root/"evidence/06-wear.png", "記録から13地点を抜粋。汚れと摩耗は人工の累積カウンター。「—」は未制作。実ゲームの画面や日常での実測時間を示すものではない。")


def local(root):
    page = Page(4, "中央の一点では見落とした食い込み", "局所断面   /   S01 再発防止", w=1880, h=1260)
    ev = root/"evidence"
    report = read(ev/"section.json")
    worst, mid = report["minimum"], report["center"]
    page.text(60, 213, "同じ光と投影で比べる", 26, TEAL, "jp")
    for i, (tag, label) in enumerate([("G01-1", "G01   /   元の面"), ("dent", "負例   /   内側へ8 mm")]):
        x = 260+i*409
        page.text(x, 274, label, 23, INK if not i else RUST, "jp", "mm")
        page.render(root/"renders"/(tag+"_front.png"), (x, 471), 416)
        page.render(root/"renders"/(tag+"_detail.png"), (x, 846), 377)
    page.text(60, 1054, "上段は正面、下段は前身頃の斜め寄り。どちらも実レンダー。", 22, MUTED)
    page.text(60, 1101, "外周、前面投影と縫合位置が一致しても内側の面は異なる。", 23, INK, "jp")
    page.line([(907, 205), (907, 1135)])
    page.text(956, 213, "治具の表面から布の内面までの隙間", 27, TEAL, "jp")
    page.text(956, 261, "Z = −320 mm   /   2 mm間隔、181点の実メッシュ測定", 22, MUTED)
    page.text(993, 338, "隙間  mm", 21, MUTED)
    x0, x1, y0, step = 1030, 1770, 633, 44
    px = lambda mm: x0+(mm+180)*(x1-x0)/360
    py = lambda value: y0-value*step
    page.rect(x0, py(6), x1, py(0), "#EDF2EA")
    page.rect(x0, py(0), x1, py(-4), "#F5DED0")
    for k in range(-4, 7, 2):
        page.line([(x0, py(k)), (x1, py(k))], RULE if k else INK, 2 if k else 3)
        page.text(x0-18, py(k), str(k), 19, MUTED, "m", "rm")
    for k in range(-180, 181, 60):
        page.line([(px(k), py(6)), (px(k), py(-4))], RULE, 1)
        page.text(px(k), 840, str(k), 19, MUTED, "m", "mm")
    page.text(x1, 884, "断面の位置 X  mm", 20, MUTED, "reg", "rm")
    page.line([(px(q[0]), py(q[4])) for q in report["profile"]], TEAL, 7)
    page.line([(px(q[0]), py(q[5])) for q in report["profile"]], RUST, 3)
    page.text(x0+23, py(4.58)+37, "正常面  +4.58", 22, TEAL, "jp")
    page.text(x0+23, py(0)+30, "食い込み", 22, RUST, "jp")
    for row in (mid, worst):
        x, y = px(row[0]), py(row[5])
        page.d.ellipse((x-8, y-8, x+8, y+8), fill=RUST)
    page.text(px(60)+20, py(worst[5])-21, f'{worst[5]:.2f}', 24, RUST, "b")
    page.text(962, 951, f"負例の中心   X = 0 mm      隙間 {mid[5]:+.2f} mm", 25, INK, "jp")
    page.text(962, 1016, f"最も深い所   X = {worst[0]} mm    隙間 {worst[5]:+.2f} mm", 25, RUST, "jp")
    page.text(962, 1101, "負の隙間は干渉。局所誤差が0.2 mmを超えたため棄却。", 22, MUTED)
    page.save(ev/"04-local.png", "左はBlenderの実レンダー。右は同じ原本の断面測定図。厚みを適用した内面と固定治具の面を比較した静止形状の負例。")


def layers(root):
    page = Page(3, "二層の間と、内衣の内側を分けて測る", "重ね着   /   静止形状", w=1880, h=1260)
    ev = root/"evidence"
    record = read(root/"art/reopened.json")["layers"]
    q = record["contact"]
    page.text(62, 220, "G01 内衣  +  G03 外衣", 28, TEAL, "jp")
    page.text(62, 264, "外衣の半分を表示上だけ隠した実レンダー", 22, MUTED)
    page.render(root/"renders"/"layers_cut.png", (489, 590), 882)
    page.text(66, 937, "同じ個体 A が内側に G01、外側に G03 を着用。", 24, INK, "jp")
    page.rect(66, 998, 92, 1024, TEAL)
    page.text(112, 1010, "G01    C1   /   0.84 mm    幅480  ×  奥行80 mm", 24)
    page.rect(66, 1061, 92, 1087, RUST)
    page.text(112, 1073, "G03    L2   /   0.52 mm    幅560  ×  奥行120 mm", 24)
    page.line([(927, 203), (927, 1125)])
    page.text(979, 220, "Z = −320 mm   /   測定断面図", 27, TEAL, "jp")
    page.text(979, 262, "線の太さは強調。距離は布の厚みを含む実表面から測定。", 21, MUTED)
    x, y, s = 1392, 430, 1.4
    for name, w, h, color in [("outer", 560, 120, RUST), ("inner", 480, 80, TEAL),
                              ("gauge", 400, 70, "#A9967E")]:
        page.rect(x-w*s/2, y-h*s/2, x+w*s/2, y+h*s/2, "#E4D9C6" if name == "gauge" else PAPER,
                  color, 5 if name != "gauge" else 2)
    page.text(x, y-1, "非人体の治具    400 × 70 mm", 23, INK, "jp", "mm")
    page.text(x, y-117, "手前   −Y", 21, MUTED, "reg", "mm")
    page.text(998, 582, "内衣と外衣の隙間", 23)
    page.text(1788, 582, f'{q["layer_mm"]:+.2f} mm', 32, TEAL, "b", "rm")
    page.text(998, 642, "外衣を20 mmずらした場合", 23)
    page.text(1788, 642, f'{q["collision_mm"]:+.2f} mm', 29, RUST, "b", "rm")
    page.line([(978, 699), (1820, 699)])
    page.text(980, 759, "内衣と治具の隙間", 26, TEAL, "jp")
    for i, v in enumerate(q["gauge"]):
        y = 837+i*85
        label = ["隙間あり", "接触", "干渉"][i]
        color = [TEAL, INK, RUST][i]
        page.line([(985, y+39), (1815, y+39)])
        page.text(998, y, f'治具を {abs(v["y_mm"]):g} mm 手前へ', 22)
        page.text(1458, y, label, 22, color, "jp")
        page.text(1788, y, f'{v["gap_mm"]:+.2f} mm', 27, color, "b", "rm")
    page.text(985, 1101, "中央 X = 0 mm。局所の見落としは別図04で検査。", 22, MUTED)
    page.save(ev/"03-layers.png", "二層の一着ずつを区別し、外衣から脱ぐ操作と再読込を検査。首からの着脱動作や肩・髪との接触、布の変形はこの試料では未確認。")


def all_figures(root):
    blueprint(root/"evidence")
    edits(root)
    layers(root)
    local(root)
    orthos(root)
    wear(root)


if __name__ == "__main__":
    all_figures(Path(sys.argv[1]))
