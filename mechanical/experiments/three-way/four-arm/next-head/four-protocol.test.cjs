'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const P=require('./four-protocol.cjs');
const {I,fixtureEvidence,walk,load}=require('./four-fixture.cjs');
test('两自由度的数字夹具证明先接再落托盘，物理 B 只提交世界 F',()=>{
 assert.deepEqual(P.AXES,['jaw','roll']);
 let state=load(); assert.equal(state.tray,'down');assert.equal(state.carrier,'x');
 const program=P.plan(state,{type:'turn',move:'F',seq:0,actionId:'solve-F'});
 const r=walk(state,program);
 assert.equal(r.events.filter(e=>e.type==='layer_turn_complete').length,1);assert.equal(r.state.seq,1);
 assert.equal(r.events.find(e=>e.type==='layer_turn_complete').driveJoint.id,'B_roll');
 assert.equal(r.events.find(e=>e.type==='layer_turn_complete').worldFace,'F');
 assert.deepEqual(r.state.orientation,I);
});
test('丢一腕、错层、无连续正间隙、无独立接方及伪造硬挡都不提交',()=>{
 for(const patch of [
  (p)=>{p.arms.R.retainedWithoutDrive=false;},(p)=>{p.arms.B.staysInsideLayer=false;},(p)=>{p.sweep={id:'only-unverified-view',complete:false,lowerGapMm:.2};},
  (p)=>{p.catcher.interceptsSingleLoss=false;},(p)=>{p.rollGuards.hardEndStops=false;},(p)=>{p.drive.worldFace='B';}
 ]){
  const s=load(),r=walk(s,P.plan(s,{type:'turn',move:'F',seq:0,actionId:'fail-F'}),(p,step)=>{if(step.type==='turn-layer')patch(p);});
  assert.equal(r.state.seq,0);assert.equal(r.events.at(-1).type,'blocked');assert.equal(r.state.fault!==null,true);
  assert.equal(r.events.some(e=>e.type==='layer_turn_complete'),false);
 }
});
test('夹具更换是新对接前不放旧对；整方翻只换方向且要求同轴成对同步',()=>{
 const s=load();
 const transfer=P.plan(s,{type:'transfer',pair:'z',actionId:'to-Z'});
 const stopped=walk(s,transfer,(p,step)=>{if(step.type==='transfer')p.arms.F.noSlip=false;});
 assert.equal(stopped.state.carrier,'x');assert.equal(stopped.events.at(-1).type,'blocked');
 const reindex=P.plan(s,{type:'flip',sign:1,actionId:'flip'});
 const valid=walk(s,reindex);assert.equal(valid.state.orientation.U,'F');assert.equal(valid.state.seq,s.seq);
 const bad=walk(s,reindex,(p,step)=>{if(step.type==='whole-index')p.whole.anglesDeg.L=-90;});
 assert.equal(bad.events.at(-1).type,'blocked');assert.deepEqual(bad.state.orientation,I);
});
test('掉电、未知状态和过期证据不会盲开、盲回零或产生提交',()=>{
 const s=load(), t=P.plan(s,{type:'turn',move:"F'",seq:0,actionId:'s'});
 const ev=fixtureEvidence(s,t.steps[0]);ev.health={powerLost:true};
 const res=P.advance(s,t,ev);
 assert.equal(res.state.carrier,'x');assert.equal(res.state.seq,s.seq);assert.equal(res.event.type,'blocked');
 assert.equal(res.recovery.autoMove,false);assert.equal(res.recovery.autoRelease,false);assert.equal(res.recovery.requireReconcile,true);
 assert.throws(()=>P.plan(res.state,{type:'unload',actionId:'unl'}),/核对/);
 ev.health={};ev.stepId='expired phase';assert.equal(P.advance(s,t,ev).event.type,'blocked');
});


test('合成的真实关节姿态事件可被共用核心接受；撤夹前不提前结束',()=>{
 const Q=require('../../core/cube3.js');
 let physical=load();
 const initial=Q.fromMoves("F'");
 const run=Q.createRun({state:initial,solution:['F'],compileMove:req=>{
   const out=walk(physical,P.plan(physical,{type:'turn',...req}));
   physical=out.state;
   return out;
 }});
 let saw=false;
 while(!run.snapshot().done){
  const r=run.step();
  assert.equal(r.snapshot.failed,false,r.snapshot.reason);
  if(r.event.type==='layer_turn_complete'){saw=true;assert.equal(r.snapshot.done,false);}
 }
 assert.ok(saw);assert.equal(run.snapshot().state,Q.SOLVED);assert.equal(physical.seq,1);
});
test('协议没有抬托盘接管或旋转的同槽捷径',()=>{
 const s=load(), protocol=P.plan(s,{type:'unload',actionId:'take-out'});
 assert.deepEqual(protocol.steps.map(x=>x.type),['raise-tray','release-pair','unload']);
 const failure=walk(s,protocol,(p,f)=>{if(f.type==='raise-tray')p.tray.locked=false;});
 assert.equal(failure.events.at(-1).type,'blocked');assert.equal(failure.state.carrier,'x');assert.equal(failure.state.loaded,true);
 const good=walk(s,protocol);
 assert.equal(good.state.loaded,false);assert.equal(good.state.carrier,null);
});


test('全部 18 种外层动作为数字夹具个例，先验承力与世界面分别核对',()=>{
 for(const f of 'URFDLB')for(const suffix of ['',"'",'2']){
  const s=load(), move=f+suffix, r=walk(s,P.plan(s,{type:'turn',move,seq:0,actionId:'all-'+move}));
  assert.equal(r.state.fault,null,r.events.at(-1).reason);
  assert.equal(r.state.seq,1);
  assert.equal(r.events.filter(e=>e.type==='layer_turn_complete').length,1);
 }
});
test('两腕同终点、中间失步仍阻断，旧证据不能用于同名新计划',()=>{
 const s=load(), p=P.plan(s,{type:'flip',sign:1,actionId:'same-name'});
 const ev=fixtureEvidence(s,p.steps[0]); const frames=ev.frames.slice();
 frames[1]={...frames[1],pose:{...frames[1].pose,L_roll:0}};
 const bad=P.advance(s,p,{...ev,frames});
 assert.equal(bad.event.type,'blocked');assert.equal(bad.state.seq,s.seq);
 const first=P.advance(s,p,ev);
 assert.equal(first.finished,true);
 assert.equal(first.state.fault,null);
 const next=P.plan(first.state,{type:'flip',sign:-1,actionId:'same-name'});
 assert.notEqual(next.steps[0].id,p.steps[0].id);
 assert.equal(P.advance(first.state,next,ev).event.type,'blocked');
});

