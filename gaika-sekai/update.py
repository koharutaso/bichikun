"""世界銀行のAPIから国別の外貨準備を取り、reserves.csv を作り直す。おかしな点があれば何も書かずに失敗で終わる。
  update.py          いつでも取り直す
  update.py yearly   前の年末の数字がもう入っていれば、何もしない（年1回の自動更新用）
列: total=金を含む総額（百万ドル）, nongold=うち金以外, year=その年末, months=輸入の何か月分, myear=その年
データは CC BY 4.0。IMFのサイトは自動での一括取得を禁じているので、直接は使わない"""
import csv, datetime as dt, json, sys, time, urllib.request
from pathlib import Path
from places import KEEP, NAME
HERE = Path(__file__).parent
CSV = HERE / "reserves.csv"
API = "https://api.worldbank.org/v2/country/all/indicator/{}?format=json&mrnev=1&per_page=1000"
CODE = {"XKX": "KOS", "PSE": "PSX", "SSD": "SDS", "ESH": "SAH"}     # 世界銀行と地図でコードが違う所
READY = 11      # この月になれば、前の年末の数字が出そろっているはず

class Problem(Exception):
    pass

def fetch(ind):
    url = API.format(ind)
    for i in range(3):      # 一時的な不調なら、少し待ってやり直す
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "stock-updater"})
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.load(r)
            break
        except (OSError, ValueError) as e:
            if i == 2:
                raise Problem(f"{url} を読めない: {e}")
            time.sleep(30)
    if not isinstance(d, list) or len(d) != 2 or not d[1] or d[0].get("pages") != 1:
        raise Problem(f"{ind} の応答の形が変わった: {str(d)[:200]}")
    return {CODE.get(c, c): (float(r["value"]), int(r["date"])) for r in d[1] if (c := r["countryiso3code"]) and r["value"] is not None}

def build(total, nongold, months):
    year = max(y for c, (_, y) in total.items() if c in NAME)
    rows = []
    for c in NAME:
        if c not in total or total[c][1] < year - KEEP or total[c][0] <= 0:
            continue
        v, y = total[c]
        x, xy = nongold.get(c, (None, None))
        if xy != y or not 0 < x <= v * 1.001:
            raise Problem(f"{NAME[c]} の金を除く額がおかしい: 総額 {v, y} 金以外 {x, xy}")
        m, my = months.get(c, (None, None))
        ok = m is not None and my >= year - KEEP and m > 0
        rows.append(dict(code=c, name=NAME[c], total=f"{v / 1e6:.1f}", nongold=f"{min(x, v) / 1e6:.1f}", year=str(y),
                         months=f"{m:.3f}" if ok else "", myear=str(my) if ok else ""))
    return year, rows

def check(year, rows, old, today, mof):
    by, was = {r["code"]: r for r in rows}, {r["code"]: r for r in old}
    if year < today.year - (1 if today.month >= READY else 2):
        raise Problem(f"世界銀行の数字が、まだ{year}年末のまま")
    if miss := {"JPN", "USA", "CHN", "DEU", "GBR", "KOR"} - {c for c, r in by.items() if int(r["year"]) >= year - 1 and r["months"]}:
        raise Problem(f"大きな国の数字がない: {miss}")
    if len(gone := set(was) - set(by)) > 25 or len(rows) < 140:
        raise Problem(f"国が大きくへった: {len(rows)}か国、消えたのは {sorted(gone)}")
    for c, r in by.items():
        if c in was and float(was[c]["total"]) > 5e4 and not .5 < float(r["total"]) / float(was[c]["total"]) < 2:
            raise Problem(f"{r['name']} の動きが大きすぎる: {was[c]['total']} → {r['total']}")
        if r["months"] and float(r["months"]) >= 60:
            raise Problem(f"{r['name']} の輸入の月数が大きすぎる: {r['months']}")
    j = by["JPN"]
    m = mof.get(f"{j['year']}-12")          # 日本は、財務省の同じ月の数字と合うかを見る
    if m and abs(float(j["total"]) / m - 1) > .03:
        raise Problem(f"日本の数字が財務省と合わない: 世界銀行 {j['total']} 財務省 {m}")

def main(yearly):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    with CSV.open() as f:
        old = list(csv.DictReader(f))
    if yearly and max(int(r["year"]) for r in old) >= today.year - 1:
        return print(f"{today.year - 1}年末の数字は、もう入っている")
    mof = {l.split(",")[0]: float(l.split(",")[1]) for l in (HERE.parent / "gaika" / "data.csv").read_text().strip().split("\n")[1:]}
    year, rows = build(*(fetch(i) for i in ("FI.RES.TOTL.CD", "FI.RES.XGLD.CD", "FI.RES.TOTL.MO")))
    check(year, rows, old, today, mof)
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    was = {r["code"]: r for r in old}
    diff = [f"{r['name']} {was.get(r['code'], {}).get('total')}→{r['total']}（{r['year']}年）" for r in rows if r["total"] != was.get(r["code"], {}).get("total") or r["year"] != was[r["code"]]["year"]]
    print(f"{year}年末、{len(rows)}の国と地域。変わったのは{len(diff)}", *diff, sep="\n  ")

if __name__ == "__main__":
    try:
        main(sys.argv[1:] == ["yearly"])
    except Problem as e:
        sys.exit(f"::error::{e}")
