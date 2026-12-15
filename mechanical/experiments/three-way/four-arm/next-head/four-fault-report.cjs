'use strict';
// Run-on-demand machine-readable QA only; does not refer to a real new-head part or sample.
const P=require('./four-protocol.cjs');
const Q=require('../../core/cube3.js');
const {load,walk}=require('./four-fixture.cjs');
const input=Q.fromMoves("F'");
const faults=[
 ['single_hold_loss',p=>{p.arms.R.retainedWithoutDrive=false;}],
 ['wrong_layer',p=>{p.arms.B.staysInsideLayer=false;}],
 ['unknown_clearance',p=>{p.sweep.complete=false;}]
];
const rows=faults.map(([id,inject])=>{
 let shutter=load(), digital=null;
 const run=Q.createRun({state:input,solution:['F'],compileMove:req=>{
  digital=walk(shutter,P.plan(shutter,{type:'turn',...req}),(p,step)=>{if(step.type==='turn-layer')inject(p);});
  shutter=digital.state; return digital;
 }});
 while(!run.snapshot().done)run.step();
 const z=run.snapshot(), failure=digital.events.at(-1);
 if(!z.failed||z.completed||z.state!==input||failure.type!=='blocked')throw Error('Fault test committed: '+id);
 return {id,failed:z.failed,completed:z.completed,stickerInvariant:z.state===input,solved:z.solved,reason:failure.reason,mechanicalPhase:shutter.fault.step,carrierAfterFault:shutter.carrier,autoMove:P.recovery.autoMove,autoRelease:P.recovery.autoRelease};
});
console.log(JSON.stringify({scope:'synthetic digital fault fixture, not native geometry or a physical test',hardwarePermission:false,rows},null,2));
