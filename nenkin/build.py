"""page.html に base.css とCSVを入れて、1枚のページにする。使い方: build.py 出力先"""
import sys
from pathlib import Path
H = Path(__file__).parent
R = lambda f: (H / f).read_text().strip()
body = lambda f: "\n".join(R(f).split("\n")[1:])
q = body("quarters.csv").split("\n")[-1].split(",")
v = int(q[1])
desc = f"年金の積立金は{v // 10000}兆{v % 10000:,}億円（{int(q[0][:4])}年{int(q[0][5:])}月末）。年金の何年分か、毎年の運用のプラスとマイナス、中身の内訳を見られる非公式ページ。"
out = R("page.html")
for k, s in {"/*BASE*/": R("base.css"), "/*YEARS*/": body("years.csv"), "/*QUARTERS*/": body("quarters.csv"), "/*DESC*/": desc}.items():
    assert out.count(k) == 1, k
    out = out.replace(k, s)
Path(sys.argv[1]).write_text(out + "\n")
