"""ページの一番上を借りて、シェア用画像 public/gaika/og.png を作る"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public" / "gaika"
CSS = """body{overflow:hidden}.hero{height:630px;padding-top:34px!important}.unit{display:none}
.when{font-size:24px!important}h1{font-size:58px!important;margin-top:16px!important}h1 span{font-size:58px!important;margin-top:.05em!important}h1 b{font-size:138px!important}h1 em{font-size:50px!important}
.amt{font-size:30px!important;margin-top:4px!important}.sun{width:340px!important;right:-40px!important;top:-70px!important;font-size:24px!important}.sun b{font-size:52px!important}
.poster{margin:0!important;max-width:none!important;padding:0 52px!important}.piles{position:absolute!important;left:0;right:0;bottom:92px;margin:0!important;padding:0 40px!important}
.pile:first-child{margin-left:40px}.ground{position:absolute!important;left:0;right:0;bottom:0;height:108px;margin:0!important;padding:24px 40px 0!important}
.tags{max-width:none!important}.tags div{font-size:20px!important}.tags div:first-child{margin-left:40px}.tags .num{font-size:38px!important;line-height:1.1!important}.tags{top:-14px}"""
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
