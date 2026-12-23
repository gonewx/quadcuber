#!/usr/bin/env node
/* Offline planning and sticker replay, never issues motor commands.
   Run: node audit-bottom-route-replay.cjs [54-facelet string ...]
   For two historical fixtures leave args empty.
   Real machine: F+ is carrier R_y(+90); Y± rotates whole seated cube only;
   D turns lower layer only, remaining two layers need verified independent grip.
   Every planned macro is HOLD, not a verified mechanical command. */
'use strict';
const assert=require('node:assert/strict');
const C=require(process.env.QC_CUBE3_CORE || '../../../core/cube3.js');
const faces='URFDLB', normal={U:[0,0,-1],R:[0,-1,0],F:[1,0,0],D:[0,0,1],L:[0,1,0],B:[-1,0,0]};
const rotate={
  'Y+':([x,y,z])=>[y,-x,z],
  'Y-':([x,y,z])=>[-y,x,z],
  'F+':([x,y,z])=>[z,y,-x]
};
const grids={
 U:(r,c)=>[r-1,1-c,-1],R:(r,c)=>[1-c,-1,r-1],F:(r,c)=>[1,1-c,r-1],
 D:(r,c)=>[1-r,1-c,1],L:(r,c)=>[c-1,1,r-1],B:(r,c)=>[-1,c-1,r-1]
};
const grid=Array.from(faces).flatMap(f=>Array.from({length:9},(_,i)=>[grids[f](Math.floor(i/3),i%3),normal[f]]));
const keys=new Map(grid.map(([p,n],i)=>[p.join(',')+';'+n.join(','),i]));
const allTurn=(s,rot,where=()=>true)=>{
 const out=Array(54);
 for(let i=0;i<54;i++){
  const [p,n]=grid[i];
  const [q,v]=where(p)?[rot(p),rot(n)]:[p,n];
  const at=keys.get(q.join(',')+';'+v.join(','));
  assert.notEqual(at,undefined);
  assert.equal(out[at],undefined);
  out[at]=s[i];
 }
 return out.join('');
};
const orientation=s=>[...faces].map((_,i)=>s[i*9+4]).join('');
function macros(start,target){
 const seen=new Set([orientation(start)]),q=[[start,[]]];
 for(let i=0;i<q.length;i++){
  const [s,route]=q[i];
  if(orientation(s)[3]===target)return route;
  for(const [cmd,rot] of Object.entries(rotate)){
   const n=allTurn(s,rot),o=orientation(n);
   if(!seen.has(o)){seen.add(o);q.push([n,[...route,cmd]]);}
  }
 }
 throw Error('target face unreachable');
}
// Physical bottom (+Z) clockwise from below means world rotation -90°.
const bottomCW=([x,y,z])=>[y,-x,z];
function bottom(s,q){
 for(let i=0;i<(q+4)%4;i++)s=allTurn(s,bottomCW,p=>p[2]===1);
 return s;
}
// Reorient an intrinsic facelet state with the accumulated whole-cube rotations.
const reposition=(s,rotations)=>rotations.reduce((v,cmd)=>allTurn(v,rotate[cmd]),s);
const qTurns=m=>m.endsWith('2')?2:m.endsWith("'")?-1:1;
const held=Object.freeze({
 'H90':'from low q0 OPEN unload on seated cup; positively hold open; undock; rise empty with A, high support & couple; rotate empty +90; settle; decouple and lower empty to size-adjusted seat; dock q90 and close independently; confirm pressure restricted to upper two layers before bottom turn',
 'H0':'after D turn stop B and verify bottom movement; support/cup seated; release q90 jaws and positively retain open; undock; lift empty; high latch/engage rotation; rotate empty −90; settle/disengage/lower low q0',
 'Y+':'cube seated; both wrists open and clear; B whole yaw; settle, orientation check',
 'Y-':'cube seated; both wrists open and clear; B whole yaw; settle, orientation check',
 'F+':'q0 seat/close and retain both jaws; undock; lift with A support; high latch; engage rotor; rotate +90; settle; disengage; support/lower; q90 seat verified; dock/open and retain; empty lift, reverse and lower q0',
 'D':'cube seated; fixture holds upper 2 layers without touching bottom; B bottom turn only; settle; independently rescan; do not assume commanded motion is actual'
});
async function plan(facelets) {
 assert.equal(C.validateState(facelets).valid,true,'illegal 54-facelet input');
 const solution=await C.solve(facelets);
 let logical=facelets,world=facelets,rotations=[];
 const steps=[];
 for(const move of solution){
  const route=macros(world,move[0]),before=orientation(world),orientationEvidence=[];
  for(const cmd of route){
   world=allTurn(world,rotate[cmd]);rotations.push(cmd);
   assert.equal(world,reposition(logical,rotations),'whole rotation changed intrinsic state');
   orientationEvidence.push({cmd,worldFacelets:world,orientation:orientation(world),requires:held[cmd]});
  }
  assert.equal(orientation(world)[3],move[0]);
  let q=qTurns(move);
  const worldBeforeTurn=world;
  const gripAction={sequence:['H90','D','H0'],reorientationOfCube:false,required:[held.H90,held.D,held.H0],status:'HOLD: q90 grip plane and forward empty motion not qualified'};
  world=bottom(world,q);
  logical=C.applyMove(logical,move);
  assert.equal(world,reposition(logical,rotations),'wrong layer or signed turn');
  assert.equal(C.validateState(logical).valid,true);
  steps.push({move,before,route,orientationEvidence,worldBottom:'D',signedQuarterTurns:q,nominalWorldZDegrees:-90*q,worldBeforeTurn,worldAfterTurn:world,logicalAfter:logical,requires:held.D,gripAction});
 }
 assert.equal(logical,C.SOLVED);
 assert.equal(world,reposition(C.SOLVED,rotations));
 return {facelets,solution,steps,logicalFinal:logical,worldFinal:world,mechanical:'HOLD_NOT_EXECUTED'};
}
const fixtures=['LRBRUDRLDLBUDRUDLFBFFBFLDRLFBBFDUBDRUDDULLLRRRUFBBFUFU','LDDRUUULLBFRRRFRRURUUDFDDBDLUBFDBFBRDUFLLLURFFFBLBBBDL'];
async function main(){
 // All 18 legal turns at all 24 logical orientations compare against independent fixed-center core.
 const queue=[[C.SOLVED,[]]],seen=new Set([faces]);
 for(let i=0;i<queue.length;i++){
  const [s,rs]=queue[i];
  for(const [cmd,rot] of Object.entries(rotate)){
   const n=allTurn(s,rot),o=orientation(n);
   if(!seen.has(o)){seen.add(o);queue.push([n,[...rs,cmd]]);}
  }
 }
 assert.equal(queue.length,24);
 const testState=fixtures[0];
 let checks=0;
 for(const [,rs] of queue)for(const f of faces)for(const su of ['',"'",'2']){
  let s=reposition(testState,rs),r=[...rs];
  for(const cmd of macros(s,f)){s=allTurn(s,rotate[cmd]);r.push(cmd);}
  const m=f+su,q=qTurns(m);
  assert.equal(bottom(s,q),reposition(C.applyMove(testState,m),r),'signed layer mismatch: '+m+' '+rs);
  checks++;
 }
 assert.equal(checks,432);
 const inputs=process.argv.slice(2).length?process.argv.slice(2):fixtures;
 const cases=[];
 for(const f of inputs)cases.push(await plan(f));
 if(!process.argv.slice(2).length)assert.deepEqual(cases.map(c=>c.solution.length),[14,9]);
 console.log(JSON.stringify({status:'HOLD: offline sticker replay only; no motor commands',orientationConvention:normal,independentSignedLayerChecks:checks,physicalTrials:0,cases},null,2));
}
main().catch(err=>{console.error(err);process.exitCode=1;});
