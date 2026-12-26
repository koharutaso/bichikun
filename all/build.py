"""「日本の備蓄ぜんぶ」（bichikun.com/all）を作る。数字は、ほかの5ページと同じCSVだけを使う（このページだけのデータはない）
  python3 all/build.py
グラフも数字もここでHTMLに書きこむ。石油だけは、開いたときに data.csv の最新へ合わせる"""
import csv, datetime as dt, hashlib, json, re, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parent
OUT = R / "public" / "all" / "index.html"
sys.path.insert(0, str(R))
import hitokoto
half = lambda x: int(x + .5)
def rows(p):
    with (R / p).open() as f:
        return list(csv.reader(f))[1:]
D = dt.date.fromisoformat
def mend(ym):       # 月末の日
    y, m = map(int, ym.split("-"))
    return dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(1)
md = lambda d: f"{d.month}月{d.day}日"

# --- 数字 ---
o = [[D(r[0]), *map(int, r[1:5])] for r in rows("public/data.csv")]
gw = [[D(a), int(b)] for a, b in rows("gas/weekly.csv")]
gm = [[mend(a), int(b)] for a, b in rows("gas/monthly.csv")]
USE = int(re.search(r"YEAR_USE = (\d+)", (R / "gas/build.py").read_text())[1])
k = [[dt.date(int(a), 6, 30), int(b)] for a, b in rows("kome/stock.csv")]
need = json.loads((R / "kome/now.json").read_text())["demand"]
f = [[mend(r[0]), int(r[1])] for r in rows("gaika/data.csv")]
fm = rows("gaika/data.csv")[-1][0]
yen = f[-1][1] * float(dict(rows("gaika/rates.csv"))[fm])                       # 百万円
imp = [int(v) for m, v in rows("gaika/imports.csv") if m <= fm][-12:]
q = [[mend(r[0]), int(r[1]), int(r[2])] for r in rows("nenkin/quarters.csv")]
ny = [[dt.date(int(r[0]) + 1, 3, 31), int(r[1])] for r in rows("nenkin/years.csv")]
PAY = int(re.search(r"PAY=(\d+)", (R / "nenkin/page.html").read_text())[1])
gas_s = gm + [w for w in gw if w[0] > gm[-1][0]]
nen_s = ny + [[a, b] for a, b, _ in q if a > ny[-1][0]]
assert len(imp) == 12

# --- 絵。c=色、m=1で笑顔、-1で困り顔 ---
ST = 'stroke="#3b1238" stroke-width="5" stroke-linejoin="round"'
def face(y, m):
    return (f'<g fill="#2a0d28"><ellipse cx="33" cy="{y}" rx="5.500" ry="7.500"/><ellipse cx="67" cy="{y}" rx="5.500" ry="7.500"/></g><g fill="#fff"><circle cx="35" cy="{y-3}" r="2.400"/><circle cx="69" cy="{y-3}" r="2.400"/></g>'
            f'<g fill="#ff7fa8" opacity=".7"><ellipse cx="21" cy="{y+12}" rx="7" ry="4.500"/><ellipse cx="79" cy="{y+12}" rx="7" ry="4.500"/></g>'
            + (f'<path d="M42 {y+9}q8 13 16 0z" fill="#d8396f" stroke="#2a0d28" stroke-width="2.500" stroke-linejoin="round"/>' if m >= 0 else
               f'<path d="M44 {y+16}q6-6 12 0M25 {y-11}l9-4M75 {y-11}l-9-4" stroke="#2a0d28" stroke-width="3.200" fill="none" stroke-linecap="round"/>'))
BODY = {
    "oil": (f'<path d="M10 20v62c0 7 18 12 40 12s40-5 40-12V20z" fill="#ff7a4d" {ST}/><ellipse cx="50" cy="20" rx="40" ry="12" fill="#ffb092" {ST}/><ellipse cx="66" cy="20" rx="8" ry="3.500" fill="#3b1238"/>', 54),
    "gas": (f'<path d="M8 38Q8 6 50 6t42 32v56H8z" fill="#9ba7b7" {ST}/><path d="M8 38Q8 6 50 6t42 32q-7 11-14 2-7 12-14 1-7 11-14 0-7 11-14-1-7 11-14 0-7 7-14-2z" fill="#fff" {ST}/>', 59),
    "kome": (f'<path d="M50 6q9 0 15 11l27 51q8 20-13 24H21Q0 88 8 68l27-51Q41 6 50 6z" fill="#fff" {ST}/><path d="M34 74h32v18H34z" fill="#2f4a3a" {ST}/>', 48),
    "gaika": (f'<rect x="5" y="22" width="90" height="68" rx="13" fill="#5fdcae" {ST}/><path d="M42 22h16v10H42zM42 80h16v10H42z" fill="#ff7fb0" stroke="#3b1238" stroke-width="4"/>', 51),
    "nenkin": (f'<path d="M24 22h52q15 8 15 24v31q0 17-17 17H26Q9 94 9 77V46q0-16 15-24z" fill="#fff8dc" {ST}/><path d="M12 46h76v31q0 14-14 14H26q-14 0-14-14z" fill="#ffb63d"/><path d="M24 22h52q15 8 15 24v31q0 17-17 17H26Q9 94 9 77V46q0-16 15-24z" fill="none" {ST}/><rect x="18" y="6" width="64" height="17" rx="6" fill="#ff85b8" {ST}/>', 60)}
def kid(key, m):
    b, y = BODY[key]
    return f'<svg class="kid" viewBox="0 0 100 100" aria-hidden="true">{b}{face(y, m)}</svg>'

# --- グラフ。0から描くので、へり方が大げさに見えない ---
def chart(series, colors, label):
    t0, t1 = series[0][0], series[-1][0]
    n = len(colors)
    tot = [sum(r[1:1 + n]) for r in series]
    top = max(tot) * 1.06
    x = lambda d: f"{(d - t0).days / (t1 - t0).days * 300:.1f}"
    y = lambda v: f"{100 - v / top * 100:.1f}"
    s, base = "", [0] * len(series)
    for i, c in enumerate(colors):
        up = [b + r[1 + i] for b, r in zip(base, series)]
        low = f"L300 100L0 100Z" if not i else "L" + "L".join(f"{x(r[0])} {y(b)}" for r, b in reversed(list(zip(series, base)))) + "Z"
        s += f'<path d="M{"L".join(f"{x(r[0])} {y(v)}" for r, v in zip(series, up))}{low}" fill="{c}"/>'
        base = up
    s += f'<path d="M{"L".join(f"{x(r[0])} {y(v)}" for r, v in zip(series, tot))}" fill="none" stroke="#3b1238" stroke-width="3" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
    dot = 100 - tot[-1] / top * 100
    return f'<span class="ch"><svg viewBox="0 0 300 100" preserveAspectRatio="none" role="img" aria-label="{label}">{s}</svg><i style="top:{dot:.1f}%"></i></span>'

def move(d, text, zero):
    return f'<span class="mv"><i>{"▲" if d > 0 else "▼"}</i>{text}</span>' if d else f'<span class="mv">{zero}</span>'
cho = lambda oku: (f"{oku // 10000}兆" if oku >= 10000 else "") + (f"{oku % 10000:,}" if oku % 10000 else "")
od, gd, kd, fd, nd = o[-1][1] - o[-2][1], gw[-1][1] - gw[-2][1], k[-1][1] - k[-2][1], half(abs(f[-1][1] - f[-2][1]) / 100) * (1 if f[-1][1] > f[-2][1] else -1), q[-1][2]
days_g, days_k = half(gw[-1][1] / (USE / 365)), half(k[-1][1] / need * 365)
mon_f, yr_n = half(yen / (sum(imp) / 12)), f"{q[-1][1] / PAY:.1f}"
fusd = half(f[-1][1] / 100)
qe = q[-1][0]
# 鍵, 名前, 行き先, 大きな数字, 単位, なにで割ったか, 動き, 動きの説明, いつ, グラフ, グラフの始まり, 表の量, 更新, 気分
T = [
 ("oil", "石油", "/", "", o[-1][1], "日分", "いつも通り<wbr>使って", move(od, f"{abs(od)}日", "±0日"), "前の日より", o[-1][0], chart([[r[0], *r[2:5]] for r in o], ["#2f62ff", "#f0522f", "#0a9a8c"], "石油の備蓄日数の動き"), o[0][0], "国家・民間・産油国共同", "毎日", od),
 ("gas", "天然ガス", "/gas/", "約", days_g, "日分", "ふだんの<wbr>発電で", move(gd, f"{abs(gd)}万トン", "±0"), "前の週より", gw[-1][0], chart(gas_s, ["#9ba7b7"], "発電用の天然ガスの在庫の動き"), gas_s[0][0], f"{gw[-1][1]}万トン", "毎週", gd),
 ("kome", "国の備蓄米", "/kome/", "約", days_k, "日分", "みんなが<wbr>食べる量で", move(kd, f"{abs(kd)}万トン", "±0"), "前の年より", k[-1][0], chart(k, ["#ffb63d"], "国の備蓄米の動き"), k[0][0], f"{k[-1][1]}万トン", "年1回", kd),
 ("gaika", "外貨準備", "/gaika/", "約", mon_f, "か月分", "輸入の<wbr>支払いで", move(fd, f"{cho(abs(fd))}億ドル", "±0"), "前の月より", f[-1][0], chart(f, ["#5fdcae"], "外貨準備の動き"), f[0][0], f"{cho(fusd)}億ドル", "毎月", fd),
 ("nenkin", "年金の積立金", "/nenkin-tsumitate/", "約", yr_n, "年分", "年金の<wbr>支払いで", move(nd, f"{abs(nd) / 1e4:.1f}兆円", "±0"), "3か月の運用で", qe, chart(nen_s, ["#ff85b8"], "年金の積立金の動き"), nen_s[0][0], f"{q[-1][1] // 10000}兆円", "3か月ごと", nd),
]
def when(key, d, year=False):
    s = md(d) if key in ("oil", "gas") else f"{d.month}月末"
    return (f"{d.year}年" if year else "") + s
CL = {"oil": "sekiyu"}      # base.css に .oil があるので、名前をずらす
def tile(t):
    key, name, href, ab, big, unit, by, mv, than, d, ch, since, amt, every, mood = t
    leg = '<span class="leg3"><b style="--c:#2f62ff">国家</b><b style="--c:#f0522f">民間</b><b style="--c:#0a9a8c">産油国共同</b></span>' if key == "oil" else ""
    return (f'<a class="t {CL.get(key, key)}" href="{href}"><span class="nm">{name}</span>{kid(key, mood)}'
            f'<span class="bg"><small>{ab}</small><b{" id=big" if key == "oil" else ""}>{big}</b><small>{unit}</small></span><span class="by">{by}</span>'
            f'<span class="df"><small>{than}</small><span{" id=diff" if key == "oil" else ""}>{mv}</span></span>{leg}{ch}'
            f'<span class="ax"><span>{since.year}年{"3月" if key == "oil" else ""}</span><span{" id=asof" if key == "oil" else ""}>{when(key, d, True)}</span></span></a>')
row = lambda t: (f'<tr><td><a href="{t[2]}">{t[1].replace("の", "の<wbr>")}</a></td><td>{t[3]}{t[4]}<small>{t[5]}</small></td><td>{t[12] if t[0] != "oil" else f"国家{o[-1][2]}日<br>民間{o[-1][3]}日<br>共同{o[-1][4]}日"}</td><td>{when(t[0], t[9], True).replace("年", "年<wbr>", 1)}<small>{t[13]}更新</small></td></tr>')

HOW = [("oil", "石油", f"国が、毎日の速報で「何日分」と発表している数字。国や会社がためている分をぜんぶ足したもの。", "もしものときのために、国と会社がためている。"),
       ("gas", "天然ガス", f"電力会社の在庫を、発電で使う1日分（約{half(USE / 365)}万トン）で割った計算。", "冷やしておかないとへっていくので、もともと長くはためられない。"),
       ("kome", "国の備蓄米", "国の倉庫のお米を、日本で1日に食べる量で割った計算。", "お店や農家のお米は入っていないので、この日数でお米がなくなるわけではない。"),
       ("gaika", "外貨準備", "国が持っている外国のお金を、1か月の輸入の金額で割った計算。", "ふだんの輸入は、会社などが自分のお金で払っている。"),
       ("nenkin", "年金の積立金", "ためてあるお金を、1年に払う年金の金額で割った計算。", "年金はおもに、いまの保険料と税金から払われている。")]
how = "".join(f'<div class="t {CL.get(a, a)}">{kid(a, 1)}<h3>{b}</h3><p>{c}</p><p class="ok">{d}</p></div>' for a, b, c, d in HOW)
until = o[-1][0] + dt.timedelta(o[-1][1])

page = (H / "page.html").read_text()
desc = f"石油は{o[-1][1]}日分、天然ガスは約{days_g}日分、国の備蓄米は約{days_k}日分。外貨準備と年金の積立金もあわせて、日本の「あとどれくらい？」を1画面のグラフで見られる非公式サイト。"
ver = hashlib.sha256(repr([t[4:] for t in T]).encode()).hexdigest()[:8]      # 数字が変わると画像のURLも変わる
ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebPage", "@id": "https://bichikun.com/all/", "url": "https://bichikun.com/all/", "name": "日本の備蓄ぜんぶ、あとどれくらい？", "description": desc, "inLanguage": "ja",
     "dateModified": max(t[9] for t in T).isoformat(), "primaryImageOfPage": "https://bichikun.com/all/og.png",
     "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "name": t[1], "url": "https://bichikun.com" + t[2]} for i, t in enumerate(T, 1)]}},
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "せきゆ びちくん", "item": "https://bichikun.com/"},
                                                    {"@type": "ListItem", "position": 2, "name": "日本の備蓄ぜんぶ", "item": "https://bichikun.com/all/"}]}]}
for a, (n, b) in {"/*BASE*/": (1, (R / "gas/base.css").read_text().strip()), "/*DESC*/": (2, desc), "/*TILES*/": (1, "".join(map(tile, T))), "/*ROWS*/": (1, "".join(map(row, T))), "/*HOW*/": (1, how),
                  "/*UNTIL*/": (1, hitokoto.ans(f"石油は、計算上<wbr>{until.year}年{until.month}月ごろまで。")), "/*ANS*/": (1, hitokoto.CSS), "/*VER*/": (1, ver), "/*DAY*/": (1, o[-1][0].strftime("%Y%m%d")), "/*LD*/": (1, json.dumps(ld, ensure_ascii=False)),
                  "/*SHARE*/": (1, json.dumps([days_g, days_k, mon_f, yr_n], ensure_ascii=False))}.items():
    assert page.count(a) == n, (a, page.count(a))
    page = page.replace(a, b)
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(page + "\n")
print(desc, len(page.encode()), "バイト")
