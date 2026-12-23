"""資源エネルギー庁の速報PDFを読み、public/data.csv を更新する。
おかしな点があれば何も書かずに失敗で終わる（GitHubから失敗メールが届く）。"""
import csv, datetime as dt, io, re, sys, unicodedata, urllib.request
from pathlib import Path

URL = "https://www.enecho.meti.go.jp/statistics/petroleum_and_lpgas/pl001/pdf-oil-res/oil_daily.pdf"
CSV = Path(__file__).parent / "public" / "data.csv"
HEAD = ["date", "total", "national", "private", "joint"]
STALE_DAYS = 10   # 最新の時点がこれより古ければ、公表が止まったとみなす
MAX_JUMP = 20     # 1日で合計がこれより動いたら読み間違いを疑う

class Problem(Exception):
    pass

BLOCK = re.compile(
    r"令和(\d+)年(\d+)月(\d+)日\((\d+)月(\d+)日時点\)備蓄日数"
    r"国家備蓄(\d+)日分民間備蓄(\d+)日分産油国共同備蓄(\d+)日分合計(\d+)日分")

def parse(text):
    t = re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))
    heads = len(re.findall(r"月\d+日時点\)", t))
    rows = {}
    for m in BLOCK.finditer(t):
        era, pm, _, m_, d_, nat, pri, joint, total = map(int, m.groups())
        year = 2018 + era - (1 if m_ > pm else 0)   # 1月公表・12月時点は前年
        rows[dt.date(year, m_, d_)] = (total, nat, pri, joint)
    if not rows:
        raise Problem("PDFから数字を1件も読み取れない（書式が変わった可能性）")
    if len(rows) < heads * 0.95:
        raise Problem(f"見出し{heads}件に対し{len(rows)}件しか読めない")
    return rows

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
    if (today - days[-1]).days > STALE_DAYS:
        raise Problem(f"最新が {days[-1]} のまま。公表が止まった可能性")

def load():
    with CSV.open() as f:
        return {dt.date.fromisoformat(r["date"]): tuple(int(r[k]) for k in HEAD[1:])
                for r in csv.DictReader(f)}

def merge(old, new, today):
    if max(new) < max(old):
        raise Problem("PDFの最新日が手元のデータより古い")
    rows = {**old, **new}      # 過去の値が訂正されたらPDFに合わせる
    check(rows, today)
    return rows

def main():
    from pypdf import PdfReader
    req = urllib.request.Request(URL, headers={"User-Agent": "sekiyu-bichikun/1.0"})
    data = urllib.request.urlopen(req, timeout=60).read()
    text = "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    old = load()
    rows = merge(old, parse(text), today)
    out = [",".join(HEAD)] + [",".join(map(str, (d, *rows[d]))) for d in sorted(rows)]
    CSV.write_text("\n".join(out) + "\n")
    fixed = [str(d) for d in old if rows[d] != old[d]]
    print(f"最新 {max(rows)} 合計{rows[max(rows)][0]}日分 / 追加{len(rows)-len(old)}件 / 訂正{fixed}")

if __name__ == "__main__":
    try:
        main()
    except Problem as e:
        sys.exit(f"::error::{e}")
