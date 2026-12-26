"""ページの一番上を借りて、シェア用画像 public/denki/og.png を作る。数字は30分ごとに変わるので入れない"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public" / "denki"
CSS = """body{overflow:hidden}.when,.ans,.day,.me,.a .num{display:none!important}.top{height:630px;padding:0!important;position:relative}
h1 small{font-size:34px!important;line-height:1.3!important}
h1{position:absolute;left:54px;top:48px;text-align:left!important;font-size:76px!important;line-height:1.25!important;max-width:none!important}
h1::after{content:"10の地域のよゆうが、ひと目で";display:block;font:900 34px/1.4 "Zen Maru Gothic",sans-serif;margin-top:14px}
.duo{display:block!important;max-width:none!important;margin:0!important}.map{position:absolute;inset:28px 40px 28px 40px;grid-template-rows:repeat(4,1fr)!important;grid-template-columns:repeat(4,1fr)!important;gap:14px!important}
.a{--c:#7fe3b5!important;min-height:0!important;flex-direction:row!important;justify-content:center;gap:12px;font-size:32px!important;border-width:4px!important;outline:0!important}.a svg{width:84px!important}"""
with sync_playwright() as p:
    exe = os.environ.get("CHROME")      # 手元で動かすときだけ、ブラウザの場所を指定できる
    b = p.chromium.launch(executable_path=exe, channel=None if exe else "chrome", args=["--no-sandbox"])
    g = b.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
    g.goto((PUB / "index.html").as_uri(), wait_until="load")
    g.add_style_tag(content=CSS)
    g.evaluate("document.fonts.ready")
    g.wait_for_timeout(1500)
    if not g.evaluate("[...document.fonts].some(f=>f.family.includes('Mochiy')&&f.status==='loaded')"):
        sys.exit("::error::文字のデザインを読み込めなかったので、画像は作らない")
    g.screenshot(path=str(PUB / "og.png"))
    b.close()
