"""環境省「日本の廃棄物処理」のPDFから埋立地の数字を取り、data.csv / pref.csv / misc.csv を作り直す

公表は年1回（3月末ごろに前の年度の分）。新しい年度のPDFがなければ、いまの年度を読みなおす（あとからの訂正を拾うため）。
読めない・計算が合わない・新しい年度が6月末を過ぎても出ないときは失敗する。
area.csv（首都圏などの年数）は報道発表にしかないので手で足す。ページには何年度の数字かを出している。
使い方: python3 gomi/update.py [年度]   pdftotext（poppler-utils と poppler-data）が必要
"""
import csv, datetime, re, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
URL = "https://www.env.go.jp/recycle/waste_tech/ippan/r{}/data/disposal.pdf"
SG = .8163  # 埋めたごみ1m3あたりの重さ（トン）。環境省の計算と同じ
num = lambda s: float(s.replace(",", ""))
read = lambda f: list(csv.reader(open(HERE / f, encoding="utf-8")))


def text(year):
    """その年度のPDFを文字にする。まだ公表されていなければ None"""
    try:
        with urllib.request.urlopen(URL.format(year - 2018), timeout=90) as r:
            pdf = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    assert pdf[:4] == b"%PDF", "PDFではないものが返ってきた"
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, check=True).stdout.decode()


def one(pattern, s, what):
    m = re.search(pattern, s, re.S)
    assert m, f"{what}が見つからない"
    return m


def parse(t, year, places):
    N = r"([\d,]+)"
    # 残余年数の表（10年分）
    sites = {}
    for e, y, v in re.findall(r"^ *([HR])(\d+) +((?:[\d,]+ +){8}\d+\.\d) *$", t, re.M):
        v = v.split()
        sites[int(y) + (1988 if e == "H" else 2018)] = [v[4], v[6], v[7], v[8]]
    years = sorted(sites)
    assert years == list(range(year - 9, year + 1)), f"残余年数の表の年度がおかしい: {years}"
    private = one(rf"（民間） +(?:{N} +){{8}}\d+\.\d", t, "民間の行").group(0).split()[-2]
    # 最終処分量の表（災害廃棄物を除く上の段）
    a = t.index("中間処理後最終処分量")
    table = t[t.rindex("\n区分", 0, a):t.index("（１）最終処分量と", a)]
    rows = [l.split() for l in table.split("\n")]
    tens = [[x for x in r if re.fullmatch(r"[\d,]+", x)] for r in rows]
    tens = [r for r in tens if len(r) == 10]
    mid = tens[0]
    put = next(r for r in tens if all(abs(num(sites[y][2]) / num(v) * SG - float(sites[y][3])) < .06 for y, v in zip(years, r)))
    day = one(r"１人１日当たりの最終処分量 +((?:\d+ +){9}\d+)", table, "1人1日の最終処分量").group(1).split()[-1]
    out = one(r"1人1日当たりのごみ排出量 +((?:\d+ +){9}\d+)", t, "1人1日の排出量").group(1).split()[-1]
    each = one(r"1人当たりの残余容量\s+3? *((?:\d\.\d\d +){9}\d\.\d\d)", t, "1人当たりの残余容量").group(1).split()[-1]
    # 都道府県の表。合計欄は行の最後の4つ
    p = t[t.rindex("最終処分場（市町村・事務組合設置分）の整備状況"):]
    pref = []
    for name, *_, c, r in places:
        v = one(rf"^ *{name} +((?:[\d,]+ +){{19}}[\d,]+) *$".replace("^", r"(?m:^)").replace("$", r"(?m:$)"), p, name).group(1).split()
        pref.append([name, v[16], v[18], v[19], c, r])
    for i, whole in ((1, sites[year][0]), (2, sites[year][1]), (3, sites[year][2])):
        total = sum(num(q[i]) for q in pref)
        assert abs(total - num(whole)) <= 25, f"都道府県の合計 {total} が全国 {whole} と合わない"
    data = [[y, sites[y][0], sites[y][1], sites[y][2], v, sites[y][3]] for y, v in zip(years, put)]
    return data, pref, [[year, day, out, each, mid[-1], private]]


def save(f, rows):
    rows = [[str(x).replace(",", "") for x in r] for r in rows]
    (HERE / f).write_text("\n".join(",".join(r) for r in rows) + "\n", encoding="utf-8")


old, pref = read("data.csv"), read("pref.csv")
last = int(old[-1][0])
year = int(sys.argv[1]) if len(sys.argv) > 1 else last + 1
t = text(year)
if t is None:
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    assert today <= datetime.date(last + 3, 6, 30) or len(sys.argv) > 1, f"{year}年度の数字が6月末を過ぎても出ていない。公表場所が変わったかも"
    print(f"{year}年度の公表はまだ")
    year = last
    t = text(year)
    assert t, f"{year}年度のPDFがなくなった"
data, places, misc = parse(t, year, pref[1:])
keep = [r for r in old[1:] if int(r[0]) < int(data[0][0])]
save("data.csv", [old[0], *keep, *data])
save("pref.csv", [pref[0], *places])
save("misc.csv", [read("misc.csv")[0], *misc])
print(f"{year}年度: 残り{data[-1][3]}千m3、{data[-1][5]}年")
