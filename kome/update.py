"""備蓄米のページの更新は年1回。例年7月末の食糧部会の資料に、6月末の在庫が出る。
  python3 kome/update.py list   7月からの会議と、その資料(PDF)を並べる。これを読んで stock.csv、now.json、page.html の文を直す
  python3 kome/update.py check  8月以降で、その年の6月末の数字がまだ入っていなければ失敗する"""
import datetime as dt, re, sys, urllib.request
from pathlib import Path
from urllib.parse import urljoin
HERE = Path(__file__).parent
INDEX = "https://www.maff.go.jp/j/council/seisaku/syokuryo/index.html"

def links(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        t = r.read().decode("utf-8", "replace")
    return [(urljoin(url, u.strip()), re.sub(r"<[^>]*>|\s+", "", x)) for u, x in re.findall(r'<a\s[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', t, re.S)]

today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
year = int((HERE / "stock.csv").read_text().split()[-1].split(",")[0])
if sys.argv[1:] == ["list"]:
    for u, x in links(INDEX):
        m = re.match(r"第\d+回（令和(\d+)年(\d+)月(\d+)日", x)
        if m and dt.date(2018 + int(m[1]), int(m[2]), int(m[3])) >= dt.date(year if today.year == year else year + 1, 7, 1):
            print(x, u)
            for v, y in links(u):
                if ".pdf" in v.lower():
                    print("   ", y, v)
elif sys.argv[1:] == ["check"]:
    if today >= dt.date(year + 1, 8, 1):
        sys.exit(f"::error::備蓄米のページの数字が{year}年6月末のまま。年1回の更新の時期なので、Claudeに「備蓄米のページを更新して」と頼む")
    print(f"在庫は{year}年6月末。次の更新は{year + 1}年8月")
else:
    sys.exit(__doc__)
