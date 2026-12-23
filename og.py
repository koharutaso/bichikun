"""数字が変わるたびに、(1)シェア用画像 public/og.png を作り、(2)最新の数字を index.html に書き込む。
(2)は、JavaScriptを動かさない検索ロボットなどにも数字が見えるようにするため。"""
import functools, http.server, re, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

PUB = Path(__file__).parent / "public"
CSS = """
#og{position:fixed;inset:0;z-index:99;background:#ffcfdc;color:#3b1238;overflow:hidden;font-family:"Zen Maru Gothic",sans-serif;font-weight:900}
#og>*{position:absolute}#og .m{font-family:"Mochiy Pop One",sans-serif;font-weight:400;line-height:1}
#og .name{left:60px;top:42px;font-size:34px;line-height:1}#og .day{left:330px;top:49px;font-size:23px;line-height:1}
#og .lead{left:60px;top:112px;font-size:50px}
#og .big{left:46px;top:158px;font-size:280px;letter-spacing:-.04em;white-space:nowrap}#og .big small{font-size:74px;letter-spacing:0;margin-left:.3em}
#og .sun{right:-46px;top:-60px;width:360px;height:360px;border-radius:50%;background:#fff2a8;z-index:0}
#og .diff{right:62px;top:92px;width:220px;text-align:center;font-size:26px;line-height:1.3}#og .diff b{display:block;font-size:58px;margin-top:8px;white-space:nowrap}
#og .diff i{font:900 40px "Zen Maru Gothic",sans-serif;margin-right:8px;vertical-align:5px}
#og .oil{bottom:0;height:172px;border-radius:0}#og .oil::before{content:"";position:absolute;left:0;right:0;top:-13px;height:14px;background:radial-gradient(circle at 24px 20px,var(--c) 20px,#0000 20.7px) 0 0/48px 14px repeat-x}
#og .kid2 svg{display:block;width:100%}
#og .t{color:#fff;font-size:27px;line-height:1.2}#og .t b{display:block;font-size:62px;margin-top:6px}
#og .j{color:#3b1238;text-align:right;font-size:22px;line-height:1.2}#og .j b{display:block;font-size:42px;margin-top:4px}
"""

# サイトのしずくの絵を借りて、下の帯の幅を3つの備蓄の割合にする
BUILD = """([css,d])=>{
 const s=document.createElement('style');s.textContent=css;document.body.append(s);
 const k=['national','private','joint'].map(n=>document.querySelector(`.kid[data-k=${n}] svg`).outerHTML),sum=d.n+d.p+d.j,w=v=>v/sum*1200,a=w(d.n),b=a+w(d.p);
 const df=d.diff>0?'<i>▲</i>'+d.diff+'日':d.diff<0?'<i>▼</i>'+(-d.diff)+'日':'±0日';
 const o=document.createElement('div');o.id='og';
 o.innerHTML=`<div class="sun"></div><div class="diff">前の日より<b class="m">${df}</b></div>
 <div class="name">せきゆ びちくん</div><div class="day">${d.day}時点の速報</div>
 <div class="lead m">日本の石油、</div><div class="big m">${d.total}<small>日分</small></div>
 <div class="oil" style="--c:#0a9a8c;background:#0a9a8c;left:${b}px;right:0"></div>
 <div class="oil" style="--c:#f0522f;background:#f0522f;left:${a}px;width:${b-a}px"></div>
 <div class="oil" style="--c:#2f62ff;background:#2f62ff;left:0;width:${a}px"></div>
 <div class="kid2" style="left:56px;bottom:20px;width:116px">${k[0]}</div><div class="t" style="left:196px;bottom:32px">国家備蓄<b class="m">${d.n}日</b></div>
 <div class="kid2" style="left:${a+44}px;bottom:20px;width:116px">${k[1]}</div><div class="t" style="left:${a+184}px;bottom:32px">民間備蓄<b class="m">${d.p}日</b></div>
 <div class="kid2" style="right:20px;bottom:158px;width:84px">${k[2]}</div><div class="j" style="right:118px;bottom:192px">産油国共同<b class="m">${d.j}日</b></div>`;
 document.body.append(o)}"""

IDS = ["asof", "big", "diff", "joint", "oil", "talk", "board", "story", "rec", "rows"]

def bake(html, baked, desc):
    for i, v in baked.items():
        v = v.replace("（更新が遅れています）", "").replace(f"<!--{i}-->", "").replace(f"<!--/{i}-->", "")
        html, n = re.subn(rf"<!--{i}-->.*?<!--/{i}-->", lambda _: f"<!--{i}-->{v}<!--/{i}-->", html, flags=re.S)
        if not n:
            sys.exit(f"::error::{i} を書き込む場所がない")
    return re.sub(r'((?:name="description"|property="og:description") content=")[^"]*', lambda m: m[1] + desc, html)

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
        rows = [r.split(",") for r in (PUB / "data.csv").read_text().split()]
        day, *v = rows[-1]
        t, n, pr, jo = map(int, v)
        y, m, dd = map(int, day.split("-"))
        if g.inner_text("#big") != str(t):
            sys.exit("::error::ページの数字がdata.csvと合わない")
        baked = {i: g.inner_html("#" + i) for i in IDS}
        baked["until"] = g.evaluate("document.querySelector('.until').innerHTML")
        g.evaluate(BUILD, [CSS, {"total": t, "n": n, "p": pr, "j": jo, "diff": t - int(rows[-2][1]), "day": f"{m}月{dd}日"}])
        g.evaluate("document.fonts.ready")
        g.wait_for_timeout(1500)
        if need_fonts and not g.evaluate("[...document.fonts].some(f=>f.family.includes('Mochiy')&&f.status==='loaded')"):
            sys.exit("::error::文字のデザインを読み込めなかったので、画像は作らない")
        g.screenshot(path=str(PUB / "og.png"))
        b.close()
    c = t - int(rows[-2][1])
    move = f"前の日より{abs(c)}日{'ふえた' if c > 0 else 'へった'}" if c else "前の日から変わらず"
    desc = f"日本の石油備蓄は{t}日分（{y}年{m}月{dd}日時点の速報、{move}）。国家{n}日・民間{pr}日・産油国共同{jo}日の内訳と推移を、毎日の速報からグラフで見られる非公式サイト。"
    f = PUB / "index.html"
    f.write_text(re.sub(r"og\.png\?v=[^\"]*", "og.png?v=" + day, bake(f.read_text(), baked, desc)))

main(need_fonts=True):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(PUB)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        g = b.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light")
        g.goto(f"http://127.0.0.1:{srv.server_port}/index.html", wait_until="load" if need_fonts else "domcontentloaded")
        g.wait_for_selector(".kid")
        rows = [r.split(",") for r in (PUB / "data.csv").read_text().split()]
        day, *v = rows[-1]
        t, n, pr, jo = map(int, v)
        y, m, dd = map(int, day.split("-"))
        if g.inner_text("#big") != str(t):
            sys.exit("::error::ページの数字がdata.csvと合わない")
        baked = {i: g.inner_html("#" + i) for i in IDS}
        baked["until"] = g.evaluate("document.querySelector('.until').innerHTML")
        g.evaluate(BUILD, [CSS, {"total": t, "n": n, "p": pr, "j": jo, "diff": t - int(rows[-2][1]), "day": f"{m}月{dd}日"}])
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
