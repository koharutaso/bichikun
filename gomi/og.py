"""ページの一番上を借りて、シェア用画像 public/gomi/og.png を作る"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public" / "gomi"
CSS = """body{overflow:hidden}.hero{height:630px;padding-top:30px!important}.unit{display:none}
.when{font-size:24px!important}h1{font-size:56px!important;margin-top:14px!important}h1 span{font-size:64px!important;margin:0!important}h1 b{font-size:210px!important}
.lead{font-size:28px!important;margin-top:0!important}.sun{width:330px!important;right:-40px!important;top:-70px!important;font-size:24px!important}.sun b{font-size:60px!important}
.poster{margin:0!important;max-width:none!important;padding:0 52px!important}.top{position:absolute!important;right:0;bottom:204px;height:112px!important}
.ground{position:absolute!important;left:0;right:0;bottom:0;height:204px;padding:0 40px!important}.pit{height:330px;padding-top:6px!important}.tag{display:none}"""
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
