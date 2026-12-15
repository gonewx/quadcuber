'use strict';
// Read the published MPD plus stock part definitions. No generated mesh cache.
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const root=process.argv[2]??path.resolve(__dirname,'../../../../..');
const v4=fs.readFileSync(path.join(__dirname,'five-x-direct-v4.mpd'),'utf8').replace(/\r/g,'');
const forms=fs.readFileSync(path.join(root,'generated/mechanical/models/FB0-held.mpd'),'utf8').replace(/\r/g,'');
const block=txt=>new Map(txt.split(/^0 FILE /m).slice(1).map(b=>{const i=b.indexOf('\n');return [b.slice(0,i).trim().toLowerCase(),b.slice(i+1).replace(/^0 NOFILE.*$/gm,'')];}));
const src=block(v4), lib=new Map([...block(forms),...src]);
const found=[...src.values()].flatMap(txt=>[...txt.matchAll(/^0 QC (center-(?:cap|rod)-[-0-9]+)\n(1 [^\n]+)$/gm)].filter(m=>!m[1].includes('retainer-')));
assert.equal(found.length,8);
const rawparts=['3713.dat','42610.dat','3706.dat','3707.dat','32316.dat','6536.dat','15100.dat','43857.dat','32140.dat','41677.dat'];
const ids=found.map(x=>x[1]).concat(rawparts);
const refs=found.map(x=>x[2]).concat(rawparts.map(x=>'1 16 0 0 0 1 0 0 0 1 0 0 0 1 '+x));
const deck=JSON.parse(fs.readFileSync(path.join(root,'web/native-presentation.json'),'utf8'));
const colors=fs.readFileSync(path.join(root,'web/candidate-colors.ldr'),'utf8');
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(deck.library+'\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
loader.setFileMap(Object.fromEntries(lib.keys().map(n=>[n,n])));
let external=0;global.fetch=()=>{external++;throw Error('unexpected network fetch');};
const norm=a=>a.replace(/\\/g,'/').toLowerCase(),parts=new Set();
function walk(n){
 n=norm(n);if(parts.has(n))return;assert(lib.has(n),n);parts.add(n);
 for(const line of lib.get(n).split('\n')) if(/^1\s/.test(line))walk(line.trim().split(/\s+/).slice(14).join(' '));
}
refs.forEach(l=>walk(l.trim().split(/\s+/).slice(14).join(' ')));
const ascii=['0 FILE witness.ldr',colors,...refs,'0 NOFILE',...[...parts].map(n=>'0 FILE '+n+'\n'+lib.get(n)+'\n0 NOFILE')].join('\n');
async function run(){
 const g=await new Promise((resolve,reject)=>loader.parse(ascii,resolve,reject));g.updateMatrixWorld(true);
 assert.equal(g.children.length,ids.length);
 const v=new THREE.Vector3();
 const objects=g.children.map((m,i)=>{
  const verts=[];
  m.traverse(o=>{
   if(!o.isMesh)return;const a=o.geometry.attributes.position,ix=o.geometry.index;
   for(let i=0;i<(ix?.count??a.count);i++){
    v.fromBufferAttribute(a,ix?ix.getX(i):i).applyMatrix4(o.matrixWorld);
    verts.push(...[v.x*.4,-v.y*.4,-v.z*.4].map(n=>Math.round(n*1000)/1000));
   }
  });
  assert(verts.length&&verts.length%9===0,ids[i]);
  return {id:ids[i],dat:refs[i].trim().split(/\s+/).slice(14).join(' '),verts};
 });
 assert.equal(external,0);
 console.log(JSON.stringify({objects,external}));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
