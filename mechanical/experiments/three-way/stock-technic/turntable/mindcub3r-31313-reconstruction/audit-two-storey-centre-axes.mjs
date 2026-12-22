import fs from 'node:fs';
const raw=fs.readFileSync(process.argv[2]??new URL('simplified-stock-two-storey-centre-bridge.mpd',import.meta.url),'utf8');
const instances=raw.split(/\r?\n/).filter(l=>l.startsWith('1 ')).map(l=>{const a=l.split(' ');return {id:a[14],t:a.slice(2,5).map(Number),r:a.slice(5,14).map(Number)}});
const tr=(a,p)=>a.t.map((v,i)=>v+a.r.slice(i*3,i*3+3).reduce((s,x,j)=>s+x*p[j],0));
const compare=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
let result=[];
for(const p of instances){
 if(p.id==='60483.dat'){
  const upper=tr(p,[0,0,0]),lower=tr(p,[0,0,20]), axis=[p.r[1],p.r[4],p.r[7]];
  if(!compare(axis,[1,0,0])||upper[2]!==-60||lower[2]!==-40||![-50,50].includes(upper[1]))throw Error('60483 placement drift');
  const key=instances.find(x=>x.id==='3708.dat'&&x.t[1]===upper[1]&&x.t[2]===upper[2]);
  const through=instances.find(x=>x.id==='3708.dat'&&x.t[1]===lower[1]&&x.t[2]===lower[2]);
  if(!key||!through)throw Error('open 60483');
  result.push({kind:'60483 20 LDU keyed/round seats',upper,lower,axis,sideSeatSpan:[upper[0]-10,upper[0]+10],bothOnTrueAxles:true});
 }
 if(p.id==='6536.dat'){
  const drive=tr(p,[0,0,0]),bridge=tr(p,[0,20,0]);
  if(drive[2]!==-20||bridge[2]!==-40||![-20,20].includes(drive[0])||![-50,50].includes(bridge[1]))throw Error('6536 placement drift');
  const driveAxle=instances.find(x=>x.id==='55013.dat'&&x.t[0]===drive[0]&&x.t[2]===drive[2]);
  const bridgeAxle=instances.find(x=>x.id==='3708.dat'&&x.t[1]===bridge[1]&&x.t[2]===bridge[2]);
  if(!driveAxle||!bridgeAxle)throw Error('open 6536');
  result.push({kind:'6536 keyed X-native / round Z-native',drive,bridge,driveAxis:[p.r[0],p.r[3],p.r[6]],bridgeAxis:[p.r[2],p.r[5],p.r[8]],driveSeatY:[drive[1]-10,drive[1]+10],bridgeSeatX:[bridge[0]-10,bridge[0]+10],bothOnTrueAxles:true});
 }
}
if(result.length!==8)throw Error('expected eight connects');
console.log(JSON.stringify({result,endCaps:'32123a current candidate; relying on friction, no independent hard axial capture',mechanical:'HOLD'},null,2));
