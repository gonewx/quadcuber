'use strict';
const fs=require('fs'),p=require('node:path'),assert=require('node:assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const {trace}=require('./five-x-module-v2.cjs');
const f=p.join(__dirname,'five-x-direct-v4-sequence.mpd'), pack=fs.readFileSync(f,'utf8');
const frames=['01-both-retracted-no-pin.ldr','02-positive-seat-negative-retracted.ldr','03-both-in-position-no-pin.ldr','04-both-lock-pin-hold-no-release.ldr'];
const byName=new Map([...pack.matchAll(/^0 FILE (.+)\n([\s\S]*?)(?=^0 FILE |$(?![\s\S]))/gm)].map(o=>[o[1],o[2]]));
const model=frames.map(n=>{
 const text=byName.get(n);assert(text,n);
 return new Map([...text.matchAll(/^0 QC (.+)\n1 (.+)$/gm)].map(m=>[m[1],m[2].split(/\s+/)]));
});
assert.deepEqual(model.map(x=>x.size),[375,375,375,381]);
for(const [id,row] of model[0]){
 if(id.startsWith('center-')||id.startsWith('central-'))model.forEach(x=>assert.deepEqual(x.get(id),row,id));
}
for(const m of model.slice(0,3))assert(![...m.keys()].some(id=>id.includes('locked-pin')||id.includes('locked-retainer')));
assert.equal([...model[3].keys()].filter(id=>id.includes('locked-pin')).length,2);
const xx=(f,id)=>Number(model[f].get(id)[1])*.4;
assert.deepEqual([0,1,2,3].map(i=>xx(i,'actual-ev3-medium-housing')),[164,124,124,124]);
assert.deepEqual([0,1,2,3].map(i=>xx(i,'x-n-native-cup-link-bridge-16-1')),[-96,-96,-56,-56]);
assert.deepEqual([0,1,2,3].map(i=>xx(i,'x-p-native-cup-link-bridge-16-1')),[96,56,56,56]);
const cube=require(p.join(root,'mechanical/experiments/three-way/core/cube3.js'));
const scrambled=cube.fromMoves("R U F' B2");
assert.equal(scrambled.length,54);
assert.notEqual(scrambled,cube.fromMoves(''));
for(const d of [undefined,{supports:{left:true,right:true}},{geometry:'frozen'},{sense:{stand:-.25}},{allowRelease:true}]){
 const st=trace(scrambled,d);assert.equal(st.status,'HOLD');assert.equal(st.committed,0);
 assert.equal(st.facelets,scrambled);assert(st.phases.every(s=>s.standY===0&&!s.release&&!s.commit));
}
const deck=JSON.parse(fs.readFileSync(root+'/web/native-presentation.json','utf8'));
const {LDrawLoader,LDrawConditionalLineMaterial}=new Function(deck.library+'\nreturn {LDrawLoader,LDrawConditionalLineMaterial};')();
const colors=fs.readFileSync(root+'/web/candidate-colors.ldr','utf8');
const names=[...byName.keys()];
let nc=0;global.fetch=()=>{nc++;throw Error('unexpected external part load');};
async function run(){
 const report=[];
 for(const selected of frames){
  const ascii=pack.replace(' 04-both-lock-pin-hold-no-release.ldr\n',' '+selected+'\n').replace('\n','\n'+colors+'\n');
  const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
  loader.setFileMap(Object.fromEntries(names.map(n=>[n,n])));
  const g=await new Promise((res,rej)=>loader.parse(ascii,res,rej));
  assert.equal(g.children.length,1);
  const instances=g.children[0].children.length;
  assert.equal(instances,model[frames.indexOf(selected)].size);
  let triangles=0;g.traverse(m=>{if(m.isMesh)triangles+=(m.geometry.index?.count??m.geometry.attributes.position.count)/3;});
  assert.ok(triangles>500000);
  report.push({selected,instances,triangles});
 }
 assert.equal(nc,0);
 console.log(JSON.stringify({report,nativeExternalRequests:nc,lockedEndHolds:true,noCenterStandMotion:true,unchanged54:true,layerCommits:0},null,2));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
