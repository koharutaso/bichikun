"""財務省の「予備費使用」のPDFを読み、国の予備費の残りと使い道をCSVにする。
おかしな点があれば何も書かずに失敗で終わる。毎日動かしてよい。poppler の pdftotext を使う。
  decisions.csv  決定ごとの、予算額・これまでに使った額・今回・残り（千円）
  items.csv      決定ごとの使い道（千円）
  budgets.csv    予算が成立した日と、その時点の予備費の予算額（千円）。手で足す"""
import csv, datetime as dt, re, subprocess, sys, tempfile, time, unicodedata, urllib.request
from pathlib import Path
B = "https://www.mof.go.jp/policy/budget/budger_workflow/budget/"
FIRST = 2024            # これより前の年度は、財務省のサイトに同じ形のページがない
KINDS = {"一般会計予備費使用": "一般", "一般会計中東情勢等対応予備費使用": "中東",
         "一般会計原油価格・物価高騰対策及び賃上げ促進環境整備対応予備費使用": "物価"}
LINK = re.compile(r'<a [^>]*href="([^"]*?([^"/]+kettei\.pdf))"[^>]*>(.*?)</a>', re.S)
HEAD = re.compile(r".+所管$|皇室費$|災害関係経費$|一般経費$")
SUMS = {"予備費予算額": "budget", "前回までの使用累計額": "before", "今回使用額": "used", "差引残額": "left"}

class Problem(Exception):
    pass

def get(url):
    for i in range(3):      # 一時的な不調なら、少し待ってやり直す
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except OSError as e:
            err = e
        if i < 2:
            time.sleep(20)
    raise Problem(f"{url} を読めない: {err}")

norm = lambda s: re.sub(r"\s", "", unicodedata.normalize("NFKC", s))

def links(year):
    """その年度のページにある、一般会計の予備費使用のPDF"""
    for name in ("index.html", f"fy{year}.html"):
        raw = get(f"{B}fy{year}/{name}")
        html = raw.decode("utf-8-sig", "replace") if raw else ""
        out = {}
        for _, f, label in LINK.findall(html):
            m = re.match(r"令和\d+年度(.+?)\((閣議決定|財務大臣決定)\)", norm(re.sub("<[^>]+>", "", label)))
            if not m or m[1].startswith("特別会計"):
                continue
            if m[1] not in KINDS:
                raise Problem(f"{year}年度に知らない予備費がある: {m[1]}")
            out[f"{B}fy{year}/{f}"] = KINDS[m[1]], m[2]
        if out:
            return out
    return {}

def text(pdf):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as t:
        t.write(pdf)
        t.flush()
        return subprocess.run(["pdftotext", "-layout", t.name, "-"], capture_output=True, check=True, text=True).stdout

def read(txt, url):
    """1つの決定を読む。使い道の合計と、残りの引き算が合わなければ止める"""
    day, how, office, disaster, items, sums = None, None, "", 0, [], {}
    for line in txt.split("\n"):
        s = norm(line)
        if not s:
            continue
        if m := re.match(r"令和(\d+)年(\d+)月(\d+)日$", s):
            day = day or dt.date(2018 + int(m[1]), int(m[2]), int(m[3]))
            continue
        if s in ("閣議決定", "財務大臣決定"):
            how = s
            continue
        if not day or not how or s == "(参考)":
            continue
        m = re.match(r"(.*?)((?:\d{1,3}(?:,\d{3})+|\d{1,3}))(千円)?$", s)
        if m and m[1] in SUMS:
            sums[SUMS[m[1]]] = int(m[2].replace(",", ""))
        elif m and m[1] in ("計", "合計"):
            pass
        elif m and m[1]:
            items.append([office, m[1], int(m[2].replace(",", "")), disaster])
        elif HEAD.match(s):
            if s in ("災害関係経費", "一般経費"):
                disaster = int(s[0] == "災")
            else:
                office = s.removesuffix("所管")
        elif items and not sums:
            items[-1][1] += s       # 長い名前の2行目
        else:
            raise Problem(f"{url} に読めない行がある: {s}")
    if len(sums) != 4 or not items or not all(r[0] for r in items):
        raise Problem(f"{url} の形が変わった: {sums}")
    if sum(r[2] for r in items) != sums["used"] or sums["budget"] - sums["before"] - sums["used"] != sums["left"]:
        raise Problem(f"{url} の合計が合わない: {sums}")
    if bad := [r[1] for r in items if not re.search(r"経費$", r[1])]:
        raise Problem(f"{url} の使い道の名前が途切れている: {bad}")
    return day, how, items, sums

def main(here):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    fiscal = today.year - (today.month < 4)
    dec, its = [], []
    for y in range(FIRST, fiscal + 1):
        found = {}
        for url, (kind, how) in links(y).items():
            day, h, items, s = read(text(get(url) or b""), url)
            found.setdefault(kind, []).append((day, url, h, items, s))
        if y < fiscal and not found:
            raise Problem(f"{y}年度の予備費のPDFが1つも見つからない")
        for kind, rows in found.items():
            rows.sort(key=lambda r: r[0])
            for a, b in zip([None] + rows, rows):       # 前の決定とつながらなければ、抜けがある
                if b[4]["before"] != (a[4]["before"] + a[4]["used"] if a else 0):
                    raise Problem(f"{b[1]} の前に、読めていない決定がある")
            for day, url, h, items, s in rows:
                dec.append([y, day, kind, h, s["budget"], s["before"], s["used"], s["left"], url])
                its += [[y, day, kind, *r] for r in items]
    for name, head, rows in (("decisions", "year,date,kind,how,budget,before,used,left,url", dec), ("items", "year,date,kind,office,name,amount,disaster", its)):
        with open(here / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head.split(","))
            w.writerows(sorted(rows, key=lambda r: (r[1], r[2])))
    print(f"決定{len(dec)}件、使い道{len(its)}件。最新は{max(r[1] for r in dec)}")

if __name__ == "__main__":
    try:
        main(Path(__file__).parent)
    except Problem as e:
        sys.exit(f"::error::{e}")
