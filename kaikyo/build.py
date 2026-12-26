"""page.html に base.css、weekly.csv、map.json（map.py で作る）を入れて public/kaikyo/index.html を作る。運営者情報 public/about/index.html も about.html から作る。石油の日数は public/data.csv の最新の値"""
import csv, datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
HERE = Path(__file__).parent
PUB = HERE.parent / "public"
ABOUT = False      # 運営者情報とお問い合わせフォーム（/about/）。送信の設定がすむまでは、ページもリンクも出さない
# PortWatchの番号、名前、どこにあるか。ならび順もこのまま
S = [(6, "ホルムズ海峡", "ペルシャ湾の出口。<wbr>イランの<wbr>すぐ南"), (5, "マラッカ海峡", "マレー半島と<wbr>スマトラ島の<wbr>あいだ"), (4, "バブ・エル・マンデブ海峡", "紅海の南の入口。<wbr>イエメンの<wbr>となり"),
     (1, "スエズ運河", "エジプトで、<wbr>地中海と紅海を<wbr>つなぐ"), (7, "喜望峰", "アフリカの南を<wbr>まわる道"), (2, "パナマ運河", "太平洋と大西洋を<wbr>つなぐ"),
     (11, "台湾海峡", "台湾と中国のあいだ"), (12, "対馬海峡", "九州と<wbr>朝鮮半島の<wbr>あいだ"), (13, "津軽海峡", "本州と北海道の<wbr>あいだ"),
     (3, "ボスポラス海峡", "黒海の出口。<wbr>トルコのイスタンブール"), (8, "ジブラルタル海峡", "地中海の西の入口。<wbr>スペインの<wbr>すぐ南"), (9, "ドーバー海峡", "イギリスと<wbr>フランスの<wbr>あいだ")]
R = lambda p: p.read_text().strip()
D = {}
for r in csv.DictReader((HERE / "weekly.csv").open()):
    D.setdefault(int(r["id"]), {})[r["monday"]] = int(r["total"]), int(r["tanker"])
W = sorted(D[6])
avg = lambda i, k: sum(v[k] for m, v in D[i].items() if m[:4] == "2025") / sum(m[:4] == "2025" for m in D[i])
data = [{"i": i, "n": n, "p": p, "a": [round(avg(i, 0), 1), round(avg(i, 1), 1)], "t": [D[i][m][0] for m in W[-52:]], "k": [D[i][m][1] for m in W[-52:]]} for i, n, p in S]
mon = dt.date.fromisoformat(W[-1])
end = mon + dt.timedelta(6)
span = f"{mon.month}月{mon.day}日〜{f'{end.month}月' if end.month != mon.month else ''}{end.day}日"
(now, tank), usual = D[6][W[-1]], avg(6, 0)
pct = round((now / usual - 1) * 100)
oil = R(PUB / "data.csv").split("\n")[-1].split(",")
row = lambda s: f"<tr><td>{s['n']}</td><td>{s['t'][-1]:,}<small>隻</small></td><td>{s['k'][-1]:,}<small>隻</small></td><td>{s['t'][-2]:,}<small>隻</small></td><td>{round(s['a'][0]):,}<small>隻</small></td></tr>"
desc = f"ホルムズ海峡を通った船は1週間で{now}隻（{end.year}年{span}）。ホルムズ、マラッカ、スエズなど世界の12か所の通行量を、週ごとの棒グラフでならべて見られる非公式サイト。"
out = R(HERE / "page.html")
for k, (n, v) in {"/*BASE*/": (1, R(HERE / "base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.kaikyo(usual)), "/*DATA*/": (1, json.dumps(data, ensure_ascii=False, separators=(",", ":"))), "/*MAP*/": (1, R(HERE / "map.json")), "/*WEEKS*/": (1, json.dumps(W[-52:], separators=(",", ":"))),
                  "/*DESC*/": (2, desc), "/*VER*/": (1, str(end)), "/*ASOF*/": (1, f"{end.year}年{span}<wbr>の1週間"), "/*WHEN*/": (1, f"{end.year}年{span}"), "/*BIG*/": (1, f"{now:,}"),
                  "/*DIFF*/": (1, f"<i>{'▼' if pct < 0 else '▲'}</i>{abs(pct)}%"), "/*ROWS*/": (1, "".join(map(row, data))), "/*OIL*/": (1, oil[1])}.items():
    assert out.count(k) == n, (k, out.count(k))
    out = out.replace(k, v)
about = R(HERE / "about.html").replace("/*BASE*/", R(HERE / "base.css"))      # 運営者情報。このページの一番下からだけリンクする
if not ABOUT:
    link = '\n<p><a href="/about/">運営者情報</a></p>'
    assert out.count(link) == 1
    out = out.replace(link, "")
if "--proto" in sys.argv:       # 試作の置き場所からも本番のページへ飛べるようにする
    out = out.replace('href="/', 'href="https://bichikun.com/')
    out = out.replace("</title>", '</title><meta name="claude:search" content="世界の海峡と運河12か所を1週間に通った船の数を、週ごとの棒グラフでならべて見せるページの試作。顔のついた大きなタンカーの絵、海峡の場所がわかる世界地図、いつもとの比べ、数字の一覧、日本の石油備蓄への案内がある。水色のポップな見た目。">', 1)
p = Path(sys.argv[-1]) if "--proto" in sys.argv else PUB / "kaikyo" / "index.html"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(out + "\n")
print(desc)
if ABOUT and "--proto" not in sys.argv:
    (PUB / "about").mkdir(exist_ok=True)
    (PUB / "about" / "index.html").write_text(about + "\n")
