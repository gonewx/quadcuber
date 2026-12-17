/* Read the existing loaded-work candidate and two preserved facelets. No commands, no control changes. */
'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),P=require('node:path');
const {createHash}=require('node:crypto');
const here=__dirname,root=P.resolve(process.argv[2]||P.join(here,'../../../../../..'));
const base='mechanical/experiments/three-way/';
for(const line of fs.readFileSync(P.join(here,'SOURCE-SHA256SUMS'),'ascii').trim().split('\n')){
 const [h,f]=line.split('  ');
 A.equal(createHash('sha256').update(fs.readFileSync(P.join(root,f))).digest('hex'),h,f);
}
const Q=require(P.join(root,base,'core/cube3.js')),R=require(P.join(root,base,'four-arm/runtime.js'));
const S=R.engine(()=>({})).plan(['R']).trail[0].steps.find(x=>x.type==='turn-layer').before;
A.equal(S.drop,40.8); A.equal(S.loaded,true); A.equal(S.keys,false);
const grip=(arms,closed)=>({type:'grip',arms,closed});
const named=(s,a)=>['R','L','F'].find(k=>R.WORLD_FOR_ARM[k]===s.faceMap[a[0]]);
const getq=m=>m.endsWith('2')?2:m.endsWith("'")?-1:1;
const turn=(s,m,a)=>({type:'turn-layer',move:m,arm:a,q:getq(m),seq:s.seq});
const there=k=>k.arm==='F'?['R','L']:['F','B'];
function step(s,k,logs,meaning){
 const n=R.advance(s,k);A.equal(n.arms.B.roll,0);
 logs.push({k,s,n,meaning});return n;
}
function flip(s,q,logs){
 for (const [k,n] of [
  [grip(['F','B'],false),'R/L to carry'],
  [{type:'whole-flip',axis:'x',q},'whole X, B open'],
  [grip(['F','B'],true),'F/B re-grip'],
  [grip(['R','L'],false),'F/B alone after handoff'],
  [{type:'empty-roll',end:{R:0,L:0}},'F/B anchor empty X return'],
  [grip(['R','L'],true),'both closed']
 ])s=step(s,k,logs,n);
 return s;
}
function approach(s,m,logs){
 if(named(s,m))return s;
 const route=[[1],[-1],[1,1]].find(seq=>named(seq.reduce((x,q)=>flip(x,q,[]),s),m));
 A.ok(route);
 for(const q of route)s=flip(s,q,logs);
 return s;
}
function bOpenReplay(s,k){
 const t=R.advance(s,grip(['B'],false));
 try{
  let v=R.advance(t,k);
  A.equal(k.arm,'F');
  for(const a of [grip(['F'],false),{type:'empty-roll',end:{F:0}},grip(['F'],true)])v=R.advance(v,a);
  A.ok(!v.arms.B.closed&&v.arms.B.roll===0);
  return {B_open_F_turn_and_empty_reset_accept:true};
 }catch(e){
  if(k.arm==='F')throw e;
  A.match(e.message,/正交双臂反扭矩支撑未确认/);
  return {B_open_original_gate_reject:e.message};
 }
}
function run(ms){
 let s=S,log=[],rows=[];
 for(const [i,m]of ms.entries()){
  s=approach(s,m,log);
  const a=named(s,m),k=turn(s,m,a);
  const without=bOpenReplay(s,k);
  rows.push({index0:i,move:m,activeArm:a,atThisLayerOriginalBJawClosed:s.arms.B.closed,
             mandatoryAnchor:there(k),negativeOrPositiveQ:k.q,mapping:s.faceMap,without});
  s=step(s,k,log,'layer');
  for(const x of [grip([a],false),{type:'empty-roll',end:{[a]:0}},grip([a],true)])
   s=step(s,x,log,a==='F'?'F local reset':'X local reset');
 }
 const counts=Object.fromEntries(['R','L','F'].map(a=>[a,rows.filter(r=>r.activeArm===a).length]));
 return {moves:ms.length,counts,BRequiredByDigitalLayerGate:counts.R+counts.L,
   BIndependentPhysicalFLayerGate:counts.F,
   originalWholeX_count:log.filter(x=>x.k.type==='whole-flip'&&!x.s.arms.B.closed&&!x.n.arms.B.closed).length,
   xEmptyReturnsOnF_B_count:log.filter(x=>x.k.type==='empty-roll'&&Object.keys(x.k.end).some(k=>k==='R'||k==='L')&&x.s.arms.B.closed&&x.s.arms.F.closed).length,
   B0_all_steps:log.every(r=>r.s.arms.B.roll===0&&r.n.arms.B.roll===0),
   earliestPhysicalF:rows.find(x=>x.activeArm==='F'),
   earliestRorL:rows.find(x=>x.activeArm!=='F'),
   earliestSignedXQuarter:rows.find(x=>x.activeArm!=='F'&&Math.abs(x.negativeOrPositiveQ)===1)};
}
(async()=>{
 const orbit=[S];for(let i=1;i<4;i++)orbit.push(flip(orbit.at(-1),1,[]));
 const coverage={};
 for(const f of Q.FACES){
  const sample=[];
  for(const [i,s]of orbit.entries())for(const suffix of ['', "'", '2']){
   const m=f+suffix,b=approach(s,m,[]),k=turn(b,m,named(b,m));
   A.equal(R.advance(b,k).arms.B.roll,0);
   bOpenReplay(b,k);sample.push(k.arm);
  }
  coverage[f]=[...new Set(sample)];A.equal(coverage[f].length,1);
 }
 A.deepEqual(coverage,{U:['F'],R:['R'],F:['F'],D:['F'],L:['L'],B:['F']});
 const saved={};
 for(const n of ['a','b']){
  const file=P.join(root,base+'stock-technic/turntable/offline-trace/evidence/legal-'+n+'.facelets');
  const text=fs.readFileSync(file,'ascii').trim(),m=await Q.solve(text);
  A.equal(Q.applyMoves(text,m),Q.SOLVED);saved[n]=run(m);
 }
 A.deepEqual(saved.a.counts,{R:3,L:3,F:16});A.deepEqual(saved.b.counts,{R:5,L:5,F:12});
 const Fonly=R.advance(R.advance(S,grip(['B'],false)),grip(['F'],false));
 A.ok(Fonly.arms.R.closed&&Fonly.arms.L.closed);
 for(const q of [-1,1]){const after=R.advance(Fonly,{type:'whole-flip',axis:'x',q});A.ok(!after.arms.B.closed);}
 const cradle=R.advance(S,grip(['R','L'],false));
 A.throws(()=>R.advance(cradle,grip(['B'],false)),/承重/);
 const b0=R.advance(S,grip(['B'],false)),mx=turn(b0,'R','R'),mz=turn(b0,'B','F');
 console.log(JSON.stringify({status:'HOLD read-only existing solver/primitive evidence, no force or continuous clearance',
  workUnderExistingFixedBRouteFromAlreadyLoadedState:true,minimumOneLayerPrimitives:{R:bOpenReplay(S,mx),logicalBPhysicalF:bOpenReplay(S,mz)},
  coverage72:coverage,twoCases:saved,emptyXafterHandoffRequiresF_B:true,
  BOpenForBothSignedWholeX:true,singleBOpeningAfterRLAlreadyOpenRejects:true,
  temporalNote:'Opening the B jaw in the primitive witness never changes any B roll-lock flag in hardware; there is no such measured state in this model. Original working candidate still parks B0.',
  doesNotModifyFirmwareOrCommitCube:true},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
