"""農水省の食糧部会の一覧を見て、まだページに反映していない新しい会議を探す。
  python3 kome/update.py new    新しい会議のURLと資料を表示する（毎週、これを見て stock.csv と now.json を直す）
  python3 kome/update.py check  反映が2週間止まっている、在庫の数字が古い、一覧が読めないときに失敗する（毎日）
読み終えた会議は、備蓄米の数字がなくても meetings.txt に足す。"""
import datetime as dt, re, sys, time, urllib.request
from pathlib import Path
from urllib.parse import urljoin
HERE = Path(__file__).parent
INDEX = "https://www.maff.go.jp/j/council/seisaku/syokuryo/index.html"

def text(url):
    for i in range(3):      # 一時的な不調なら、少し待ってやり直す
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except OSError as e:
            if i == 2:
                sys.exit(f"::error::{url} を読めない: {e}")
            time.sleep(30)

def links(url):
    return [(urljoin(url, u.strip()), re.sub(r"<[^>]*>|\s+", "", x)) for u, x in re.findall(r'<a\s[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', text(url), re.S)]

def meetings():
    for u, x in links(INDEX):
        if m := re.match(r"第(\d+)回（令和(\d+)年(\d+)月(\d+)日", x):
            yield u, int(m[1]), dt.date(2018 + int(m[2]), int(m[3]), int(m[4]))

today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
found = list(meetings())
if len(found) < 5:
    sys.exit("::error::会議の一覧を読み取れない。ページの形が変わったかもしれない")
done = set((HERE / "meetings.txt").read_text().split())
newest = max(n for u, n, d in found if u in done)
new = [q for q in found if q[1] > newest]
year = int((HERE / "stock.csv").read_text().split()[-1].split(",")[0])
if sys.argv[1:] == ["new"]:
    for u, n, d in new:
        print(f"第{n}回 {d} {u}")
        for v, x in links(u):
            if ".pdf" in v.lower():
                print("   ", x, v)
    print(f"新しい会議 {len(new)}件。在庫の最新は{year}年6月末")
elif sys.argv[1:] == ["check"]:
    late = [f"第{n}回（{d}）" for u, n, d in new if (today - d).days > 14]
    if late:
        sys.exit(f"::error::{'、'.join(late)} の資料がまだページに反映されていない")
    if today > dt.date(year + 1, 10, 31):      # 6月末の数字は7月から10月の会議で出る
        sys.exit(f"::error::在庫の数字が{year}年6月末のまま")
    print(f"会議 {len(found)}件を確認。まだ反映していないもの {len(new)}件")
else:
    sys.exit(__doc__)
