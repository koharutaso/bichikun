"""シェア用画像 public/og.png を、サイトのトップ部分をそのまま撮って作る。"""
import functools, http.server, re, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

PUB = Path(__file__).parent / "public"
CSS = """
html,body{overflow:hidden}.hero~*,.share,#until,.cloud{display:none!important}
.hero{height:630px;padding:0;display:grid;grid-template-columns:600px 600px}
.hero .in{margin:0;padding:42px 0 0 60px;max-width:none;width:100%}
.brand{display:block;font-size:34px}.brand small{display:block;font-size:24px;font-weight:700}
.top{display:block;margin-top:22px}h1{font-size:58px;white-space:nowrap}h1 b{font-size:176px}
.say{padding:6px 0 0}.say strong{font-size:32px}
.port{position:static;margin:0;padding:60px 60px 0 0}.port::before{inset:73% 0 0}.port::after{height:130px}
.tanks{gap:22px;max-width:none}.tank{height:440px}.cap{height:130px;padding-top:14px;font-size:20px}.cap .num{font-size:46px}
.kid{width:92px;animation:none}.was span{font-size:18px}.sun{right:-60px;top:-90px}
"""

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def main(need_fonts=True):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(PUB)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        g = b.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light")
        g.goto(f"http://127.0.0.1:{srv.server_port}/index.html", wait_until="load" if need_fonts else "domcontentloaded")
        g.wait_for_selector(".kid")
        g.evaluate("c=>{const s=document.createElement('style');s.textContent=c;document.body.append(s)}", CSS)  # ページ内のstyleより後に置く
        g.evaluate("document.fonts.ready")
        g.wait_for_timeout(1500)
        if need_fonts and not g.evaluate("[...document.fonts].some(f=>f.family.includes('Mochiy')&&f.status==='loaded')"):
            sys.exit("::error::文字のデザインを読み込めなかったので、画像は作らない")
        g.screenshot(path=str(PUB / "og.png"))
        b.close()
    day = (PUB / "data.csv").read_text().strip().split("\n")[-1].split(",")[0]
    f = PUB / "index.html"
    f.write_text(re.sub(r"og\.png\?v=[^\"]*", "og.png?v=" + day, f.read_text()))

main(need_fonts="--no-font-check" not in sys.argv)
