"""page.html に base.css と4つのCSVを入れて1枚のHTMLにする。python3 build.py 出力先 [proto]"""
import sys
from pathlib import Path
H = Path(__file__).parent
R = lambda f: (H / f).read_text().strip()
body = lambda f: "\n".join(R(f).split("\n")[1:])
last = body("data.csv").split("\n")[-1].split(",")
area = body("area.csv").split("\n")[-1]
desc = f"日本のごみの埋立地は、いまのペースならあと{last[5]}年で満杯（{last[0]}年度末）。残りの容量、10年の推移、都道府県ごとの残りを絵で見られる非公式サイト。"
out = R("page.html")
for k, v in {"/*BASE*/": R("base.css"), "/*DATA*/": body("data.csv"), "/*PREF*/": body("pref.csv"), "/*DESC*/": desc, "/*YEARS*/": last[5],
             "/*MISC*/": body("misc.csv"), "/*AREA*/": area, "/*PRESS*/": area.split(",")[-1], "/*PR*/": str(int(area[:4]) - 2018), "/*R*/": str(int(last[0]) - 2018)}.items():
    assert out.count(k) == (2 if k == "/*R*/" else 1), k
    out = out.replace(k, v)
if "proto" in sys.argv:
    out = out.replace("<!--PROTO-->", '<div class="proto">試作。まだ公開していません</div>')
    out = out.replace("</title>", '</title>\n<meta name="claude:search" content="日本のごみの埋立地があと何年で満杯になるかを、ごみ袋で埋まった穴の絵で見せるページの試作。10年の推移、ごみの量を変える計算、都道府県ごとの残りがある。">', 1)
    for p in ("/", "/world/", "/gaika/"):
        out = out.replace(f'<a href="{p}">', f'<a href="https://bichikun.com{p}">')
else:
    out = out.replace("<!--PROTO-->\n", "")
Path(sys.argv[1]).write_text(out + "\n")
