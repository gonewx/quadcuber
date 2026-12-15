'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const {setup,buildTrace,replayTrace,verifyGrid}=require('./trace600.cjs');
const root=process.env.QC_FROZEN;
const C=setup(root,process.env.QC_600_PROOF_REV);
const samples=[
 'RLLRUULFRBBFLRFUBFBDDBFFLBFDLRRDDBDLDDUFLRUUBUUFRBUDLR',
 'FDUBUBRRRURBLRDBFRFDBRFBDURBRDFDULLFDUUBLFFLLLFLLBDDUU'
];
const invalid='UUUUURUUURURRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB';
let first;
test('600 evidence grid is the exact sampled domain, not arbitrary poses',()=>{
 assert.equal(verifyGrid({a:72.5,q:0,yaw:90}),true);assert.equal(verifyGrid({a:72.25,q:0,yaw:90}),false);
 assert.equal(verifyGrid({a:72.5,q:0,yaw:89.5}),false);assert.equal(verifyGrid({a:90,q:2.25,yaw:90}),true);
 assert.equal(verifyGrid({a:89.5,q:2.25,yaw:90}),false);assert.equal(verifyGrid({a:90,q:12,yaw:450}),true);
});
for(const [i,input] of samples.entries())test('independent legal 54-facelet sample '+(i+1),async()=>{
 const T=await buildTrace(C,input);if(!i)first=T;
 assert.ok(T.algorithm.solved&&T.algorithm.verifiedWithIndependentFaceletReplay);
 assert.deepEqual(T.algorithm.lastPredictedFacelets,C.core.SOLVED);
 assert.ok(T.algorithm.moves.length>10);
 assert.equal(T.frameReplay.verified,true);
 assert.equal(T.input.facelets,input);
 assert.ok(T.geometry.exactGridMatchFrames>0&&T.geometry.exactGridMatchFrames<T.geometry.totalFrames);
 assert.ok(T.stages.some(x=>x.name==='bottom_layer_turn'&&!x.geometry.allFramesOnAuditedGrid));
 assert.ok(T.stages.some(x=>x.name==='whole_flip_x'&&x.geometry.allFramesOnAuditedGrid));
 assert.ok(T.stages.every(x=>x.hardwareHoldReason.length>0&&x.geometry.reason.length>0));
 assert.deepEqual(T.physical,{release:false,actuatorOutput:false,observationsIngested:0,stickersCommitted:0});
 assert.deepEqual(T.states.lastPose.model,{a:0,yaw:0,q:12});assert.deepEqual(T.states.firstPose.model,{a:0,yaw:0,q:12});
});
test('illegal single flipped edge produces no motion plan and no commits',async()=>{
 const T=await buildTrace(C,invalid);
 assert.equal(T.input.valid,false);assert.match(T.input.reason,/棱/);assert.equal(T.algorithm,null);assert.equal(T.stages.length,0);
 assert.equal(T.physical.stickersCommitted,0);
});
test('a changed geometry result, actuator authority, held input pose, or short turn cannot replay',()=>{
 const modifications=[
   t=>{t.stages.find(x=>x.name==='bottom_layer_turn').frames.at(-1).model.yaw=15;},
   t=>{t.stages[0].frames[0].joints.jaw_gear+=.3;},
   t=>{t.physical.stickersCommitted=1;},
   t=>{t.stages.find(x=>x.name==='bottom_layer_turn').geometry.allFramesOnAuditedGrid=true;},
   t=>{t.states.firstPose.model.q=7;},
   t=>{t.sources.proofSHA256='fake';},
 ];
 for(const fn of modifications){const t=structuredClone(first);fn(t);assert.equal(replayTrace(C,t).verified,false);}
});
test('already solved and valid alternate rotated initial pose are supported without presuming a physical state',async()=>{
 const init=[0,Math.SQRT1_2,0,Math.SQRT1_2];
 const t=await buildTrace(C,C.core.SOLVED,{initialQuaternion:init});assert.equal(t.frameReplay.verified,true);assert.equal(t.stages.length,0);assert.equal(t.input.orientation.F,'R');
});
