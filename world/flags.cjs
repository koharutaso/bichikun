// flag-icons(MIT)の国旗を1枚の画像 flags.webp (public/world/)にまとめ、並び順を flags.json に書く
// 使い方: node flags.cjs ne_10m_admin_0_countries_jpn.geojson flag-icons/flags/4x3   (playwright が必要)
const fs=require('fs'),{chromium}=require('playwright');const [,,ne,dir]=process.argv,W=112,H=84,N=14;
const a2={KOS:'xk',FRA:'fr',NOR:'no',TWN:'tw'};for(const f of JSON.parse(fs.readFileSync(ne)).features){const p=f.properties;a2[p.ADM0_A3]??=[p.ISO_A2_EH,p.ISO_A2].find(v=>/^[A-Z]{2}$/.test(v))?.toLowerCase()}
const codes=JSON.parse(fs.readFileSync(__dirname+'/map.json')).c.map(q=>q[0]),ok=codes.filter(c=>a2[c]&&fs.existsSync(`${dir}/${a2[c]}.svg`));
console.log('旗なし',codes.filter(c=>!ok.includes(c)));
const src=ok.map(c=>'data:image/svg+xml;base64,'+fs.readFileSync(`${dir}/${a2[c]}.svg`).toString('base64'));
(async()=>{const b=await chromium.launch(),p=await b.newPage();const u=await p.evaluate(async([src,W,H,N])=>{const c=document.createElement('canvas');c.width=W*N;c.height=H*Math.ceil(src.length/N);const x=c.getContext('2d');for(let i=0;i<src.length;i++){const m=new Image();m.src=src[i];await m.decode();x.drawImage(m,i%N*W,Math.floor(i/N)*H,W,H)}return[c.toDataURL('image/webp',.86)]},[src,W,H,N]);
fs.writeFileSync(__dirname+'/../public/world/flags.webp',Buffer.from(u[0].split(',')[1],'base64'));fs.writeFileSync(__dirname+'/flags.json',JSON.stringify(ok));console.log(ok.length,fs.statSync(__dirname+'/../public/world/flags.webp').size);await b.close()})()
