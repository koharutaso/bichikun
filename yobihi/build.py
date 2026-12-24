"""page.html に base.css とCSVを入れて public/yobihi/index.html を作る。--proto をつけると試作用を dist/ に作る"""
import csv, json, re, sys
from pathlib import Path
HERE = Path(__file__).parent
R = lambda f: (HERE / f).read_text().strip()
rows = lambda f: list(csv.DictReader(open(HERE / f)))
dec, items, buds = rows("decisions.csv"), rows("items.csv"), rows("budgets.csv")

# 使い道を、正式な名前の言葉で大きく分ける。どれにも当てはまらないものは「そのほか」に入る
GROUPS = [("gas", "ガソリン代などの補助", r"燃料油|液化石油"), ("elec", "電気・ガス代の補助", r"電気・ガス"),
          ("quake", "地震や大雨などの災害", None), ("life", "暮らしとお店の支援", r"生活者・事業者支援"),
          ("food", "食料品の消費税引き下げなどの準備", r"消費税|就業者負担軽減"), ("vote", "選挙", r"選挙|国民審査"),
          ("snow", "大雪の除雪", r"大雪"), ("cyber", "サイバー攻撃への備え", r"サイバー"),
          ("cow", "家畜の病気への対応", r"家畜伝染病"), ("bug", "木を枯らす虫の駆除", r"カミキリ"), ("royal", "皇室の費用", r"王妃|親王|女王|皇族")]
def group(r):
    if r["disaster"] == "1":
        return "quake"
    return next((k for k, _, p in GROUPS if p and re.search(p, r["name"])), "etc")
short = lambda s: re.sub(r"(の不足を補うため)?に必要な経費$", "", s)
D = [[int(r["year"]), r["date"], r["kind"], r["how"], int(r["used"]), r["url"].split("/")[-1]] for r in dec]
I = [[int(r["year"]), r["date"], r["kind"], r["office"], short(r["name"]), int(r["amount"]), group(r)] for r in items]

# 予算額が変わった日。手で足した記録とPDFが食いちがったら止める
B = [[int(r["year"]), r["date"], r["kind"], int(r["budget"])] for r in buds]
for r in dec:
    now = [b for b in B if b[0] == int(r["year"]) and b[2] == r["kind"] and b[1] <= r["date"]]
    if not now or now[-1][3] != int(r["budget"]):
        sys.exit(f"::error::{r['date']} の予備費の予算額が budgets.csv とちがう。補正予算が成立した日と金額を足す")

year = max(b[0] for b in B)
kinds = list(dict.fromkeys(b[2] for b in B if b[0] == year))
budget = {k: [b[3] for b in B if b[0] == year and b[2] == k][-1] for k in kinds}
left = {k: budget[k] - sum(d[4] for d in D if d[0] == year and d[2] == k) for k in kinds}
oku = lambda v: int(v / 1e5 + .5)
def cho(n):
    a, b = divmod(n, 10000)
    return (f"{a}兆" if a else "") + (f"{b:,}" if b or not a else "")
total, rest = sum(budget.values()), sum(left.values())
last = D[-1]
day = lambda s: f"{int(s[:4])}年{int(s[5:7])}月{int(s[8:])}日"
big, of = cho(oku(rest)), f"{cho(oku(total))}億円のうち、残り約{int(rest / total * 100 + .5)}%".replace("兆億", "兆")
desc = f"国の予備費の残りは{big}億円（{of}、{day(last[1])}の決定まで）。何にいくら使ったかと、へっていくようすを絵とグラフで見られる非公式サイト。"
out = R("page.html")
J = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
for k, (n, v) in {"/*BASE*/": (1, R("base.css")), "/*D*/": (1, J(D)), "/*I*/": (1, J(I)), "/*B*/": (1, J(B)),
                  "/*G*/": (1, J({k: l for k, l, _ in GROUPS} | {"etc": "そのほか"})), "/*DESC*/": (1, desc), "/*BIG*/": (1, big),
                  "/*OF*/": (1, of), "/*ASOF*/": (1, day(last[1]) + "の決定まで")}.items():
    assert out.count(k) == n, k
    out = out.replace(k, v)
if "--proto" in sys.argv:
    out = out.replace("</title>", '</title>\n<meta name="claude:search" content="国の予備費の残りを、引き出しに入った2つのビンのコインで見せる日本語のページ。使い道の大きい順、年度ごとの残りのグラフ、決定の一覧がある。明るいピンクと黄色の絵本のような見た目。国のへそくり、予備費の残高ダッシュボード。">', 1)
    out = re.sub(r'href="(/(?:world/|gaika/)?)"', r'href="https://bichikun.com\1"', out)
    p = HERE / "dist" / "index.html"
else:
    p = HERE.parent / "public" / "yobihi" / "index.html"
p.parent.mkdir(exist_ok=True)
p.write_text(out + "\n")
print(desc)
