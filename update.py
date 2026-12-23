"""資源エネルギー庁の速報PDFから読み取った数字を public/data.csv に足す。
おかしな点があれば何も書かずに失敗で終わる。
PDF: https://www.enecho.meti.go.jp/statistics/petroleum_and_lpgas/pl001/pdf-oil-res/oil_daily.pdf"""
import csv, datetime as dt, sys
from pathlib import Path

CSV = Path(__file__).parent / "public" / "data.csv"
HEAD = ["date", "total", "national", "private", "joint"]
STALE_DAYS = 7    # 公表は3日遅れが普通。これより古ければ更新が止まっている
MAX_JUMP = 20     # 1日で合計がこれより動いたら読み間違いを疑う

class Problem(Exception):
    pass

def check(rows, today):
    days = sorted(rows)
    for d in days:
        total, *parts = rows[d]
        if abs(total - sum(parts)) > 2 or not 0 < total < 400:
            raise Problem(f"{d} の合計と内訳が合わない: {rows[d]}")
    for a, b in zip(days, days[1:]):
        if abs(rows[b][0] - rows[a][0]) > MAX_JUMP * (b - a).days:
            raise Problem(f"{a}→{b} の変化が大きすぎる")
    if days[-1] > today:
        raise Problem(f"未来の日付がある: {days[-1]}")

def load():
    with CSV.open() as f:
        return {dt.date.fromisoformat(r["date"]): tuple(int(r[k]) for k in HEAD[1:])
                for r in csv.DictReader(f)}

def merge(old, new, today):
    if max(new) < max(old):
        raise Problem("足す数字の最新日が手元のデータより古い")
    rows = {**old, **new}      # 過去の値が訂正されたらPDFに合わせる
    check(rows, today)
    return rows

def save(old, new, today):
    rows = merge(old, new, today)
    out = [",".join(HEAD)] + [",".join(map(str, (d, *rows[d]))) for d in sorted(rows)]
    CSV.write_text("\n".join(out) + "\n")
    fixed = [str(d) for d in old if rows[d] != old[d]]
    print(f"最新 {max(rows)} 合計{rows[max(rows)][0]}日分 / 追加{len(rows)-len(old)}件 / 訂正{fixed}")

def main(argv):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    old = load()
    if argv == ["check"]:                       # 見張り：形が正しく、古くないか
        check(old, today)
        if (today - max(old)).days > STALE_DAYS:
            raise Problem(f"最新が {max(old)} のまま。更新か公表が止まっている")
        print(f"OK 最新 {max(old)} 合計{old[max(old)][0]}日分")
    elif len(argv) > 1 and argv[0] == "add":    # add 時点,合計,国家,民間,共同 ...
        new = {}
        for a in argv[1:]:
            d, *v = a.split(",")
            if len(v) != 4:
                raise Problem(f"項目の数が違う: {a}")
            new[dt.date.fromisoformat(d)] = tuple(map(int, v))
        save(old, new, today)
    else:
        sys.exit("使い方: update.py check | update.py add 2026-12-20,合計,国家,民間,共同 ...")

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(f"::error::{e}")
