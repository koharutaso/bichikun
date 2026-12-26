"""ページの一番上を借りて、シェア用画像 public/gaika-sekai/og.png を作る"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public" / "gaika-sekai"
CSS = """.ans,.freq{display:none}body{overflow:hidden}.tools,#leg,#pick,#note,#unit{display:none!important}.stage{max-width:none!important;height:630px;padding:22px 40px!important;grid-template-columns:minmax(0,1fr) 390px!important;gap:26px!important}
.hd{margin-bottom:12px!important}.hd svg{width:84px!important}h1{font-size:41px!important;white-space:nowrap}.hd h1 span{display:inline!important}#map{aspect-ratio:auto!important;height:470px}
.side{padding-top:20px!important}.side .num{font-size:44px!important}.yen{font-size:24px!important}.also{font-size:23px;margin-top:8px}#pile{max-width:none!important}"""
with sync_playwright() as p:
    exe = os.environ.get("CHROME")      # 手元で動かすときだけ、ブラウザの場所を指定できる
    b = p.chromium.launch(executable_path=exe, channel=None if exe else "chrome", args=["--no-sandbox"])
    g = b.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
    g.goto((PUB / "index.html").as_uri(), wait_until="load")
    g.add_style_tag(content=CSS)
    g.evaluate("document.querySelector('#map').setAttribute('preserveAspectRatio','xMidYMid slice')")
    g.evaluate("document.fonts.ready")
    g.wait_for_timeout(1500)
    if "--no-font-check" not in sys.argv and not g.evaluate("[...document.fonts].some(f=>f.family.includes('Mochiy')&&f.status==='loaded')"):
        sys.exit("::error::文字のデザインを読み込めなかったので、画像は作らない")
    g.screenshot(path=str(PUB / "og.png"))
    b.close()
