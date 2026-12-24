"""page.html に base.css・stocks.csv・map.json を入れて public/world/index.html を作る"""
import csv, json
from pathlib import Path
HERE = Path(__file__).parent
OUT = HERE.parent / "public" / "world" / "index.html"
R = lambda f: (HERE / f).read_text().strip()
BBL = 7.4   # 1トンを約7.4バレルとして換算（原油とガソリン・軽油などの混ざった平均のめやす）
with (HERE / "stocks.csv").open() as f:
    src = list(csv.DictReader(f))
rows = []
for r in src:
    v = float(r["mbbl"]) if r["mbbl"] else float(r["ktonnes"]) * BBL / 1000
    d = float(r["days"]) if r["days"] else None
    assert 0 < v < 2000 and (d is None or 0 < d < 400), r
    rows.append([r["code"], r["name"], round(v, 2), d, r["asof"], r["kind"]])
m = json.loads(R("map.json"))
assert {r[0] for r in rows} <= {c[0] for c in m["c"]}

def month(kinds):
    """その種類の国の時点。そろっていなければ「2026年8月〜10月」のように書く"""
    t = sorted({r["asof"] for r in src if r["kind"] in kinds})
    ym = [tuple(map(int, x.split("-"))) for x in (t[0], t[-1])]
    a = f"{ym[0][0]}年{ym[0][1]}月"
    if ym[0] == ym[1]:
        return a
    return a + "〜" + (f"{ym[1][0]}年" if ym[1][0] != ym[0][0] else "") + f"{ym[1][1]}月"

dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
out = R("page.html")
for k, (n, v) in {"/*BASE*/": (1, R("base.css")), "/*DATA*/": (1, dump(rows)), "/*COUNT*/": (2, str(len(rows))),
                  "/*GOV*/": (1, next(f"{float(r['gov']) / 100:.1f}" for r in src if r["gov"])),
                  "/*JPDATE*/": (1, month({"jp"})), "/*EUDATE*/": (1, month({"eu"})), "/*EIADATE*/": (1, month({"cn", "gov", "land"})),
                  "/*FLAGS*/": (1, R("flags.json")), "/*MAP*/": (1, dump(m))}.items():
    assert out.count(k) == n, k
    out = out.replace(k, v)
OUT.write_text(out + "\n")
print(len(rows), "か国", len(out) // 1000, "KB")
