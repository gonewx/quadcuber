'use strict';
// Actual LDraw source triangles with the project's frozen browser loaders.
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const root=p.resolve(process.argv[2]);
const D=JSON.parse(fs.readFileSync(p.join(root,'web/native-presentation.json'),'utf8'));
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(D.library+'\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const db=new Map(), G=p.join(root,'generated/mechanical/models');
for(const f of fs.readdirSync(G).filter(n=>n.endsWith('.mpd')).sort().map(n=>p.join(G,n)))
 for(const s of fs.readFileSync(f,'utf8').replace(/\r/g,'').split(/^0 FILE /m).slice(2)) {
  const i=s.indexOf('\n'),k=s.slice(0,i).replace(/\\/g,'/').toLowerCase();
  if(!db.has(k))db.set(k,s.slice(i+1).replace(/^0 NOFILE.*$/gm,''));
 }
const N=p.join(__dirname,'native'),extra={};
for(const f of (fs.existsSync(N)?fs.readdirSync(N,{recursive:true}):[]).filter(n=>n.endsWith('.dat')).sort()) {
 const b=fs.readFileSync(p.join(N,f));
 db.set(f,b.toString().replace(/\r/g,''));
 extra[f]={sha256:crypto.createHash('sha256').update(b).digest('hex'),
  source:'https://library.ldraw.org/library/official/'+(/^(?:\d+-|48\/|axlehole\.dat$|axl5hol8\.dat$|bush2\.dat$)/.test(f)?'p/':'parts/')+f};
}
const nb=fs.readFileSync(p.join(root,'mechanical/experiments/three-way/stock-technic/in-hand/five-stock-15462.dat'));
db.set('15462.dat',nb.toString().replace(/\r/g,''));
extra['15462.dat']={sha256:crypto.createHash('sha256').update(nb).digest('hex'),
source:'https://library.ldraw.org/library/official/parts/15462.dat'};
const wanted=['32526.dat','15462.dat','18654.dat','32002.dat'];
const closure=new Set();
function take(n) {
 if(closure.has(n))return;
 assert(db.has(n),'Missing actual geometry '+n);
 closure.add(n);for(const s of db.get(n).split('\n')) {
  const t=s.trim().split(/\s+/);
  if(t[0]==='1')take(t.slice(14).join(' ').replace(/\\/g,'/').toLowerCase());
 }
}
wanted.forEach(take);
const source='0 FILE proof-source.ldr\n'+fs.readFileSync(p.join(root,'web/candidate-colors.ldr'),'utf8')+'\n'+
 wanted.map(n=>'1 16 0 0 0 1 0 0 0 1 0 0 0 1 '+n).join('\n')+'\n'+
 [...closure].sort().map(n=>'0 FILE '+n+'\n'+db.get(n)).join('\n');
const L=new LDrawLoader();L.setConditionalLineMaterial(LDrawConditionalLineMaterial);L.setFileMap(Object.fromEntries([...closure].map(n=>[n,n])));
let requests=0;global.fetch=x=>{requests++;throw Error(x);};
new Promise((yes,no)=>L.parse(source,yes,no)).then(g=>{
 g.updateMatrixWorld(true);const parts={};assert.equal(g.children.length,wanted.length);
 for(let k=0;k<wanted.length;k++){
  const out=[];g.children[k].traverse(o=>{if(!o.isMesh)return;const q=o.geometry.attributes.position,ix=o.geometry.index,v=new THREE.Vector3();
   for(let i=0;i<(ix?.count||q.count);i++){v.fromBufferAttribute(q,ix?ix.getX(i):i).applyMatrix4(o.matrixWorld);
   out.push(...[v.x*.4,-v.y*.4,-v.z*.4].map(x=>Math.round(x*10000)/10000));}});
  assert(out.length&&out.length%9===0,wanted[k]);parts[wanted[k].slice(0,-4)]=out;
 }
 assert.equal(requests,0);
 console.log(JSON.stringify({parts,requestCount:requests,sourceHashes:extra,dependencyIDs:[...closure].sort()}));
}).catch(e=>{console.error(e);process.exitCode=1;});
