"""財務省と税関のCSVから「外貨準備、あとどれくらい？」の数字を作る。
おかしな点があれば何も書かずに失敗で終わる。pdftotext（poppler）を使う。
外貨準備の公表はふだん翌月5〜8日、連休などで遅い月でも12日まで。8日に取り、まだの月だけ13日にもう一度取る。
  data.csv         外貨準備（月末、百万ドル）
  intervention.csv 円買い介入（月ごと、億円）
  imports.csv      輸入額（月ごと、百万円）
  rates.csv        月末をふくむ週に税関が公示する1ドルの円。その週のPDFから読んで、ためていく"""
import calendar, csv, datetime as dt, io, os, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
B = "https://www.mof.go.jp/policy/international_policy/reference/"
RES = B + "official_reserve_assets/historical.csv"
FXI = B + "feio/foreign_exchange_intervention_operations.csv"
C = "https://www.customs.go.jp/"
IMP = C + "toukei/suii/html/data/d41ma.csv"
RATE = C + "tetsuzuki/kawase/"
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}

class Problem(Exception):
    pass

def raw(url):
    for i in range(3):      # 一時的な不調なら、少し待ってやり直す
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except OSError as e:
            if i == 2:
                raise Problem(f"{url} を読めない: {e}")
            time.sleep(30)

def text(url):
    b = raw(url)
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp932", "replace")

def get(url):
    return list(csv.reader(io.StringIO(text(url))))

num = lambda s: float(s.replace(",", "") or 0)

ERA = re.compile(r"(平成|令和)(元|\d+)年$")

def months(rows, col_m):
    """年は1月などにしか書かれていないので、前の行から引き継ぐ。西暦は抜けている年があるため和暦で読む"""
    y = None
    for r in rows:
        if len(r) <= col_m:
            continue
        m = MON.get(r[col_m].strip()[:3])
        if e := ERA.match(r[0].strip()):
            y = (1988 if e[1] == "平成" else 2018) + (1 if e[2] == "元" else int(e[2]))
        if m and y:
            yield y, m, r

def reserves(rows):
    out = {}
    for y, m, r in months(rows, 3):
        t, fx, sec, dep, imf, sdr, gold, oth = (num(r[i]) for i in (4, 5, 6, 8, 14, 15, 16, 18))
        if abs(fx - sec - dep) > 3 or abs(t - fx - imf - sdr - gold - oth) > 3:
            raise Problem(f"{y}-{m:02} の合計と内訳が合わない: {t, fx, sec, dep, imf, sdr, gold, oth}")
        if (y, m) in out:
            raise Problem(f"{y}-{m:02} が2回ある")
        out[y, m] = tuple(int(v) for v in (t, sec, dep, gold))
    k = sorted(out)
    if not k or k[0] != (2000, 4) or len(k) != (k[-1][0] - 2000) * 12 + k[-1][1] - 3:
        raise Problem("月が抜けている")
    for a, b in zip(k, k[1:]):
        if abs(out[b][0] / out[a][0] - 1) > .25:
            raise Problem(f"{b} の変化が大きすぎる")
    return out

def yen_buying(rows):
    """円買い介入を月ごとに合計する。四半期の合計行と突き合わせて読み落としを防ぐ"""
    out, y, m, part, n = {}, None, None, 0, 0
    for r in rows:
        if len(r) < 8:
            continue
        if e := ERA.match(r[0].strip()):
            y = (1988 if e[1] == "平成" else 2018) + (1 if e[2] == "元" else int(e[2]))
        if r[0].strip().endswith("期計"):
            if abs(part - num(r[6])) > n + 1:
                raise Problem(f"{r[0]} の合計が合わない: {part} / {r[6]}")
            part = n = 0
        elif "買い" in r[7] and "売り" in r[7]:
            m = MON.get(r[4].strip()[:3], m)
            v = int(num(r[6]))
            part, n = part + v, n + 1
            if "円買い" in r[7]:
                out[y, m] = out.get((y, m), 0) + v
    if not out:
        raise Problem("介入の行が読めない")
    return out

def imports(rows):
    """まだ公表されていない月は0で入っているので除く"""
    out = {}
    for r in rows:
        if len(r) > 2 and (m := re.match(r"(\d{4})/(\d\d)$", r[0].strip())) and num(r[2]) > 0:
            out[int(m[1]), int(m[2])] = round(num(r[2]) / 1000)
    k = sorted(out)[-24:]
    if len(k) < 24 or any((b[0] * 12 + b[1]) - (a[0] * 12 + a[1]) != 1 for a, b in zip(k, k[1:])):
        raise Problem("輸入額の月が抜けている")
    if any(not 3e6 < out[q] < 4e7 for q in k):
        raise Problem("輸入額の桁がおかしい")
    return {q: out[q] for q in k}

def month_end_rate(y, m):
    """その月の末日をふくむ週の公示(PDF)から、1ドルの円を読む"""
    end = f"{y}{m:02}{calendar.monthrange(y, m)[1]}"
    pdf = [u for u, a, b in re.findall(r'href="([^"]*kouji-rate(\d{8})-(\d{8})[^"]*\.pdf)"', text(RATE + "index.htm")) if a <= end <= b]
    if not pdf:
        raise Problem(f"{y}-{m:02} 月末の為替のPDFが見つからない")
    t = subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw(urllib.parse.urljoin(RATE + "index.htm", pdf[-1])), capture_output=True, check=True).stdout.decode()
    usd = {float(v) for v in re.findall(r"\bUSD\b\D*(\d+\.\d+)", t)}
    if len(usd) != 1 or not 50 < min(usd) < 400:
        raise Problem(f"{y}-{m:02} 月末の為替が読めない: {usd}")
    return usd.pop()

def main(here):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    prev = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    have = (here / "data.csv").read_text().strip().split("\n")[-1][:7]
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and have == f"{prev[0]}-{prev[1]:02}":
        return print(f"{have} はもう取れている")
    p = here / "rates.csv"
    rates = {}
    if p.exists():
        for r in list(csv.reader(p.open()))[1:]:
            rates[tuple(map(int, r[0].split("-")))] = float(r[1])
    res, fx, imp = reserves(get(RES)), yen_buying(get(FXI)), imports(get(IMP))
    last = max(res)
    late = (prev[0] * 12 + prev[1]) - (last[0] * 12 + last[1])
    if late > (today.day < 13):
        raise Problem(f"外貨準備が {last} のまま。公表か取得が止まっている")
    gap = (last[0] * 12 + last[1]) - (max(imp)[0] * 12 + max(imp)[1])
    if gap > 2:
        raise Problem(f"輸入額が {max(imp)} のまま")
    if last not in rates:
        rates[last] = month_end_rate(*last)
    for name, head, d in [("data", "month,total,securities,deposits,gold", res), ("intervention", "month,oku_yen", fx),
                          ("imports", "month,million_yen", imp), ("rates", "month,yen_per_dollar", rates)]:
        rows = (f"{y}-{m:02}," + (",".join(map(str, v)) if isinstance(v, tuple) else str(v)) for (y, m), v in sorted(d.items()))
        (here / f"{name}.csv").write_text(head + "\n" + "\n".join(rows) + "\n")
    use = [v for k, v in sorted(imp.items()) if k <= last][-12:]
    yen = res[last][0] * rates[last]
    print(f"外貨準備 {last} {res[last][0]} / 介入 {len(fx)}か月 最新{max(fx)} / 輸入 最新{max(imp)} {imp[max(imp)]} / 為替 {rates[last]}円 / 輸入の{yen / (sum(use) / 12):.2f}か月分")

if __name__ == "__main__":
    try:
        main(Path(__file__).parent)
    except Problem as e:
        sys.exit(f"::error::{e}")
