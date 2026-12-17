'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test');
const E=require('../../observations/contract.cjs');
const cube=require('../../repo-root.cjs').load('core/cube3.js');
const f=E.cases().find(c=>E.run(c).reason==='OK_SIMULATED');
const {evaluate}=require('node:fs').existsSync(__dirname+'/recovery.cjs')?require('./recovery.cjs'):{evaluate: events=>events.map(()=>E.run(f))};
const scenario=(move,sign=1)=>{
 const p=structuredClone(f);p.start.request='old'; const h=Math.SQRT1_2;
 const base={type:'START_MIRROR',request:'old',model:p.start.model,clock:'sim-tick',tick:40};
 const fault={type:'OBSERVATION_LOST',request:'old',tick:60,reason:'LEFT_OPEN_UNPROVEN'};
 const recovery={type:'REVIEW_INDEPENDENT_EVIDENCE',mode:'INJECTED_ONLY',sourceRequest:'old',request:'review-1',
   model:p.start.model,clock:'sim-tick',tick:90,capture:89,channels:{
    rest:{token:'absolute-cup-rest',value:'STOP_WITNESSED'},seat:{token:'independent-support',value:'SUPPORT_WITNESSED'},
    pose:{token:'absolute-cube-orientation',value:[0,sign*h,0,h]},state54:{token:'independent-six-faces',value:cube.fromMoves(move)}
   }};
 return {base,fault,recovery};
};
const invalid=(recovery,id)=>{
 const x=structuredClone(recovery);
 switch(id){
 case 'wrong-run':x.sourceRequest='other';break;
 case 'pre-fault-capture':x.capture=58;break;
 case 'missing-actual-rest':delete x.channels.rest;break;
 case 'support-not-proven':x.channels.seat.value='UNKNOWN';break;
 case 'undetermined-absolute-pose':x.channels.pose.value=[0,Math.sin(Math.PI/16),0,Math.cos(Math.PI/16)];break;
 case 'illegal-color-configuration':x.channels.state54.value='U'.repeat(54);break;
 case 'one-shared-observation':x.channels.pose.token=x.channels.rest.token;break;
 default:throw Error(id);
 }return x;
};
function readback(s){return {type:'LATE_END',request:'old',tick:80,endpoint:E.run(f).reason};}
function record(){
 const table=[];
 for(const [moves,sign] of [['U R2 F D\'',1],['R\' D2 B U',-1]]) {
  const s=scenario(moves,sign);
  for(const id of ['no-review','wrong-run','pre-fault-capture','missing-actual-rest','support-not-proven',
                   'undetermined-absolute-pose','illegal-color-configuration','one-shared-observation','qualified']){
   const seq=[s.base,s.fault,readback(s),{type:'AUTO_HOME',request:'old',tick:81},
     {type:'RESUME',request:'old',tick:82}];
   if(id!=='no-review') seq.push(id==='qualified'?s.recovery:invalid(s.recovery,id));
   seq.push({type:'REPLAN_REVIEW_ONLY',request:'old',recoveryId:'review-1',tick:91},
     {type:'REPLAN_REVIEW_ONLY',request:'new-1',recoveryId:'review-1',tick:92});
   table.push({id,sign,scenario:seq,trace:evaluate(seq)});
  }
 }
 return table;
}
if(!process.argv.includes('--report')) {
 test('recovery cannot automatically resume, reset or accept the late original completion',()=>{
  const s=scenario('R U F'); const logs=evaluate([s.base,s.fault,readback(s),
   {type:'AUTO_HOME',request:'old',tick:81},{type:'RESUME',request:'old',tick:82}]);
  assert.equal(logs[1].mode,'FAULT_LATCHED');assert.ok(logs.slice(1).every(x=>x.mode==='FAULT_LATCHED'));
  assert.deepEqual(logs[4].currentPhysicalPose,null);assert.equal(logs[4].mayIssueHardware,false);
 });
 test('only independent and fresh absolute pose/legal-scan review can become a new idle reference',()=>{
  const rows=record();assert.equal(rows.length,18);
  const state=r=>r.trace.at(-1);
  for(const r of rows.filter(r=>r.id!=='qualified')) {assert.equal(state(r).mode,'FAULT_LATCHED');assert.equal(state(r).candidate,null);}
  const q=rows.filter(r=>r.id==='qualified');
  for(const r of q) {
   const x=state(r);assert.equal(r.trace[5].mode,'REFERENCE_REVIEWED_NOT_RUNNING');
   assert.equal(r.trace[6].reason,'FAULTED_REQUEST_MAY_NOT_BE_REUSED');
   assert.equal(x.mode,'NEW_PLAN_REVIEW_ONLY');assert.equal(x.planReview.request,'new-1');
   assert.equal(x.simulatedOrientationUpdates,0);assert.equal(x.simulatedLayerUpdates,0);
   assert.equal(x.currentPhysicalPose,null);assert.equal(x.mayIssueHardware,false);
  }
  assert.notDeepEqual(state(q[0]).candidate.orientation,state(q[1]).candidate.orientation);
  assert.notEqual(state(q[0]).candidate.facelets,state(q[1]).candidate.facelets);
 });
} else console.log(JSON.stringify({scope:'SIMULATION_POLICY_ONLY_NO_PHYSICAL_STOP_OR_RESET',runs:record()},null,2));
