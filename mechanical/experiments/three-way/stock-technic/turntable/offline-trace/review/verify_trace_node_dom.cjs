'use strict';
// Executes the exact shipped script in Node with a minimal DOM surrogate. Not an actual browser or layout test.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {webcrypto,createHash}=require('node:crypto');
const html=fs.readFileSync(process.argv[2]||'600-offline-trace-review.html','utf8');
const evidence=process.argv[3]||'../qc-600-offline-trace/evidence';
class Element{
 constructor(tag=''){Object.assign(this,{tag,children:[],dataset:{},attrs:{},textContent:'',disabled:false,hidden:false,value:'',max:'0'});}
 set id(k){nodes[k]=this;this._id=k;}
 get id(){return this._id;}
 append(...values){this.children.push(...values);if(!this.value&&values[0]?.tag==='option')this.value=values[0].value;}
 replaceChildren(){this.children=[];this.value='';}
 setAttribute(k,v){this.attrs[k]=String(v);}
 getScreenCTM(){return {inverse:()=>({})};}
 setPointerCapture(){}
}
const nodes={};
for(const m of html.matchAll(/\bid="([a-z][a-z0-9-]*)"/gi))nodes[m[1]]=new Element();
for(const m of html.matchAll(/<script type="application\/octet-stream" id="(case-[ab])">([A-Za-z0-9+/=]+)<\/script>/g))nodes[m[1]].textContent=m[2];
nodes['case-select'].value='a';nodes['review'].hidden=true;
const code=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(code.length,1);
let fetches=0;
const s={document:{getElementById:id=>nodes[id]??null,createElement:tag=>new Element(tag)},performance,Blob,Response,DecompressionStream,crypto:webcrypto,atob,
 DOMPoint:class{constructor(x,y){this.x=x;this.y=y;}matrixTransform(){return this;}},
 fetch(){fetches++;throw Error('External resource requested');}};
vm.createContext(s);s.window=s;
vm.runInContext(code[0][1],s,{filename:'shipped-single-html.js'});
const h=id=>nodes[id], wait=async key=>{
 for(let i=0;i<300;i++){
  if(h('load-error').textContent)throw Error(h('load-error').textContent);
  if(h('load-status').dataset.case===key&&!h('review').hidden)return Number(h('load-status').dataset.loadMs);
  await new Promise(r=>setTimeout(r,10));
 }
 throw Error('No completion for '+key);
};
(async()=>{
 const checks=[];
 for(const key of 'ab'){
  if(key==='b'){h('case-select').value=key;h('case-select').onchange();}
  const ms=await wait(key);
  const t=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(evidence,`legal-${key}.trace.json.gz`))));
  assert.equal(h('net').dataset.facelets,t.input.facelets);
  const idx=t.stages.findIndex(s=>s.name==='bottom_layer_turn'),q=t.stages[idx],max=q.frames.length-1;
  const pick=(i,s)=>{
   h('step-select').value=s.seq;h('step-select').onchange();
   h('stage-select').value=i;h('stage-select').onchange();
  };
  pick(idx,q);
  assert.match(h('hold-reason').textContent,/HOLD.*持矩/);
  assert.equal(h('net').dataset.facelets,q.predictionOnly.before);
  h('last-frame').onclick();
  assert.equal(h('net').dataset.facelets,q.predictionOnly.after);
  h('prev-frame').onclick();
  assert.equal(h('net').dataset.facelets,q.predictionOnly.before);
  h('first-frame').onclick();h('next-frame').onclick();
  assert.equal(Number(h('joint-table').dataset.value),q.frames[1].joints.table);
  h('axis-select').value=1;h('axis-select').onchange();
  h('axis-chart').onpointerdown({button:0,pointerId:1,clientX:55,clientY:64});
  h('axis-chart').onpointermove({pointerId:1,clientX:55+.65*525,clientY:64});
  h('axis-chart').onpointerup({pointerId:1,clientX:55+.65*525,clientY:64});
  const i=Number(h('frame-scrub').value);
  assert.equal(i,Math.round(max*.65));assert.equal(Number(h('joint-drive').dataset.value),q.frames[i].joints.drive);
  assert.equal(h('net').dataset.facelets,q.predictionOnly.before);
  const j=t.stages.findIndex(s=>s.name==='whole_flip_x');pick(j,t.stages[j]);
  const rot=h('world-quaternion').textContent,before=h('net').dataset.facelets;
  h('last-frame').onclick();
  assert.notEqual(h('world-quaternion').textContent,rot);
  assert.equal(h('net').dataset.facelets,before);
  checks.push({case:key,frozenLogSha256:createHash('sha256').update(fs.readFileSync(path.join(evidence,`legal-${key}.trace.json.gz`))).digest('hex'),
    nodeDecodeAndSimulatedDomMs:ms,originalDPhaseIndex:idx,draggedFrameIndex:i,actualStoredFramesInDPhase:q.frames.length,
    predictedDOnlyAtEndpoint:true,wholeOrientationDoesNotChangePredicted54:true});
 }
 // Corruption is rejected by the shipped browser boot logic using real WebCrypto SHA-256.
 const m=h('case-a'),old=m.textContent;m.textContent=(old[0]==='H'?'A':'H')+old.slice(1);
 h('case-select').value='a';h('case-select').onchange();
 for(let i=0;i<200&&!h('load-error').textContent;i++)await new Promise(r=>setTimeout(r,10));
 assert.match(h('load-error').textContent,/哈希错误/);assert.equal(h('review').hidden,true);
 assert.equal(fetches,0);
 assert.match(html,/HOLD · 未放行/);assert.match(html,/实机贴纸提交 <b id="hardware-stickers">0<\/b>/);
 const out={mode:'Node genuine WebCrypto/decompression; DOM surrogate only, NOT Chromium/layout/network trace',checks,digestFailureRejectsDisplay:true,attemptedFetchCallsInNode:fetches,physicalStickerCommits:0};
 console.log(JSON.stringify(out,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
