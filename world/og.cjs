// シェア用画像 public/world/og.png を作る。数字は入れていないので、作り直すのは見た目を変えたときだけ
// 使い方: python3 -m http.server 8123 -d public のあと node world/og.cjs   (playwright が必要)
const {chromium}=require('playwright');
const CSS=`#og{position:fixed;inset:0;z-index:99;background:var(--bg);overflow:hidden}#og>*{position:absolute}
#og #map{left:40px;top:176px;width:790px;height:424px;border-radius:28px}
#og .drum{left:48px;top:30px;width:104px;height:auto}#og .n{left:176px;top:34px;font:900 32px/1 "Zen Maru Gothic"}#og .h{left:174px;top:78px;font:400 62px/1.1 "Mochiy Pop One";white-space:nowrap}
#og #tank{right:14px;top:172px;width:340px;height:436px}`;
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1200,height:630},colorScheme:'light'});
await p.goto('http://127.0.0.1:8123/world/');await p.waitForTimeout(1500);
await p.evaluate(css=>{const s=document.createElement('style');s.textContent=css;document.head.append(s);
const o=document.createElement('div');o.id='og';o.innerHTML='<div class="n">世界のせきゆ びちくん</div><div class="h">世界の石油備蓄、どの国に？</div>';
for(const q of ['#map','#tank','.drum'])o.append(document.querySelector(q));document.body.append(o)},CSS);
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1500);
if(!await p.evaluate(()=>[...document.fonts].some(f=>f.family.includes('Mochiy')&&f.status==='loaded')))throw Error('文字のデザインを読み込めない');
await p.screenshot({path:__dirname+'/../public/world/og.png'});await b.close()})();
