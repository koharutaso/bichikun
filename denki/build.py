"""電気のページ（まだ試作）を組み立てる。CSVは広域予備率Web公表システムの「広域予備率ブロック情報(翌日・当日)」
  python3 denki/build.py 出力先 日付=CSV[@時刻] ...     例: out.html 2026-12-26=a.csv 2026-07-22=b.csv@17:00
時刻を書かなければ、CSVの1行目にある更新時刻を「いま」にする"""
import csv, datetime as dt, json, re, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parent))
import hitokoto
AREAS = "北海道 東北 東京 中部 北陸 関西 中国 四国 九州 沖縄".split()

def read(path, day):
    """その日の、地域ごとの広域予備率48こ（30分ずつ）と、更新時刻"""
    rows = list(csv.reader(Path(path).open(encoding="utf-8-sig")))
    up = re.fullmatch(r"(\d{4}/\d\d/\d\d \d\d:\d\d) UPDATE", rows[0][0])
    if not up or rows[1][:4] != ["対象年月日", "時刻", "ブロックNo", "エリア名"] or rows[1][7] != "広域予備率(%)":
        raise ValueError("CSVの形が変わった")
    slots = [f"{(i + 1) // 2:02}:{(i + 1) % 2 * 30:02}" for i in range(48)]     # こまの終わりの時刻
    got = {(r[3], r[1]): float(r[7]) for r in rows[2:] if r[0] == day.replace("-", "/")}
    v = [[got[a, s] for s in slots] for a in AREAS]      # 1つでも欠けていれば止まる
    if len(got) != 480 or not all(-50 < x < 500 for a in v for x in a):
        raise ValueError("数字がおかしい")
    return v, dt.datetime.strptime(up[1], "%Y/%m/%d %H:%M")

def main(out, *args):
    data = []
    for a in args:
        day, path = a.split("=", 1)
        path, _, at = path.partition("@")
        v, up = read(path, day)
        h, m = map(int, at.split(":")) if at else (up.hour, up.minute)
        data.append({"date": day, "now": h * 2 + m // 30, "up": "" if at else f"{up:%H:%M}", "v": v})
    src = {p: (H.parent / p / "page.html").read_text() for p in ("gas", "kaikyo")}
    links = re.search(r'<div class="links">.*?</div>', src["gas"], re.S)[0]      # 下のボタンは天然ガスのページと同じものに、天然ガスを足す
    links = links.replace("</a>", "</a>" + re.search(r'<a href="/gas/".*?</a>', src["kaikyo"], re.S)[0], 1)
    chips = "".join(f'<button aria-pressed="{str(not i).lower()}">{t}</button>' for i, t in enumerate(["今日", "少なかった日"][:len(data)]))
    page = (H / "page.html").read_text()
    for a, b in {"/*BASE*/": (H.parent / "gas/base.css").read_text().strip(), "/*ANS*/": hitokoto.CSS, "/*LINKS*/": links, "/*DATA*/": json.dumps(data, separators=(",", ":")),
                 "/*PROTO*/": f'<div class="proto">試作。数字は本物、更新は止めてあります<div class="chips" style="justify-content:center;margin-top:6px">{chips}</div></div><style>.proto .chips button{{border-color:#fff}}.proto .chips button[aria-pressed=true]{{background:#fff;color:var(--ink)}}</style>'}.items():
        assert page.count(a) == 1, a
        page = page.replace(a, b)
    # 試作だけの説明
    page = page.replace("</title>", '</title><meta name="claude:search" content="日本の10の地域の電気のよゆう（予備率）を、電球の顔と色で見せるページの試作。地域をタップすると、30分ごとのグラフが出る。">', 1)
    Path(out).write_text(page)

if __name__ == "__main__":
    main(*sys.argv[1:])
