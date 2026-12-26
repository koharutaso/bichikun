"""page.html に base.css・reserves.csv・地図・国旗の並びを入れて index.html を作る
  build.py         public/gaika-sekai/index.html に書く
  build.py 出力先   試作用。ほかのページへのリンクを bichikun.com に向けて、指定の場所に書く"""
import csv, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
from places import KEEP, MAP as m, SMALL
HERE = Path(__file__).parent
ROOT = HERE.parent
R = lambda f: f.read_text().strip()
scale = m["W"] / (2 * math.pi)
my = lambda lat: scale * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
dots = [[c, round((lon - 150 + 180) % 360 / 360 * m["W"]), round(my(78) - my(lat))] for c, (_, lon, lat) in SMALL.items()]

with (HERE / "reserves.csv").open() as f:
    src = list(csv.DictReader(f))
year = max(int(r["year"]) for r in src)
rows = []
for r in src:
    t, x, y = float(r["total"]), float(r["nongold"]), int(r["year"])
    d, dy = (float(r["months"]), int(r["myear"])) if r["months"] else (None, None)
    if y < year - KEEP:
        continue
    if dy and dy < year - KEEP:
        d = dy = None
    assert 0 < x <= t < 1e7 and (d is None or 0 < d < 60), r
    rows.append([r["code"], r["name"], t, x, y, d, dy])
codes = {r[0] for r in rows}
dots = [q for q in dots if q[0] in codes]
assert codes == {c[0] for c in m["c"]} & codes | {q[0] for q in dots}
jp = next(r for r in rows if r[0] == "JPN")
assert jp[4] == year

# 国別ランキングの表。検索エンジンにも読めるように、はじめからHTMLに書いておく。数字の書きかたは page.html の cho()・yen()・mon() と同じ
half = lambda x: int(x + .5)
def usd(v):
    o = v / 100
    if o < 1:
        return f"{half(o * 100) * 100:,}万ドル"
    if o < 10:
        return f"{half(o * 10) / 10:g}億ドル"
    a, b = divmod(half(o), 10000)
    return (f"{a:,}兆" + (f"{b:,}億" if b else "") if a else f"{b:,}億") + "ドル"
def yen(v):
    o = v * float(rate) / 100
    return f"{half(o / 1e4):,}兆円" if o >= 1e5 else f"{o / 1e4:.1f}兆円" if o >= 1e4 else f"{half(o / 100) * 100:,}億円" if o >= 100 else f"{half(o):,}億円"
mon = lambda d: f"{d:.1f}" if d < 10 else str(half(d))
old = lambda y: "" if y == year else f"<small>（{y}年）</small>"

last = R(ROOT / "gaika" / "data.csv").split("\n")[-1].split(",")
rate = dict(l.split(",") for l in R(ROOT / "gaika" / "rates.csv").split("\n")[1:])[last[0]]
def cho(musd):
    a, b = divmod(int(musd / 100 + .5), 10000)
    return (f"{a}兆" if a else "") + f"{b:,}億ドル"
order = sorted(rows, key=lambda r: -r[2])
table = "".join(f'<tr{" class=jp" if c == "JPN" else ""}><td>{i}</td><td>{n}{old(y)}</td><td>{usd(t)}<small>約{yen(t)}</small></td><td>{mon(d) + "か月分" + old(dy) if d else "数字なし"}</td></tr>'
                for i, (c, n, t, _, y, d, dy) in enumerate(order, 1))
top = f"<span>いちばん多いのは{order[0][1]}で、約{usd(order[0][2])}。</span><span>日本は{order.index(jp) + 1}番目で、約{usd(jp[2])}</span><span>（{year}年末）。</span>"
ym = f"{int(last[0][:4])}年{int(last[0][5:])}月"
new = f"{ym}末は{cho(int(last[1]))}で、{year}年末の{cho(jp[2])}から" + ("へっています。" if int(last[1]) < jp[2] else "ふえています。")
desc = f"世界地図の国を選ぶと、その国の外貨準備が札束と金の延べ棒の山で出る。{len(rows)}の国と地域を、金額と「輸入の何か月分か」の国別ランキングで見くらべられる非公式サイト。"

dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
out = R(HERE / "page.html")
for k, (n, v) in {"/*TOP*/": (1, top), "/*ROWS*/": (1, table), "/*N*/": (2, str(len(rows))), "/*TITLE*/": (2, "世界の外貨準備高ランキングと地図｜どの国にどれだけ？"), "/*DESC*/": (2, desc), "/*BASE*/": (1, R(HERE / "base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.sekai(order.index(jp) + 1, jp[5])), "/*DATA*/": (1, dump(rows)),
                  "/*MAP*/": (1, dump(m)), "/*DOTS*/": (1, dump(dots)), "/*FLAGS*/": (1, R(HERE / "flags.json")), "/*RATEN*/": (1, rate), "/*YEARN*/": (1, str(year)), "/*VER*/": (1, f"{year}-{jp[2]:.0f}"),
                  "/*YEAR*/": (2, str(year)), "/*OLD*/": (1, str(year - KEEP)), "/*RATE*/": (1, rate), "/*RATEM*/": (1, ym), "/*JPNEW*/": (1, new)}.items():
    assert out.count(k) == n, (k, out.count(k))
    out = out.replace(k, v)
if len(sys.argv) > 1:
    path = Path(sys.argv[1])
    out = out.replace('href="/', 'href="https://bichikun.com/').replace("<meta name=", '<meta name="claude:search" content="世界地図から国を選ぶと、その国の外貨準備が札束と金の延べ棒の山で出るページ。金額と「輸入の何か月分か」で国を見くらべられ、順位と、金がしめる割合もわかる。外貨準備高の国別ランキング。"><meta name=', 1)
else:
    path = ROOT / "public" / "gaika-sekai" / "index.html"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(out + "\n")
print(len(rows), "の国と地域", len(out) // 1000, "KB", new)
