"""page.html に base.css と4つのCSVを入れて public/gaika/index.html を作る"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
HERE = Path(__file__).parent
OUT = HERE.parent / "public" / "gaika" / "index.html"
R = lambda f: (HERE / f).read_text().strip()
rows = lambda f: [l.split(",") for l in R(f).split("\n")[1:]]
res = rows("data.csv")
last, total = res[-1][0], int(res[-1][1])
fx = [[m, int(v)] for m, v in rows("intervention.csv") if m >= res[0][0]]
imp = [[m, int(v)] for m, v in rows("imports.csv") if m <= last][-12:]
assert len(imp) == 12
rate = dict(rows("rates.csv"))[last]

# JavaScriptを動かさない検索ロボットなどにも見えるように、おもな数字はHTMLにも書いておく
oku = lambda v: int(v / 100 + .5)
def cho(n):
    a, b = divmod(n, 10000)
    return (f"{a}兆" if a else "") + (f"{b:,}" if b or not a else "")
yen = total * float(rate)
months = int(yen / (sum(v for _, v in imp) / 12) + .5)
diff = total - int(res[-2][1])
asof = f"{int(last[:4])}年{int(last[5:])}月末"
amt = f"{cho(oku(total))}億ドル（約{int(yen / 1e6 + .5)}兆円）"
move = f"前の月より{oku(abs(diff)):,}億ドル{'ふえた' if diff > 0 else 'へった'}"
desc = f"日本の外貨準備は{amt}、輸入の約{months}か月分（{asof}、{move}）。2000年からの推移、証券・預金・金の内訳、円買い介入のあった月をグラフで見られる非公式サイト。"

# TIMES は、1953年末の外貨保有額 9億7,700万ドル（1954年の経済白書）の何倍か。100の位で切り捨て
out = R("page.html")
for k, (n, v) in {"/*BASE*/": (1, R("base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.gaika(yen / 100, fx[-1][0][:4], sum(v for m, v in fx if m[:4] == fx[-1][0][:4]), months)), "/*DATA*/": (1, "\n".join(R("data.csv").split("\n")[1:])), "/*FX*/": (1, json.dumps(fx)),
                  "/*IMP*/": (1, json.dumps(imp)), "/*RATE*/": (1, rate), "/*DESC*/": (2, desc), "/*MONTH*/": (1, last),
                  "/*ASOF*/": (1, asof + "の数字"), "/*BIG*/": (1, cho(oku(total))), "/*NOW*/": (1, cho(oku(total))), "/*TIMES*/": (1, f"{total // 977 // 100 * 100:,}"), "/*YEN*/": (1, amt[amt.index("（"):]),
                  "/*DIFF*/": (1, f"<i>{'▼' if diff < 0 else '▲'}</i>{oku(abs(diff)):,}")}.items():
    assert out.count(k) == n, k
    out = out.replace(k, v)
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(out + "\n")
print(desc)
