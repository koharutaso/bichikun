// Natural Earth(日本の立場の国境版, パブリックドメイン)を、東経150度を中心にしたメルカトル図法のSVGパスに変える
// 使い方: node map.mjs ne_10m_admin_0_countries_jpn.geojson map.json   (npm i d3-geo@3)
import fs from 'fs';import {createRequire} from 'module';
const {geoMercator,geoPath,geoArea}=await import(createRequire(process.cwd()+'/').resolve('d3-geo'));
const [,,src,out]=process.argv,W=4000,s=W/(2*Math.PI),my=l=>s*Math.log(Math.tan(Math.PI/4+l*Math.PI/360)),TOP=my(78),H=Math.round(TOP+my(56));
const proj=geoMercator().scale(s).rotate([-150,0]).translate([W/2,TOP]).clipExtent([[0,0],[W,H]]).precision(.5),path=geoPath(proj);
const JA={CHN:'中国',KOR:'韓国',PRK:'北朝鮮',TWN:'台湾',THA:'タイ',MNG:'モンゴル',USA:'アメリカ',ARE:'UAE',KOS:'コソボ',MLI:'マリ',ZAF:'南アフリカ',CAF:'中央アフリカ'};
const data=new Set(fs.readFileSync(new URL('stocks.csv',import.meta.url),'utf8').trim().split('\n').slice(1).map(l=>l.slice(0,3)));
// 元データは東経180度で切れているので、そこで隣り合う輪をつなぐ
const X=Math.round(proj([180,0])[0]),box=q=>{const xs=q.map(v=>v[0]),ys=q.map(v=>v[1]),b=[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];return{q,b,z:b[2]-b[0]+b[3]-b[1]}};
const on=v=>v[0]===X,seam=r=>{let q=r.q.slice();const a=q[0],l=q.at(-1);if(a[0]===l[0]&&a[1]===l[1])q.pop();let best=null;q.forEach((v,i)=>{if(on(v)||!on(q[(i+1)%q.length]))return;const t=[...q.slice(i+1),...q.slice(0,i+1)];let n=0;while(on(t[n]))n++;if(!best||n>best[1])best=[t,n]});if(!best)return null;let n;[q,n]=best;return n>1&&Math.abs(q[0][1]-q[n-1][1])>1?[q[0],q[n-1],q.slice(n)]:null};
const weld=R=>{for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const a=seam(R[i]),b=seam(R[j]);if(a&&b&&Math.abs(a[0][1]-b[1][1])<=1&&Math.abs(a[1][1]-b[0][1])<=1){R[i]=box([...a[2],a[0],...b[2],a[1],a[1]].filter((v,i,A)=>!i||v[0]!==A[i-1][0]||v[1]!==A[i-1][1]));R.splice(j,1);j=i}}};
const res=[];
for(const f of JSON.parse(fs.readFileSync(src)).features){const c=f.properties.ADM0_A3;if(c==='ATA')continue;
 const polys=(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates).map(p=>geoArea({type:'Polygon',coordinates:p})>2*Math.PI?p.map(r=>[...r].reverse()):p);
 const rings=[];for(const p of polys){const d=path({type:'Polygon',coordinates:p});if(!d)continue;
  for(const r of d.split('M').slice(1)){const q=[];for(const t of r.replace('Z','').split('L')){const [x,y]=t.split(',').map(v=>Math.round(+v)),l=q.at(-1);if(!l||l[0]!==x||l[1]!==y)q.push([x,y])}
   const xs=q.map(v=>v[0]),ys=q.map(v=>v[1]),b=[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];rings.push({q,b,z:(b[2]-b[0])+(b[3]-b[1])})}}
 weld(rings);rings.sort((a,b)=>b.z-a.z);const keep=rings.filter((r,i)=>r.q.length>2&&(r.z>=(data.has(c)?7:18)||i===0&&data.has(c)));if(!keep.length){if(data.has(c)&&rings[0])console.log('点だけ',c,rings[0].b);if(!data.has(c))continue}
 let d='';for(const {q} of keep){d+=`M${q[0]}l`;let p=q[0];d+=q.slice(1).map(v=>{const t=[v[0]-p[0],v[1]-p[1]];p=v;return t.join(' ')}).join(' ')+'z'}
 const b=(keep[0]||rings[0]).b;res.push([c,JA[c]||f.properties.NAME_JA,d.replace(/ -/g,'-'),Math.round((b[0]+b[2])/2),Math.round((b[1]+b[3])/2),b[2]-b[0]])}
fs.writeFileSync(out,JSON.stringify({W,H,c:res}));console.log(res.length,W,H,fs.statSync(out).size);
console.log(res.filter(r=>data.has(r[0])).map(r=>[r[0],r[3],r[4],r[5]].join()).join(' '),[...data].filter(c=>!res.some(r=>r[0]===c)));
