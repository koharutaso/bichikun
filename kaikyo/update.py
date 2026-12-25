"""IMF PortWatch の公式APIから、海峡ごとの1週間（月曜〜日曜）の船の数を weekly.csv に足す。
  python3 kaikyo/update.py        最近4週間の分だけを1回で取る（週1回動かす。古い週の数字の直しも拾う）
  python3 kaikyo/update.py init   はじめの1回だけ。2025年からの分を海峡ごとに取る
APIの使い方は https://portwatch.imf.org/pages/faqs の「How to use the PortWatch API?」のとおり。
IMFの規約は自動での一括取得を禁じているので、取る海峡と期間を増やさない。断られたら（4xx）、やり直しも回避もせずに止まる。
おかしな点があれば何も書かずに失敗で終わる"""
import csv, datetime as dt, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
API = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query"
IDS = [6, 5, 4, 1, 7, 2, 11, 12, 13, 3, 8, 9]      # PortWatchの番号。名前は build.py
CSV = Path(__file__).parent / "weekly.csv"
START = dt.date(2025, 1, 6)
WEEK = dt.timedelta(7)
# PortWatchが、船のデータの提供元を切りかえるため2027年はじめから更新を休むと案内している。その間は古くても失敗にしない
REST = dt.date(2027, 1, 1), dt.date(2027, 3, 31)

class Problem(Exception):
    pass

def query(where):
    url = API + "?" + urllib.parse.urlencode({"where": where, "outFields": "date,portid,n_tanker,n_total", "f": "json"})
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                j = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == 2:
                raise Problem(f"PortWatchに断られた: {e.code}")
        except (OSError, ValueError) as e:
            if i == 2:
                raise Problem(f"PortWatchを読めない: {e}")
        time.sleep(30)
    if "features" not in j or j.get("exceededTransferLimit"):
        raise Problem(f"PortWatchの返事がおかしい: {str(j)[:300]}")
    return [f["attributes"] for f in j["features"]]

def weeks(rows):
    """日ごとの数を週に足す。12の海峡がどれも7日分そろった週だけを返す"""
    days = {}
    for r in rows:
        n, t = r["n_total"], r["n_tanker"]
        k = r["portid"], dt.date.fromisoformat(str(r["date"])[:10])
        if type(n) is not int or type(t) is not int or not 0 <= t <= n <= 2000 or k in days:
            raise Problem(f"数字がおかしい: {r}")
        days[k] = n, t
    out = {}
    for mon in sorted({d - dt.timedelta(d.weekday()) for _, d in days}):
        w = {}
        for i in IDS:
            v = [days.get((f"chokepoint{i}", mon + dt.timedelta(q))) for q in range(7)]
            if None in v:
                break
            w[i] = sum(q[0] for q in v), sum(q[1] for q in v)
        else:
            out[mon] = w
    return out

def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    old = {}
    if CSV.exists():
        for r in csv.DictReader(CSV.open()):
            old.setdefault(dt.date.fromisoformat(r["monday"]), {})[int(r["id"])] = int(r["total"]), int(r["tanker"])
    if "init" in sys.argv:
        rows = []
        for i in IDS:
            rows += query(f"portid = 'chokepoint{i}' AND date >= DATE '{START}'")
            time.sleep(2)
    else:
        since = today - dt.timedelta(today.weekday()) - 4 * WEEK
        rows = query(f"portid IN ({','.join(repr(f'chokepoint{i}') for i in IDS)}) AND date >= DATE '{since}'")
    new = weeks(rows)
    d = old | new
    k = sorted(d)
    if not k:
        raise Problem("そろった週がない")
    if any(b - a != WEEK for a, b in zip(k, k[1:])):
        raise Problem("週が抜けている。init で取り直す")
    for a, b in zip(k, k[1:]):      # 全部の海峡の合計が、1週間で半分や2倍になることはまずない
        x, y = (sum(v[0] for v in d[q].values()) for q in (a, b))
        if b in new and not .5 < y / x < 2:
            raise Problem(f"{b} の週の合計が変わりすぎ: {x} → {y}")
    CSV.write_text("monday,id,total,tanker\n" + "".join(f"{m},{i},{d[m][i][0]},{d[m][i][1]}\n" for m in k for i in IDS))
    end = k[-1] + dt.timedelta(6)
    print(f"{k[0]} から {end} まで {len(k)}週。取った日ごとの行 {len(rows)}")
    if (today - end).days > 17 and not REST[0] <= today <= REST[1]:      # いつもは日曜の2日後に出る
        raise Problem(f"{end} から新しい週が出ていない。PortWatchのお知らせを見る")

if __name__ == "__main__":
    try:
        main()
    except Problem as e:
        sys.exit(f"::error::{e}")
