"""page.html に base.css とCSVを入れて public/gas/index.html を作る
  weekly.csv  大手電力の発電用LNGの週末在庫（万トン）
  monthly.csv 月末の在庫（万トン）
  average.csv その月の月末の、過去5年の平均（万トン）
石油の日数は public/data.csv の最新の値を使う"""
import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
HERE = Path(__file__).parent
PUB = HERE.parent / "public"
YEAR_USE = 3700     # 発電用LNGの年間消費（万トン、2024年度、資源エネルギー庁）
R = lambda p: p.read_text().strip()
rows = lambda p: [l.split(",") for l in R(p).split("\n")[1:]]
num = lambda f: [[k, int(v)] for k, v in rows(HERE / f)]
W, M, A = num("weekly.csv"), num("monthly.csv"), num("average.csv")
oil = rows(PUB / "data.csv")[-1]
(day, now), prev = W[-1], W[-2][1]
d = dt.date.fromisoformat(day)
days = int(now / (YEAR_USE / 365) + .5)
end = d + dt.timedelta(days)
jp = lambda q: f"{q.year}年{q.month}月{q.day}日"
diff = now - prev
desc = f"日本の発電用の天然ガス（LNG）の在庫は{now}万トン、ふだんの使い方で約{days}日分の目安（{jp(d)}時点、前の週より{abs(diff)}万トン{'ふえた' if diff > 0 else 'へった'}）。石油の備蓄との比べや、2024年からの推移が見られる非公式サイト。"
out = R(HERE / "page.html")
for k, (n, v) in {"/*BASE*/": (1, R(HERE / "base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.gas(now, day[:7], dict(A))), "/*WEEK*/": (1, json.dumps(W)), "/*MONTHS*/": (1, json.dumps(M)), "/*AVG*/": (1, json.dumps(A)),
                  "/*OIL*/": (1, json.dumps([oil[0], int(oil[1])])), "/*USE*/": (1, str(YEAR_USE)), "/*DESC*/": (2, desc), "/*VER*/": (1, day),
                  "/*ASOF*/": (1, jp(d) + "時点"), "/*BIG*/": (1, str(days)), "/*TON*/": (1, str(now)),
                  "/*DIFF*/": (1, f"<i>{'▼' if diff < 0 else '▲'}</i>{abs(diff)}"),
                  "/*UNTIL*/": (1, f"もしこの日に輸入が全部止まって、いつも通り発電に使い続けたら、計算上は{jp(end)}ごろまでの量。")}.items():
    assert out.count(k) == n, k
    out = out.replace(k, v)
if "--proto" in sys.argv:       # 試作の置き場所からも本番のページへ飛べるようにする
    out = out.replace('href="/', 'href="https://bichikun.com/')
    out = out.replace("</title>", '</title><meta name="claude:search" content="発電用の天然ガス（LNG）の在庫が約何日分かを、石油の備蓄とならべて見せるページの試作。タンクと缶の山の絵、在庫のグラフ、数字の一覧がある。灰色を基調にしたポップな見た目。">', 1)
p = Path(sys.argv[-1]) if "--proto" in sys.argv else PUB / "gas" / "index.html"
p.parent.mkdir(exist_ok=True)
p.write_text(out + "\n")
print(desc)
