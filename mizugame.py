"""県の「かながわの水がめ」から3湖（相模湖・津久井湖・宮ヶ瀬湖）の貯水量を取り、public/mizugame/data.csv に足す。
おかしな点があれば何も書かずに失敗で終わる。貯水量の単位は千m3、貯水率は%。"""
import csv, datetime as dt, json, sys, urllib.request
from pathlib import Path

CSV = Path(__file__).parent / "public" / "mizugame" / "data.csv"
API = "https://kanagawa-dam.jp/api/"
LAKES = ["sagamiko", "tsukuiko", "miyagaseko"]
HEAD = ["date", "total", "rate", "avg"] + LAKES + [k + "_rate" for k in LAKES]
STALE_DAYS = 3     # 公表は翌日が普通。これより古ければ更新が止まっている
MAX_JUMP = 40000   # 1日で合計がこれより動いたら（千m3）異常を疑う

class Problem(Exception):
    pass

def capacity(d):
    """その日の満水量（千m3）。県のページのグラフと同じ。夏は洪水に備えて小さくなり、貯水率の分母が変わる"""
    md = (d.month, d.day)
    if (6, 1) <= md < (6, 16):
        return 266177
    if (6, 16) <= md < (10, 16):
        return 221177
    return 277217

def get(path):
    with urllib.request.urlopen(API + path, timeout=30) as r:
        return json.load(r)

def parse(value, summary):
    """県の2つのデータを {日付: 行} にする。食い違いがあれば止める"""
    if value["lastUpdate"] != summary["lastUpdate"]:
        raise Problem("2つのデータの日付が違う")
    end, year, data = dt.date.fromisoformat(value["lastUpdate"]), int(value["current_year"]), value["data"]
    avg = [int(v) for v in data["avg"][1:]]
    if len(avg) != 365:
        raise Problem("平均の日数が365日ではない")
    rows = {}
    for key, y in (("beforeLast", year - 2), ("last", year - 1), ("current", year)):
        for i, v in enumerate(data[key][1:]):
            d = dt.date(y, 1, 1) + dt.timedelta(i)
            if not v or d > end:
                continue
            same = dt.date(2025, d.month, min(d.day, 28) if d.month == 2 else d.day)
            rows[d] = {"date": str(d), "total": int(v), "rate": round(int(v) / capacity(d) * 100, 2),
                       "avg": avg[same.timetuple().tm_yday - 1]}
    s = summary["values"]
    days = sorted(int(k) for k in s["sagamisum_volume"] if k.isdigit())
    for i in days:
        d, k = end - dt.timedelta(days[-1] - i), str(i)
        r = rows.get(d)
        if not r or r["total"] != int(s["sagamisum_volume"][k]):
            raise Problem(f"{d} の3湖合計が2つのデータで違う")
        if abs(r["rate"] - float(s["sagamisum_storage_level"][k])) > 0.05:
            raise Problem(f"{d} の貯水率が県の値と合わない。満水量が変わった可能性")
        for lake in LAKES:
            r[lake] = int(s[lake + "_volume"][k])
            r[lake + "_rate"] = float(s[lake + "_storage_level"][k])
        if abs(r["total"] - sum(r[lake] for lake in LAKES)) > 3:
            raise Problem(f"{d} の合計と内訳が合わない")
    if end not in rows:
        raise Problem("最新の日の値がない")
    return rows

def check(rows, today):
    days = sorted(rows)
    for d in days:
        if not 0 < rows[d]["total"] <= 300000:
            raise Problem(f"{d} の合計がおかしい: {rows[d]['total']}")
    for a, b in zip(days, days[1:]):
        if abs(rows[b]["total"] - rows[a]["total"]) > MAX_JUMP * (b - a).days:
            raise Problem(f"{a}→{b} の変化が大きすぎる")
    if days[-1] > today:
        raise Problem(f"未来の日付がある: {days[-1]}")
    if (today - days[-1]).days > STALE_DAYS:
        raise Problem(f"最新が {days[-1]} のまま。県の公表か取得が止まっている")

def load():
    if not CSV.exists():
        return {}
    with CSV.open() as f:
        return {dt.date.fromisoformat(r["date"]): r for r in csv.DictReader(f)}

def main():
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    old = load()
    new = parse(get("water-storage-value.php?g=sagami"), get("summary.php"))
    rows = dict(old)
    for d, r in new.items():       # 県が過去の値を訂正したら合わせる。湖ごとの値は30日分しか出ないので手元のを残す
        rows[d] = {**old.get(d, {}), **r}
    check({d: {"total": int(r["total"])} for d, r in rows.items()}, today)
    CSV.parent.mkdir(parents=True, exist_ok=True)
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, HEAD, restval="", lineterminator="\n")
        w.writeheader()
        w.writerows(rows[d] for d in sorted(rows))
    d = max(rows)
    print(f"最新 {d} 合計{rows[d]['total']}千m3 {rows[d]['rate']}% / {len(rows)}日分")

if __name__ == "__main__":
    try:
        main()
    except Problem as e:
        sys.exit(f"::error::{e}")
