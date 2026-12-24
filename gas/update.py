"""資源エネルギー庁のPDFから読み取った数字を、gas/ のCSVに足す。おかしな点があれば何も書かずに失敗で終わる。
PDF: https://www.enecho.meti.go.jp/category/electricity_and_gas/electricity_measures/pdf/denryoku_LNG_stock.pdf
  update.py week 2026-12-13=249 2026-12-20=244   週末在庫。PDFの表にある週を全部書く（前の週が訂正されることがある）
  update.py month 2026-12=250                    下のグラフの月末在庫。新しい月が出たら足す
  update.py avg 2027-01=205                      表の「過去平均」。新しい月が出たら足す
  update.py check                                形が正しく、古くないかを見る
単位は万トン。week month avg は1回にまとめて書いてもよい"""
import csv, datetime as dt, re, sys
from pathlib import Path
HERE = Path(__file__).parent
FILES = {"week": ("weekly.csv", "date,stock"), "month": ("monthly.csv", "month,stock"), "avg": ("average.csv", "month,average")}
STALE_DAYS = 21     # 公表は日曜の3日後が普通。年末年始は間があく
MAX_JUMP = 80       # 1週間でこれより動いたら、読み間違いを疑う

class Problem(Exception):
    pass

def load(k):
    with (HERE / FILES[k][0]).open() as f:
        return {a: int(b) for a, b in list(csv.reader(f))[1:]}

def check(d, today):
    for k, rows in d.items():
        for a, v in rows.items():
            if not re.fullmatch(r"\d{4}-\d\d-\d\d" if k == "week" else r"\d{4}-(0[1-9]|1[0-2])", a) or not 80 <= v <= 400:
                raise Problem(f"{k} の {a}={v} がおかしい")
    w = {dt.date.fromisoformat(a): v for a, v in sorted(d["week"].items())}
    days = list(w)
    if any(q.weekday() != 6 for q in days):
        raise Problem("日曜でない日がある")
    for a, b in zip(days, days[1:]):
        if (b - a).days != 7:
            raise Problem(f"{a} と {b} のあいだの週が抜けている")
        if abs(w[b] - w[a]) > MAX_JUMP:
            raise Problem(f"{a}→{b} の変化が大きすぎる: {w[a]} → {w[b]}")
    if days[-1] > today:
        raise Problem(f"未来の日付がある: {days[-1]}")
    m = [int(a[:4]) * 12 + int(a[5:]) for a in sorted(d["month"])]
    if m != list(range(m[0], m[0] + len(m))):
        raise Problem("月末在庫の月が抜けている")
    if max(d["month"]) > f"{today:%Y-%m}":
        raise Problem("未来の月がある")
    return days[-1]

def main(argv):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    old = {k: load(k) for k in FILES}
    if argv == ["check"]:
        last = check(old, today)
        if (today - last).days > STALE_DAYS:
            raise Problem(f"天然ガスの在庫の最新が {last} のまま。更新か公表が止まっている")
        return print(f"OK 最新 {last} {old['week'][str(last)]}万トン")
    new, k = {q: {} for q in FILES}, None
    for a in argv:
        if a in FILES:
            k = a
        elif k and (m := re.fullmatch(r"([\d-]+)=(\d+)", a)):
            new[k][m[1]] = int(m[2])
        else:
            sys.exit(__doc__)
    if not any(new.values()):
        sys.exit(__doc__)
    if new["week"] and max(new["week"]) < max(old["week"]):
        raise Problem("足す数字の最新の週が、手元のデータより古い")
    d = {q: {**old[q], **new[q]} for q in FILES}
    last = check(d, today)
    for q, (f, head) in FILES.items():
        (HERE / f).write_text(head + "\n" + "".join(f"{a},{v}\n" for a, v in sorted(d[q].items())))
        for a, v in sorted(new[q].items()):
            if old[q].get(a) != v:
                print(q, a, old[q].get(a, "なし"), "→", v)
    print(f"最新 {last} {d['week'][str(last)]}万トン")

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(f"::error::{e}")
