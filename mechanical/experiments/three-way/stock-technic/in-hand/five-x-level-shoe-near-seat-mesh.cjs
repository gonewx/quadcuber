'use strict';
const fs=require('node:fs'),p=require('node:path'),a=require('node:assert/strict');
const R=p.resolve(process.argv[2]??p.join(__dirname,'../../../../..'));
const D=JSON.parse(fs.readFileSync(p.join(R,'web/native-presentation.json'),'utf8'));
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(D.library+'\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const A=new Map(),G=p.join(R,'generated/mechanical/models');
for(const n of fs.readdirSync(G).filter(x=>x.endsWith('.mpd')).sort())
 for(const s of fs.readFileSync(p.join(G,n),'utf8').replace(/\r/g,'').split(/^0 FILE /m).slice(2)){
  const i=s.indexOf('\n'),k=s.slice(0,i).replace(/\\/g,'/').toLowerCase();
  if(!A.has(k))A.set(k,s.slice(i+1).replace(/^0 NOFILE.*$/gm,''));
 }
for(const id of ['6632','24316']) A.set(id+'.dat',fs.readFileSync(p.join(__dirname,'five-stock-'+id+'.dat'),'utf8'));
const wanted=['6632.dat','43857.dat','24316.dat'];
for(const n of wanted)a(A.has(n),n);
const prefix='0 FILE near-saddle-source.ldr\n'+fs.readFileSync(p.join(R,'web/candidate-colors.ldr'),'utf8')+'\n'+wanted.map(n=>'1 16 0 0 0 1 0 0 0 1 0 0 0 1 '+n).join('\n')+'\n';
const mpd=prefix+[...A].map(([n,b])=>'0 FILE '+n+'\n'+b).join('\n');
const L=new LDrawLoader();L.setConditionalLineMaterial(LDrawConditionalLineMaterial);L.setFileMap(Object.fromEntries([...A.keys()].map(n=>[n,n])));
let ext=0;global.fetch=x=>{ext++;throw Error(x);};
new Promise((yes,no)=>L.parse(mpd,yes,no)).then(g=>{
 g.updateMatrixWorld(true); const O={};a.equal(g.children.length,wanted.length);
 for(let k=0;k<wanted.length;k++){
  const out=[];g.children[k].traverse(o=>{if(!o.isMesh)return;const q=o.geometry.attributes.position,ix=o.geometry.index,v=new THREE.Vector3();
   for(let i=0;i<(ix?.count||q.count);i++){v.fromBufferAttribute(q,ix?ix.getX(i):i).applyMatrix4(o.matrixWorld);out.push(...[v.x*.4,-v.y*.4,-v.z*.4].map(x=>Math.round(x*1000)/1000));}});
  a(out.length&&out.length%9===0,wanted[k]);O[wanted[k].slice(0,-4)]=out;
 }
 a.equal(ext,0);console.log(JSON.stringify(O));
}).catch(e=>{console.error(e);process.exitCode=1;});
