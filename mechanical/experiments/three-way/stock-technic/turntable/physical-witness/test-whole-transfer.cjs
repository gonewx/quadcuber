'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path');
const {verifyWholeTransfer}=require('./verify-whole-transfer.cjs');
const core=require(path.join(process.env.QC_FROZEN||'/tmp/qc-stock-base','mechanical/experiments/three-way/core/cube3.js'));
function fixture(axis='X'){
 const b=1,a=Math.sqrt(.5), seen=core.orientationFromQuaternion(axis==='X'?[a,0,0,a]:[0,a,0,a]);
 let ms=b;
 function f(phase,L,R,C){ms+=10;return {source:'independent_sensor_record',hazard:false,phase,ms,
    left:{channel:'L',ms,truth:L},right:{channel:'R',ms,truth:R},cup:{channel:'C',ms,truth:C}};}
 const frames=axis==='X'?
 [f('cup_ready',false,false,true),f('both_jaws',true,true,true),f('both_jaws',true,true,true),f('flip_x',true,true,false),f('flip_x',true,true,false),f('reseated',true,true,true),f('reseated',true,true,true),f('release',false,false,true)]:
 [f('cup_y',false,false,true),f('cup_y',false,false,true),f('cup_y',false,false,true)];
 const scan=(id,ms,worldFaces)=>({source:'independent_view',id,ms,worldFaces,channel:'V',facelets:core.SOLVED});
 return {source:'bench_observation',synthetic:false,worldAxis:axis,signedQuarter:1,calibration:{authority:'measured',maximumFrameGapMs:25,
   maximumSampleSkewMs:5,minimumSettledFrames:2,channels:{left:'L',right:'R',cup:'C',pose:'V'}},
  frames,scanBefore:scan('B',b,core.IDENTITY_ORIENTATION),scanAfter:scan('A',ms+1,seen)};
}
test('valid observation record preserves all intrinsic facelets through each original rigid transfer',()=>{
 for(const a of ['X','Y']){const x=verifyWholeTransfer(fixture(a));assert.equal(x.verified,true);assert.equal(x.facelets,core.SOLVED);assert.equal(x.physicalAccept,false);assert.equal(x.commandsIssued,0);}
});
for(const [label,m,r] of [
 ['synthetic rotation',x=>{x.synthetic=true},'NOT_A_PHYSICAL_OBSERVATION'],
 ['rotation caused actual color change',x=>{x.scanAfter.facelets=core.applyMove(core.SOLVED,'D')},'WHOLE_TRANSFER_MUST_NOT_CHANGE_INTRINSIC_FACELETS'],
 ['encoder could turn but camera saw unchanged centers',x=>{x.scanAfter.worldFaces=core.IDENTITY_ORIENTATION},'MEASURED_CENTER_FACES_DO_NOT_SUPPORT_EXPECTED_RIGID_ROTATION'],
 ['same image reused',x=>{x.scanAfter.id=x.scanBefore.id},'FRESH_TWO_INDEPENDENT_OBSERVATIONS_REQUIRED'],
 ['one side grip is lost during carry',x=>{x.frames[4].right.truth=false},'LOST_JAW_DURING_FLIP_NO_CATCH_ASSUMED'],
 ['releasing before the new cup support',x=>{x.frames[7].cup.truth=false},'LOST_CUP_BEFORE_RELEASE'],
 ['cup sensor shares channel with another support',x=>{x.calibration.channels.cup='R'},'CALIBRATION_AND_INDEPENDENT_READBACK_REQUIRED'],
 ['dropped sensor packet',x=>{x.frames[4].left.ms-=12},'STALE_OR_ALIASED_SUPPORT_SIGNAL']
]){
 test(label,()=>{const x=fixture();m(x);const z=verifyWholeTransfer(x);assert.equal(z.verified,false);assert.equal(z.reason,r);assert.equal(z.commandsIssued,0);});
}
