"""ページの一番上を借りて、シェア用画像 public/all/og.png を作る。検索エンジン向けの sitemap.xml の更新日も書く"""
import datetime as dt, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public" / "all"
CSS = """.ans{display:none!important}body{overflow:hidden}.top{height:630px;padding:22px 34px!important}.top>*{max-width:none!important}h1{font-size:50px!important;text-align:center}
.grid{margin-top:16px!important;gap:14px!important}.grid .t{height:246px!important}"""
with sync_playwright() as p:
    exe = os.environ.get("CHROME")      # 手元で動かすときだけ、ブラウザの場所を指定できる
    b = p.chromium.launch(executable_path=exe, channel=None if exe else "chrome", args=["--no-sandbox"])
    g = b.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
    g.goto((PUB / "index.html").as_uri(), wait_until="load")
    g.add_style_tag(content=CSS)
    g.evaluate("document.fonts.ready")
    g.wait_for_timeout(1500)
    if "--no-font-check" not in sys.argv and not g.evaluate("[...document.fonts].some(f=>f.family.includes('Mochiy')&&f.status==='loaded')"):
        sys.exit("::error::文字のデザインを読み込めなかったので、画像は作らない")
    g.screenshot(path=str(PUB / "og.png"))
    b.close()
s = PUB.parent / "sitemap.xml"      # ほかのページの行は残して、このページの更新日だけ書きかえる
today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
xml, n = re.subn(r"(<loc>https://bichikun\.com/all/</loc><lastmod>)[^<]*", rf"\g<1>{today}", s.read_text())
if n != 1:
    sys.exit("::error::sitemap.xml に更新日を書く場所がない")
s.write_text(xml)
