"""page.html に base.css と数字(stock.csv, now.json)を入れて public/kome/index.html を作る。出力先は引数で変えられる"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "public" / "kome" / "index.html"
R = lambda f: (HERE / f).read_text().strip()
stock = [[int(v) for v in l.split(",")] for l in R("stock.csv").split("\n")[1:]]
now = json.loads(R("now.json"))
now.pop("_")
(py, prev), (y, n) = stock[-2:]
assert y == py + 1 and sum(v for _, v in now["lots"]) == n, "最新の在庫と年産別の合計が合わない"
assert all(sum(v for _, v in p["lots"]) == p["gov"] for p in now["plan"]), "計画の内訳が合わない"
days = int(n / now["demand"] * 365 + .5)
d = n - prev
desc = f"国の備蓄米は{n}万トン、日本人が食べる量の約{days}日分（{y}年6月末）。1995年からの推移、へった理由、目安の{now['target']}万トンに戻すまでの計画がわかる非公式ページ。"
out = R("page.html")
for k, (c, v) in {"/*BASE*/": (1, R("base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.kome(n, now["target"])), "/*STOCK*/": (1, json.dumps(stock)), "/*NOW*/": (1, json.dumps(now, ensure_ascii=False)),
                  "/*DESC*/": (2, desc), "/*VER*/": (1, f"{y}-{n}"), "/*ASOF*/": (1, f"{y}年6月末の数字"), "/*DAYS*/": (1, str(days)),
                  "/*PREV*/": (1, str(py)), "/*DIFF*/": (1, f"<i>{'▼' if d < 0 else '▲'}</i>{abs(d)}")}.items():
    assert out.count(k) == c, k
    out = out.replace(k, v)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(out + "\n")
print(desc)
