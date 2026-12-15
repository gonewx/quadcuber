'use strict';
const path=require('node:path');
const assert=require('node:assert/strict');
const project=path.resolve(process.argv[2]||'/tmp/qc-stock-base');
const base=path.join(project,'mechanical','experiments','three-way');
const q=require(path.join(base,'core','cube3.js'));
const tool=require(path.join(base,'turntable','mechanism.js'));
const record = caseType => ({
 no_current_layer_support:'grip', incomplete_rotation:'incomplete',
 cube_not_confirmed_seated:'seat', wrong_nominal_clearance:'collision',
 latch_not_confirmed:'latch',
})[caseType];
(async()=>{
 const state=q.fromMoves("R U B2 L' D");
 const solution=await q.solve(state), list=[];
 for(const [caseType,fault] of Object.entries({no_current_layer_support:'grip',incomplete_rotation:'incomplete',cube_not_confirmed_seated:'seat',wrong_nominal_clearance:'collision',latch_not_confirmed:'latch',nominal_only:null})){
  let context=tool.initial(), ended, prior=state, trace=[];
  let run=q.createRun({state,solution,compileMove:req=>{
   const p=tool.compileMove(context,{...req,fault});
   context=p.context;return p;
  }});
  while(!run.snapshot().done&&trace.length<1700){
   const {event,snapshot}=run.step();
   trace.push({event:event?.type??null,reason:event?.reason??snapshot.reason,stateChanged:snapshot.state!==prior});
   if(snapshot.state!==prior)assert.equal(event.type,'layer_turn_complete');
   prior=snapshot.state;
  }
  ended=run.snapshot();
  assert.equal(ended.done,true);
  if(fault){assert.equal(ended.failed,true);assert.equal(ended.completed,0);assert.equal(ended.state,state);}
  else{assert.equal(ended.failed,false);assert.equal(ended.completed,solution.length);assert.equal(ended.state,q.SOLVED);}
  list.push({caseType,fault,done:ended.done,failed:ended.failed,completed:ended.completed,solved:ended.solved,
    stickerUnchanged:ended.state===state,events:trace.length,terminal:trace.at(-1),n_layer_candidates:trace.filter(e=>e.event==='turn_layer').length,
    physicalAcceptance:false});
 }
 console.log(JSON.stringify({scope:'Frozen existing two-phase real cube solver + mechanism adapter, nominal feedback only; not hardware sensing.',rows:list},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
