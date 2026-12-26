"""page.html に base.css と2つのCSVを入れて public/nenkin-tsumitate/index.html を作る。出力先は引数で変えられる"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
H = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else H.parent / "public" / "nenkin-tsumitate" / "index.html"
R = lambda f: (H / f).read_text().strip()
body = lambda f: "\n".join(R(f).split("\n")[1:])
q = body("quarters.csv").split("\n")[-1].split(",")
v, gain, (y, m) = int(q[1]), int(q[2]), map(int, q[0].split("-"))
page = R("page.html")
pay = int(re.search(r"PAY=(\d+)", page)[1])

# JavaScriptを動かさない検索ロボットなどにも見えるように、おもな数字はHTMLにも書いておく
cho, oku, years = str(v // 10000), f"{v % 10000:,}億円", f"{v / pay:.1f}"
desc = f"年金の積立金は{cho}兆{oku}、いま払っている年金の約{years}年分（{y}年{m}月末）。毎年の運用のプラスとマイナス、国内・外国の債券と株式の内訳、2001年度からの推移をグラフで見られる非公式サイト。"
for k, (n, s) in {"/*BASE*/": (1, R("base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.nenkin(gain)), "/*YEARS*/": (1, body("years.csv")), "/*QUARTERS*/": (1, body("quarters.csv")), "/*DESC*/": (2, desc),
                  "/*VER*/": (1, q[0]), "/*ASOF*/": (1, f"{y}年{m}月末の数字"), "/*CHO*/": (1, cho), "/*OKU*/": (1, oku),
                  "/*DIFF*/": (1, f"{'▼' if gain < 0 else '▲'}{abs(gain) / 1e4:.1f}兆円"), "/*SPAN*/": (1, f"{m - 2}月から{m}月")}.items():
    assert page.count(k) == n, k
    page = page.replace(k, s)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page + "\n")
print(desc)
