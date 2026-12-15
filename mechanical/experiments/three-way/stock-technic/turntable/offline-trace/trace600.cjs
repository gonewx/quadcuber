#!/usr/bin/env node
'use strict';
// Standalone kinematics/provenance recorder. No drivers, commands, simulated sensors, or observed sticker state.
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto'),{execFileSync}=require('node:child_process');
const DIR='mechanical/experiments/three-way',BASE='dd9887f89cb694b91a218a5c93368be3f4a5aa34';
const PROOF_FILE=DIR+'/stock-technic/turntable/correction/geekservo-fit/combined-preload/drive-end-n2/572-four-point-mixed-motion-proof.json';
const PROOF_SHA='f5e0cc24613764f3498e34d02ff384f9a53ec2d209c3b7f425cc56d875b2a8d0';
const I=[0,0,0,1],HOME={a:0,yaw:0,q:12},PHYSICAL={release:false,actuatorOutput:false,observationsIngested:0,stickersCommitted:0};
const MODEL={jawOpenMm:12,jawClosedMm:0,nominalRockerLiftDeg:20,stockJawGearDegPer3p2mm:30,nominalCupMotorDegPerDeckDeg:-3};
const FACES='URFDLB', close=(a,b)=>typeof a==='number'&&typeof b==='number'&&Math.abs(a-b)<1e-7;
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),mod=x=>(x%360+360)%360;
const normal=q=>q.map(a=>Math.abs(a)<1e-12?0:a/Math.hypot(...q));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function rotor(k,d){const q=[0,0,0,Math.cos(d*Math.PI/360)];q['xyz'.indexOf(k)]=Math.sin(d*Math.PI/360);return q;}
const QEQ=(q,a)=>Array.isArray(q)&&q.length===4&&(q.every((x,j)=>close(x,a[j]))||q.every((x,j)=>close(x,-a[j])));
const grid=(x,s)=>close(x/s,Math.round(x/s));
function verifyGrid({a,q,yaw}){
 if(![a,q,yaw].every(Number.isFinite)||a<0||a>90||q<0||q>12||!close(mod(yaw),90))return false;
 return (grid(a,.5)&&[0,6,12].some(x=>close(q,x)))||(close(a,90)&&grid(q,.25));
}
function setup(repo,proofRevision='FETCH_HEAD'){
 repo=path.resolve(repo);
 const g=(...argv)=>execFileSync('git',['-C',repo,...argv],{maxBuffer:1024*1024});
 if(g('rev-parse','HEAD').toString().trim()!==BASE)throw Error('Expected the existing pinned dd9887f8 read-only kinematic checkout');
 for(const x of ['core/cube3.js','core/vendor/cube.js','core/vendor/solve.js','turntable/mechanism.js']){
  if(!g('show',BASE+':'+DIR+'/'+x).equals(fs.readFileSync(path.join(repo,DIR,x))))throw Error('Input source different from frozen baseline: '+x);
 }
 const e=g('show',proofRevision+':'+PROOF_FILE),sha=crypto.createHash('sha256').update(e).digest('hex');
 if(sha!==PROOF_SHA)throw Error('Wrong frozen 600 geometry report; do not label sample coverage');
 const j=JSON.parse(e),all=j.mixed_592_native_poses;
 if(j.native_instances!==600||j.physicalAcceptance!==false||j.automaticPoweredRelease!==false||all.sampled_poses!==592||
    all.changed_parts.length!==46||all.nominal_pair_count!==26458||Object.keys(all.strict_nonmating_crossings).length)throw Error('Unexpected geometry proof scope');
 const core=require(path.join(repo,DIR,'core/cube3.js'));
 const {linkage}=require(path.join(repo,DIR,'turntable/mechanism.js')); // geometry only; never calls old compileMove or its booleans
 return {core,linkage,sources:{base:BASE,proofCommit:g('rev-parse',proofRevision).toString().trim(),proofFile:PROOF_FILE,proofSHA256:sha,
   parts:600,auditedGridPoses:592,auditedFocusParts:46,auditedPairs:26458,knownFitExclusions:all.independently_proved_fits_not_counted}};
}

const RULE={
 close_on_cup:['q','cup_projected','actual bilateral pressure and installed actuator not measured'],
 lift_for_reindex:['a','jaw_hypothesis','bilateral support and independent fault capture have no physical observations'],
 empty_cup_reindex:['yaw','jaw_hypothesis','clearance with actual retained cube and fault catch unverified'],
 reseat:['a','jaw_hypothesis','actual cup seating and bilateral load transfer unmeasured'],
 whole_flip_x:['a','jaw_hypothesis','bilateral support and airborne independent catch unverified'],
 release_at_far_seat:['q','cup_projected','no separately acquired dual cup loads or four-end preload'],
 recover_empty_rocker:['a','cup_projected','independent jaw-open and seated-cup reports missing'],
 release_at_home:['q','cup_projected','both clear openings and actual seat not observed'],
 whole_yaw_y:['yaw','yaw_hypothesis','cup support and independently observed open jaws absent'],
 bottom_layer_turn:['yaw','cup_projected','no measured anti-slip torque/force, full signed dial angle or independent before-and-after facelets']
};
const orient=(core,q)=>core.orientationFromQuaternion(normal(q));
function route(core,Q,face){
 const queue=[{Q,via:[]}],seen=new Set();
 while(queue.length){
  const {Q,via}=queue.shift(),v=orient(core,Q),id=[...FACES].map(f=>v[f]).join('');
  if(seen.has(id))continue;seen.add(id);if(v[face]==='D')return via;
  for(const a of ['y','x'])queue.push({Q:qm(rotor(a,90),Q),via:[...via,a]});
 }
 throw Error('unable to find the world D route');
}
function makeFrame(C,J,Q,mode,initialYaw,fraction){
 const X=C.linkage(J.a);
 let center=[0,0,0], q=Q.slice();
 if(mode==='jaw_hypothesis'){center=[0,...X.center];q=qm(rotor('x',X.roll),q);}
 if(mode==='yaw_hypothesis')q=qm(rotor('y',J.yaw-initialYaw),q);
 return {fraction,model:{...J},joints:{table:J.yaw,drive:-3*J.yaw,crank:-J.a,follower:X.follower,
   carriage_y:X.center[0],carriage_z:X.center[1],carriage_roll:X.roll,jaw_left:J.q,jaw_right:J.q,jaw_gear:J.q*30/3.2},
   cube:{center,quaternion:normal(q),supportAssumption:mode},matches600NominalGrid:verifyGrid(J)};
}
function summaryFrames(F){
 const n=F.filter(x=>verifyGrid(x.model)).length,t=F.length;
 return {exactMatchingFrames:n,totalFrames:t, allFramesOnAuditedGrid:n===t,
  status:n===t?'FOCUSED_NOMINAL_SAMPLED_MATCH':n?'PARTIAL_SAMPLED_OVERLAP':'COVERAGE_UNKNOWN',
  reason:n===t?'Matches named CAD frames only, not full mechanism, cube, between-sample clearance, force or hardware.':
   'Does not fully match 600 audit deck=90 modulo 360, at q0/6/12 and 0.5° crank, or crank=90 and q/0.25 integer; no inter- or extrapolation.'};
}
function coverage(stages){
 let total=0,covered=0,segments=0;const byStage={};
 for(const S of stages){
  const g=S.geometry,k=S.name;const b=byStage[k]??={segments:0,frames:0,exactMatches:0};
  b.segments++;b.frames+=g.totalFrames;b.exactMatches+=g.exactMatchingFrames;
  total+=g.totalFrames;covered+=g.exactMatchingFrames;segments+=Number(g.allFramesOnAuditedGrid);
 }
 return {basis:'Matching frozen focused mesh sample poses only; duplicate segment boundary frames counted. Not clearance coverage.',
  totalFrames:total,exactGridMatchFrames:covered,frameEvidenceRatio:total?covered/total:0,
  totalSegments:stages.length,allGridSegments:segments,byStage};
}
const trajectorySpecs={
 close_on_cup:(J,K)=>J.a===0&&J.q===12&&K.q===0,
 lift_for_reindex:(J,K)=>J.a===0&&J.q===0&&K.a===20,
 empty_cup_reindex:(J,K)=>J.a===20&&J.q===0&&[0,90].includes(K.yaw),
 reseat:(J,K)=>J.a===20&&J.q===0&&K.a===0,
 whole_flip_x:(J,K)=>J.a===0&&J.q===0&&J.yaw===90&&K.a===90,
 release_at_far_seat:(J,K)=>J.a===90&&J.q===0&&J.yaw===90&&K.q===12,
 recover_empty_rocker:(J,K)=>J.a===90&&J.q===12&&J.yaw===90&&K.a===0,
 release_at_home:(J,K)=>J.a===0&&J.q===0&&K.q===12,
 whole_yaw_y:(J,K)=>J.a===0&&J.q===12&&close(K.yaw-J.yaw,90),
 bottom_layer_turn:(J,K)=>J.a===0&&J.q===0&&J.yaw===0&&[-90,90,180].includes(K.yaw)
};
const continuation={lift_for_reindex:'empty_cup_reindex',empty_cup_reindex:'reseat',whole_flip_x:'release_at_far_seat',release_at_far_seat:'recover_empty_rocker'};
const count=(k,d)=>Math.ceil(Math.abs(d)/(k==='q'?.25:.5));
const lower=(C,Q,t)=>C.core.worldToLogical('D',orient(C.core,Q))+(Math.abs(t)===180?'2':t<0?"'":'');
function series(C,J,H,K,mode,k){
 const n=count(k,K[k]-J[k]);if(!n)throw Error('empty phase');
 return Array.from({length:n+1},(_,i)=>{
  const u=i/n,j={...J,[k]:i===n?K[k]:J[k]+(K[k]-J[k])*u};
  return makeFrame(C,j,H,mode,J.yaw,u);
 });
}
const initialHeader=(C,Q)=>makeFrame(C,HOME,Q,'cup_projected',0,0);
async function buildTrace(C,input,{initialQuaternion=I}={}){
 const c=C.core,v=c.validateState(input),fixed={schema:'quadcuber-600-trace/v1',mode:'OFFLINE_ONLY_HOLD',physical:{...PHYSICAL}};
 if(!v.valid)return {...fixed,input:{valid:false,reason:v.reason},algorithm:null,stages:[],geometry:coverage([])};
 const firstQ=normal(initialQuaternion);
 const first=initialHeader(C,firstQ),positions=[];let J={...HOME},Q=firstQ,seq=0,S=v.state;
 const moves=await c.solve(v.state);
 function add(name,value){
  const [k,mode,reason]=RULE[name],H={...J,[k]:value};
  if(!trajectorySpecs[name](J,H))throw Error('invalid projected '+name);
  const F=series(C,J,Q,H,mode,k), s={name,seq,geometry:summaryFrames(F),hardwareHoldReason:reason,firstPose:F[0],lastPose:F.at(-1),frames:F};
  if(name==='whole_flip_x'||name==='whole_yaw_y')Q=F.at(-1).cube.quaternion.slice();
  if(name==='bottom_layer_turn'){
   const m=lower(C,Q,H.yaw-J.yaw),next=c.applyMove(S,m);
   s.predictionOnly={before:S,move:m,after:next};S=next;
  }
  J=H;positions.push(s);
 }
 function closeBoth(){if(J.q!==0)add('close_on_cup',0);}
 function openBoth(){if(J.q!==12)add('release_at_home',12);}
 function reindex(yaw){
  if(J.yaw===yaw)return;
  closeBoth();add('lift_for_reindex',20);add('empty_cup_reindex',yaw);add('reseat',0);
 }
 for(const m of moves){
  for(const a of route(c,Q,m[0])){
   if(a==='x'){reindex(90);closeBoth();add('whole_flip_x',90);add('release_at_far_seat',12);add('recover_empty_rocker',0);}
   else {openBoth();add('whole_yaw_y',J.yaw+90);}
  }
  reindex(0);closeBoth();add('bottom_layer_turn',m.endsWith('2')?180:m.endsWith("'")?-90:90);
  reindex(0);openBoth();seq++;
 }
 const T={...fixed,input:{valid:true,facelets:v.state,orientation:orient(c,firstQ),quaternion:firstQ},sources:C.sources,model:MODEL,
  algorithm:{moves,lastPredictedFacelets:S,solved:S===c.SOLVED,verifiedWithIndependentFaceletReplay:c.applyMoves(v.state,moves)===c.SOLVED},
  geometry:coverage(positions),states:{firstPose:first,lastPose:positions.at(-1)?.lastPose??first},stages:positions};
 T.frameReplay=replayTrace(C,T);if(!T.frameReplay.verified)throw Error(T.frameReplay.reason);return T;
}
function replayTrace(C,T){
 const c=C.core,no=reason=>({verified:false,reason});
 try{
  if(T.schema!=='quadcuber-600-trace/v1'||T.mode!=='OFFLINE_ONLY_HOLD'||!eq(T.physical,PHYSICAL)||!eq(T.sources,C.sources)||!eq(T.model,MODEL))return no('unsupported evidence provenance or any physical authority');
  if(!T.input.valid||!c.validateState(T.input.facelets).valid||!eq(T.input.orientation,orient(c,T.input.quaternion)))return no('malformed input');
  const first=initialHeader(C,T.input.quaternion);
  if(!eq(first,T.states.firstPose))return no('wrong input pose');
  let J={...HOME},Q=T.input.quaternion,S=T.input.facelets,seq=0,next=null,turned=false;
  for(const st of T.stages){
   const [key,mode,r]=RULE[st.name]||[],K=st.lastPose?.model;
   if(!key||!K||st.seq!==seq||(next&&next!==st.name)||st.hardwareHoldReason!==r||!trajectorySpecs[st.name](J,K))return no('invalid phase '+st.name);
   const E=series(C,J,Q,K,mode,key);
   if(E.length!==st.frames.length||!eq(st.firstPose,st.frames[0])||!eq(st.lastPose,st.frames.at(-1)))return no('phase endpoints truncated');
   for(let i=0;i<E.length;i++){
    const e=E[i],f=st.frames[i];
    if(!eq(f.model,e.model)||!eq(f.joints,e.joints)||!QEQ(f.cube.quaternion,e.cube.quaternion)||
       !eq(f.cube.center,e.cube.center)||f.cube.supportAssumption!==e.cube.supportAssumption||f.fraction!==e.fraction||
       f.matches600NominalGrid!==e.matches600NominalGrid)return no('changed pose or evidence at '+st.name+' frame '+i);
   }
   if(!eq(st.geometry,summaryFrames(E)))return no('inflated geometry evidence at '+st.name);
   if(st.name==='whole_yaw_y'||st.name==='whole_flip_x')Q=E.at(-1).cube.quaternion.slice();
   if(st.name==='bottom_layer_turn'){
    const m=lower(C,Q,K.yaw-J.yaw),A=c.applyMove(S,m);
    if(turned||m!==T.algorithm.moves[seq]||!eq(st.predictionOnly,{before:S,move:m,after:A}))return no('bottom-layer axis does not derive the logical move');
    S=A;turned=true;
   }else if(st.predictionOnly)return no('non-layer stage cannot change prediction');
   if(st.name==='release_at_home'&&K.yaw===0&&turned){seq++;turned=false;}
   next=continuation[st.name]||null;J=K;
  }
  if(turned||next||seq!==T.algorithm.moves.length||S!==c.SOLVED||!T.algorithm.solved||!T.algorithm.verifiedWithIndependentFaceletReplay||
       !eq(J,HOME)||S!==T.algorithm.lastPredictedFacelets||!eq(T.states.lastPose,T.stages.at(-1)?.lastPose??first)||!eq(T.geometry,coverage(T.stages)))return no('missing restore, solution, or end evidence');
  return {verified:true,stagesReplayed:T.stages.length,mathematicalLayerTransitions:seq,physicalStickerUpdates:0};
 }catch(e){return no(e.message);}
}
module.exports={setup,buildTrace,replayTrace,verifyGrid};
if(require.main===module)(async()=>{
 const [act,repo,file,...opt]=process.argv.slice(2);
 if(!act||!repo)throw Error('usage: node trace600.cjs plan <frozen-checkout> <facelets.txt|-> [--summary] | replay <frozen-checkout> <trace.json>');
 const C=setup(repo,process.env.QC_600_PROOF_REV||'FETCH_HEAD');
 if(act==='plan'){
  const out=await buildTrace(C,fs.readFileSync(file&&file!=='-'?file:0,'utf8'));
  if(opt.includes('--summary')){const {stages,...rest}=out;console.log(JSON.stringify(rest,null,2));}else console.log(JSON.stringify(out));
  if(!out.input.valid)process.exitCode=2;
 }else if(act==='replay'){
  const out=replayTrace(C,JSON.parse(fs.readFileSync(file,'utf8')));console.log(JSON.stringify(out,null,2));if(!out.verified)process.exitCode=3;
 }else throw Error('unknown offline verb');
})().catch(e=>{console.error(e.message);process.exitCode=1;});
