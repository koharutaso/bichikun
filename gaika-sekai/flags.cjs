// world/ の国旗の画像に、地図に形のない小さな国の国旗(flag-icons, MIT)を足して flags.webp を作り、並び順を flags.json に書く
// 使い方: node flags.cjs flag-icons/flags/4x3 public/gaika-sekai   (playwright が必要)
const fs=require('fs'),{chromium}=require('playwright');const [,,dir,out]=process.argv,W=112,H=84,N=14,ROOT=__dirname+'/..';
const ADD={SGP:'sg',HKG:'hk',BHR:'bh',MAC:'mo',MUS:'mu',MDV:'mv',BRB:'bb',ATG:'ag',ABW:'aw',CPV:'cv',COM:'km',DMA:'dm',GRD:'gd',KNA:'kn',LCA:'lc',VCT:'vc',STP:'st',SMR:'sm',TON:'to',WSM:'ws',SYC:'sc',CYM:'ky'};
const old=JSON.parse(fs.readFileSync(ROOT+'/world/flags.json')),all=[...old,...Object.keys(ADD)],uri=(t,b)=>`data:image/${t};base64,`+b.toString('base64');
const base=uri('webp',fs.readFileSync(ROOT+'/public/world/flags.webp')),src=Object.values(ADD).map(c=>uri('svg+xml',fs.readFileSync(`${dir}/${c}.svg`)));
(async()=>{const b=await chromium.launch(),p=await b.newPage();const u=await p.evaluate(async([base,src,n0,n,W,H,N])=>{const c=document.createElement('canvas');c.width=W*N;c.height=H*Math.ceil(n/N);const x=c.getContext('2d'),load=async s=>{const m=new Image();m.src=s;await m.decode();return m};x.drawImage(await load(base),0,0);for(let i=0;i<src.length;i++){const k=n0+i;x.drawImage(await load(src[i]),k%N*W,Math.floor(k/N)*H,W,H)}return c.toDataURL('image/webp',.88)},[base,src,old.length,all.length,W,H,N]);
fs.mkdirSync(out,{recursive:true});fs.writeFileSync(out+'/flags.webp',Buffer.from(u.split(',')[1],'base64'));fs.writeFileSync(__dirname+'/flags.json',JSON.stringify(all));console.log(all.length,fs.statSync(out+'/flags.webp').size);await b.close()})()
