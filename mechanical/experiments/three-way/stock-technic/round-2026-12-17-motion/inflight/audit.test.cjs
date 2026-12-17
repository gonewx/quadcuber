'use strict';
const assert=require('node:assert/strict'), {test}=require('node:test');
const original=require('../observations/contract.cjs');
const frozen=original.cases().find(x=>original.run(x).reason==='OK_SIMULATED');
const {adjudicate}=require('node:fs').existsSync(__dirname+'/audit.cjs')?require('./audit.cjs'):{adjudicate:original.run};
function input(sign=-1){
 const f=structuredClone(frozen);
 if(sign===1){ f.target=-f.target; for(const role of ['cupYaw','cubeYaw'])f.after.signals[role].value=f.after.signals[role].value.toReversed().map(v=>-v); }
 const from=f.start.now,to=f.after.signals.cupYaw.captured[1];
 const bands=[from,60,80,to];
 f.inflight=bands.slice(0,-1).map((lo,i)=>({from:lo,to:bands[i+1],request:f.start.request,session:f.start.session,
  model:f.start.model,binding:f.start.binding,clock:f.start.clock, source:'continuous-coverage-injected-only',
  left:'OPEN',right:'OPEN',cupSeat:'SUPPORTED'}));
 return f;
}
function scenario(id,sign){ const f=input(sign), mid=f.inflight[1];
 switch(id){
 case 'control':break;
 case 'right-down-then-recovers': mid.right='NOT_OPEN';break;
 case 'left-occluded-then-recovers': mid.left='OCCLUDED';break;
 case 'seat-lost-then-recovers': mid.cupSeat='NOT_SUPPORTED';break;
 case 'no-frame-then-recovers': f.inflight.splice(1,1);break;
 case 'stale-coverage-gap': f.inflight[0].to=59;break;
 case 'foreign-capture': mid.request='unrelated-placement';break;
 case 'reordered-intervals': [f.inflight[1],f.inflight[2]]=[f.inflight[2],f.inflight[1]];break;
 case 'mere-camera-snapshot': mid.source='single-frame';break;
 case 'uncovered-tail': f.inflight[2].to--;break;
 case 'missing-intervals': delete f.inflight;break;
 default: throw new Error(id);
 } return f;
}
const cases={
 'right-down-then-recovers':'RIGHT_NOT_OPEN','left-occluded-then-recovers':'LEFT_OPEN_UNPROVEN',
 'seat-lost-then-recovers':'CUP_SUPPORT_UNPROVEN','no-frame-then-recovers':'INFLIGHT_GAP',
 'stale-coverage-gap':'INFLIGHT_GAP','foreign-capture':'INFLIGHT_BINDING','reordered-intervals':'INFLIGHT_GAP',
 'mere-camera-snapshot':'INFLIGHT_BINDING','uncovered-tail':'INFLIGHT_GAP','missing-intervals':'INFLIGHT_GAP'};
const endpoints=f=>JSON.stringify([f.start,f.before,f.after]);
if(require.main!==module||!process.argv.includes('--report')){
 for(const sign of [-1,1]){
  test(`intact ${sign} simulated path updates only simulated yaw`,()=>{
   const f=scenario('control',sign); const d=adjudicate(f);assert.equal(d.reason,'OK_SIMULATED');
   assert.equal(d.after.yaw,f.target);assert.equal(d.before.layers,d.after.layers);
   assert.equal(d.layerUpdates,0);assert.equal(d.hardwareCommands,0);
  });
  for(const [id,reject] of Object.entries(cases)) test(`${sign}: ${id} does not update simulated state`,()=>{
   const f=scenario(id,sign);assert.equal(endpoints(f),endpoints(input(sign)));
   assert.equal(original.run(f).reason,'OK_SIMULATED');
   const d=adjudicate(f);assert.equal(d.reason,reject);assert.equal(d.after,d.before);assert.equal(d.yawUpdated,false);
   assert.equal(d.hardwareCommands,0);assert.equal(d.layerUpdates,0);
   assert.equal(d.realHardwareStoppedVerified,false);
  });
 }
 test('new offline guard cannot convert an invalid post observation into a pass',()=>{
  const f=input();f.after.signals.cubeYaw.value=[-.1,.1];
  const d=adjudicate(f);assert.equal(d.reason,'CUBE_NOT_FOLLOWING');assert.equal(d.yawUpdated,false);
 });
}
if(require.main===module&&process.argv.includes('--report')){
 const rows=[];for(const sign of [-1,1])for(const id of ['control',...Object.keys(cases)]){
  const f=scenario(id,sign), legacy=original.run(f), refined=adjudicate(f);
  rows.push({sign,id,unchangedStartAndEndFromControl:endpoints(f)===endpoints(input(sign)),
   model:f.start.model,beforeAfterYaw:[refined.before.yaw,refined.after.yaw],
   sourceIntervalFixture:f.inflight??null,legacy:legacy.reason,refined:refined.reason,
   fixtureFaultTick:refined.firstUnprovenTick??null,hardwareCommands:refined.hardwareCommands,
   layerUpdates:refined.layerUpdates,actualHardwareStoppedVerified:false});
 }
 console.log(JSON.stringify({status:'HOLD_OFFLINE_NOT_A_STOP_CONTROLLER',
    limits:['Injected interval labels are not evidence of real continuous physical state','No speed, braking, sustained support or sensors asserted','No physical dispatch/stop observed'],rows},null,2));
}
