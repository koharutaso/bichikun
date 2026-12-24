"""GPIFのサイトから「年金の積立金、あとどれくらい？」の数字を取る。
おかしな点があれば何も書かずに失敗で終わる。毎日動かしてよい（公表は3か月に1回）。
  quarters.csv 四半期末ごとの運用資産額、3か月の収益額、2001年度からの累積、中身（億円）。6・9・12月末は速報のページ、3月末は年度のエクセルから
  years.csv    年度末の運用資産額と中身、1年の収益額（億円）。毎年7月に出るエクセルから"""
import calendar, csv, datetime as dt, io, re, sys, time, unicodedata, urllib.request, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
B = "https://www.gpif.go.jp/operation/"
LATEST, LAST = B + "the-latest-results.html", B + "last-years-results.html"
KIND = ["国内債券", "外国債券", "国内株式", "外国株式"]
QH = "end,total,gain,cumulative,whole,dbond,fbond,dstock,fstock"
YH = "fy,total,dbond,fbond,dstock,fstock,short,gain"

class Problem(Exception):
    pass

def fetch(url):
    for i in range(3):      # 一時的な不調なら、少し待ってやり直す
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except OSError as e:
            if i == 2:
                raise Problem(f"{url} を読めない: {e}")
            time.sleep(30)

nfkc = lambda s: unicodedata.normalize("NFKC", s)
plain = lambda h: re.sub(r"\s+", "", nfkc(re.sub(r"<[^>]+>", " ", h))).replace("−", "-").replace("▲", "-")

def money(s):
    """「-5兆2,533億円」を億円の整数にする"""
    m = re.fullmatch(r"([+-]?)(?:(\d+)兆)?(?:([\d,]+)億)?円", s)
    if not m or not (m[2] or m[3]):
        raise Problem(f"金額が読めない: {s}")
    v = int(m[2] or 0) * 10000 + int((m[3] or "0").replace(",", ""))
    return -v if m[1] == "-" else v

def quarter(html):
    """速報のページから最新の四半期を読む。四半期の数字が載っていない時期（7月など）は None"""
    t, yen = plain(html), r"([+-]?(?:\d+兆)?(?:[\d,]+億)?円)"
    m = re.search(r"運用資産額(\d+兆(?:[\d,]+億)?円)\((\d{4})年度第([1-3])四半期末現在\)", t)
    if not m:
        if re.search(r"四半期末現在", t):
            raise Problem("四半期の数字の書き方が変わった")
        return None
    fy, n = int(m[2]), int(m[3])
    g, c = re.search(yen + r"\(期間収益額\)", t), re.search(yen + r"\(累積収益額\)", t)
    end = (fy, n * 3 + 3)
    tbl = re.search(r"\(%d年%d月末\)\(年金積立金全体\)(.*?)\(注1\)" % end, t)
    if not (g and c and tbl):
        raise Problem("収益額か中身の表が読めない")
    v = []
    for k in KIND + ["合計"]:
        x = re.search(k + r"((?:\d{1,3},)+\d{3})(?=\d{1,3}\.\d\d%)", tbl[1])
        if not x:
            raise Problem(f"{k} の金額が読めない")
        v.append(int(x[1].replace(",", "")))
    total = money(m[1])
    return f"{end[0]}-{end[1]:02}", [total, money(g[1]), money(c[1]), v[4], *v[:4]]

def sheet(raw):
    """エクセルの1枚目を {(行, 列): 文字} にする。ふりがなは読まない"""
    N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(io.BytesIO(raw))
    words = ["".join(t.text or "" for p in (N + "t", N + "r/" + N + "t") for t in s.findall(p)) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    out = {}
    for c in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(N + "c"):
        v = c.find(N + "v")
        if v is not None and v.text:
            a = re.match(r"([A-Z]+)(\d+)", c.get("r"))
            col = 0
            for x in a[1]:
                col = col * 26 + ord(x) - 64
            out[int(a[2]), col] = re.sub(r"\s+", "", nfkc(words[int(v.text)] if c.get("t") == "s" else v.text))
    return out

def table(cells, head):
    """年度の見出しの下を読んで {年度: {行の名前: 金額}} にする。同じ名前の行は最初のものだけ"""
    out, cols = {}, {}
    for r in range(1, max(k[0] for k in cells) + 1):
        row = {c: v for (q, c), v in cells.items() if q == r}
        h = {c: int(m[1]) for c, v in row.items() if (m := re.match(head, v))}
        if h:
            cols = h
            continue
        name = next((v for c, v in sorted(row.items()) if not re.match(r"[-\d.,−]+$", v)), None)
        for c, y in cols.items():
            if name and re.fullmatch(r"-?\d+(\.\d+)?(E[+-]?\d+)?", row.get(c, "")):
                out.setdefault(y, {}).setdefault(name, round(float(row[c])))
    return out

def years(html):
    """年度のエクセル2本から、2001年度からの数字を全部読む"""
    links = {}
    for u, s in re.findall(r'<a[^>]+href="([^"]+\.xlsx)"[^>]*>(.*?)</a>', html, re.S):
        links[plain(s).split("[")[0]] = urllib.request.urljoin(LAST, u)
    if "収益額" not in links or "運用資産額・資産構成割合" not in links:
        return None
    a = table(sheet(fetch(links["運用資産額・資産構成割合"])), r"(\d{4})年度末")
    g = table(sheet(fetch(links["収益額"])), r"(\d{4})年度$")
    ks = sorted(a)
    if not ks or ks != list(range(2001, ks[-1] + 1)) or any(y not in g or "収益額" not in g[y] for y in ks):
        raise Problem(f"年度が抜けている: {ks} / {sorted(g)}")
    out = {}
    for y in ks:
        v = [a[y].get(k) for k in ["合計"] + KIND] + [a[y].get("短期資産", 0)]
        if None in v or abs(v[0] - sum(v[1:])) > 5:
            raise Problem(f"{y}年度の合計と中身が合わない: {v}")
        out[y] = v + [g[y]["収益額"]]
    return out

def read(p):
    return {r[0]: [int(v) for v in r[1:]] for r in list(csv.reader(p.open()))[1:]}

def main(here):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    qs, ys = read(here / "quarters.csv"), {int(k): v for k, v in read(here / "years.csv").items()}
    latest, last = (fetch(u).decode("utf-8") for u in (LATEST, LAST))
    found = [y for y in (years(latest), years(last)) if y]
    if not found:
        raise Problem("年度のエクセルが見つからない")
    new = max(found, key=max)
    if max(new) < max(ys):
        raise Problem(f"年度の数字が {max(new)} までしかない")
    y = max(new)
    end = f"{y + 1}-03"
    if y > max(ys) and end not in qs:       # 3月末は、1年の収益額から3回分の速報を引いて最後の3か月を出す
        part = [qs.get(k) for k in (f"{y}-06", f"{y}-09", f"{y}-12")]
        if None in part:
            raise Problem(f"{y}年度の速報がそろっていない")
        v = new[y]
        qs[end] = [v[0], v[6] - sum(p[1] for p in part), sum(r[6] for r in new.values()), v[0], v[1] + v[5], *v[2:5]]
    if q := quarter(latest):
        if q[0] < max(qs):
            print(f"速報のページは {q[0]} のまま")
        qs[q[0]] = q[1]
    ks = sorted(qs)
    for k in ks:
        t, g, c, w, *v = qs[k]
        if abs(w - sum(v)) > 5 or not 0 <= w - t < 150000 or not 1e6 < t < 1e7:
            raise Problem(f"{k} の合計と中身が合わない: {qs[k]}")
    for a, b in zip(ks, ks[1:]):
        gap = (int(b[:4]) - int(a[:4])) * 12 + int(b[5:]) - int(a[5:])
        if gap != 3:
            raise Problem(f"{a} と {b} の間の四半期が抜けている")
        if abs(qs[b][0] / qs[a][0] - 1) > .25 or abs(qs[a][2] + qs[b][1] - qs[b][2]) > 5000:
            raise Problem(f"{b} の動きが、前の四半期とつながらない: {qs[a]} / {qs[b]}")
    n = ks[-1]
    m = int(n[5:])
    old = (today - dt.date(int(n[:4]), m, calendar.monthrange(int(n[:4]), m)[1])).days
    if old > (200 if m == 12 else 145):     # 12月末の次は7月上旬、ほかは4か月と少しあとに次が出る
        raise Problem(f"{n} 末の数字のまま {old} 日たった。公表か取得が止まっている")
    for f, h, d in (("quarters.csv", QH, qs), ("years.csv", YH, new)):
        (here / f).write_text(h + "\n" + "".join(f"{k},{','.join(map(str, d[k]))}\n" for k in sorted(d)))
    print(f"最新 {n} 末 {qs[n]} / 年度は {min(new)}〜{y}")

if __name__ == "__main__":
    try:
        main(Path(__file__).parent)
    except Problem as e:
        sys.exit(f"::error::{e}")
