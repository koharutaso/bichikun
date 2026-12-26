"""「電気、いま足りてる？」（bichikun.com/denki）を組み立てる。見た目を直したときだけ動かす
  python3 denki/build.py
数字はここでは入れない。ページを開いたときに functions/denki/now.js（Cloudflareで動く）から読む"""
import sys
from pathlib import Path
H = Path(__file__).parent
R = H.parent
sys.path.insert(0, str(R))
import hitokoto
page = (H / "page.html").read_text()
for a, b in {"/*BASE*/": (R / "gas/base.css").read_text().strip(), "/*ANS*/": hitokoto.CSS}.items():
    assert page.count(a) == 1, a
    page = page.replace(a, b)
out = R / "public" / "denki" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(page)
print(len(page.encode()), "バイト")
