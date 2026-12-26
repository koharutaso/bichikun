"""page.html に base.css と4つのCSVを入れて public/gomi/index.html を作る"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hitokoto
H = Path(__file__).parent
OUT = H.parent / "public" / "gomi" / "index.html"
R = lambda f: (H / f).read_text().strip()
body = lambda f: "\n".join(R(f).split("\n")[1:])
rows = [l.split(",") for l in body("data.csv").split("\n")]
year, years, rest = int(rows[-1][0]), rows[-1][5], int(rows[-1][3])
diff = round(float(years) - float(rows[-2][5]), 1)
area = body("area.csv").split("\n")[-1].split(",")
# JavaScriptを動かさない検索ロボットなどにも見えるように、おもな数字はHTMLにも書いておく
lead = f"このままなら{int(year + 1.25 + float(years))}年ごろ。残りは{int(rest / 10 + .5):,}万m³。"
sun = f"1年前より<b>{abs(diff)}</b>{'年ちぢんだ' if diff < 0 else '年のびた'}" if diff else "1年前と<b>同じ</b>年数"
desc = f"日本のごみの埋立地（最終処分場）の残余年数は{years}年（{year}年度末）。{lead}10年の推移と、都道府県ごとの残りを絵で見られる非公式サイト。"
out = R("page.html")
for k, (n, v) in {"/*BASE*/": (1, R("base.css") + hitokoto.CSS), "/*ANS*/": (1, hitokoto.gomi(float(years))), "/*DATA*/": (1, body("data.csv")), "/*PREF*/": (1, body("pref.csv")), "/*MISC*/": (1, body("misc.csv")),
                  "/*AREA*/": (1, ",".join(area)), "/*DESC*/": (2, desc), "/*YEARS*/": (1, years), "/*LEAD*/": (1, lead), "/*SUN*/": (1, sun), "/*Y*/": (2, str(year)),
                  "/*PRESS*/": (1, area[-1]), "/*PR*/": (1, str(int(area[0]) - 2018)), "/*R*/": (2, str(year - 2018))}.items():
    assert out.count(k) == n, k
    out = out.replace(k, v)
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(out + "\n")
print(desc)
