'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path');
const {testRecord}=require('./turntable-physical-witness.cjs');
const CUBE=require(path.join(process.env.QC_FROZEN||'/tmp/qc-stock-base','mechanical/experiments/three-way/core/cube3.js'));
function fixture(m='D',initial=CUBE.SOLVED,seq=0,start=1){
  // Generated fixture only. Descriptive labels below exercise structural validation, not sensor calibration.
  const cfg={authority:'measured',maximumFrameGapMs:40,maximumSensorSkewMs:5,contactForceN:{left:[1.5,4.0],right:[1.5,4.0]},minimumSettledFrames:2,angularToleranceDeg:0.8,
   channels:{left:'contact-L',right:'contact-R',cup:'seat-A',angle:'cup-axis',scan:'cube-scanner'}};
  let ms=start;
  function f(phase,held,v,seated=true){
   return {source:'independent_sensor_record',ms:ms+=10,phase,left:{held,forceN:held?2.5:0,sampleMs:ms,channel:'contact-L'},
       right:{held,forceN:held?2.5:0,sampleMs:ms,channel:'contact-R'},cup:{seated,sampleMs:ms,channel:'seat-A'},angle:{deg:v,sampleMs:ms,channel:'cup-axis'},
       fresh:true,alert:false};
  }
  const b=ms;const v=m.endsWith("'")?-90:m.endsWith('2')?180:90;
  const frames=[f('supported_open',false,0),f('held_ready',true,0),f('held_ready',true,0),
      f('turning',true,v/4),f('turning',true,v/2),f('turning',true,v),
      f('seat_verified',true,v),f('seat_verified',true,v),f('release',false,v)];
  return {approvedCalibration:cfg,transition:[{cycleId:'C'+seq,epoch:'fixture-only',seq,move:m,source:'bench_observation',
    scanBefore:{channel:'cube-scanner',ms:b,facelets:initial,id:'B'+seq},frames,
    scanAfter:{channel:'cube-scanner',ms:ms+1,facelets:CUBE.applyMove(initial,m),id:'A'+seq}}]};
}
test('plain observation records verify an independent legal full-face change but never release hardware',()=>{
  for(const m of ['D',"D'",'D2']){
    const a=fixture(m);const d=testRecord(a);
    assert.equal(d.verified,true);
    assert.equal(d.commandsIssued,0);
    assert.equal(d.physicalAccept,false);
    assert.equal(d.finalFacelets,CUBE.applyMove(CUBE.SOLVED,m));
  }
});
test('consecutive independent actual record structure may restore state, still not physical evidence',()=>{
  const a=fixture('D'),n=a.transition[0],b=fixture("D'",n.scanAfter.facelets,1,n.scanAfter.ms+1);a.transition.push(b.transition[0]);
  const r=testRecord(a);assert.equal(r.verified,true);assert.equal(r.finalFacelets,CUBE.SOLVED);assert.equal(r.solved,true);
});
const ff=(body)=>{const a=fixture();body(a,a.transition[0]);return testRecord(a);};
for(const [label,mut,reason] of [
 ['no measured config',(a,b)=>{a.approvedCalibration.authority='synthetic'},'CALIBRATION_MUST_BE_MEASURED_AND_CHANNELS_INDEPENDENT'],
 ['shorted both sensors',(a,b)=>{a.approvedCalibration.channels.right=a.approvedCalibration.channels.left},'CALIBRATION_MUST_BE_MEASURED_AND_CHANNELS_INDEPENDENT'],
 ['fake preview',(a,b)=>{b.synthetic=true},'MODEL_OR_SYNTHETIC_FEEDBACK_IS_NOT_HARDWARE'],
 ['stuck on jaw at home',(a,b)=>{b.frames[0].left.held=true;b.frames[0].left.forceN=2.5},'START_ON_CUP_WITH_BOTH_JAWS_OPEN'],
 ['one jaw never contacts',(a,b)=>{b.frames[1].right.held=false;b.frames[1].right.forceN=0},'BOTH_JAWS_AND_TRACKING_NOT_CONFIRMED'],
 ['shows unsupported turn',(a,b)=>{b.frames[4].left.held=false;b.frames[4].left.forceN=0},'LOST_SUPPORT_DO_NOT_RELEASE_OR_COMMIT'],
 ['short rotate while encoder reporter wants commit',(a,b)=>{b.frames[6].angle.deg=55},'NOT_FULL_LAYER_TRAVEL'],
 ['deliberate backwards trajectory',(a,b)=>{b.frames[4].angle.deg=0},'WRONG_DIRECTION_OR_OVERSHOOT'],
 ['release before weight confirmation',(a,b)=>{b.frames[7].phase='release';b.frames[7].left.held=b.frames[7].right.held=false;b.frames[7].left.forceN=b.frames[7].right.forceN=0},'SAFE_WEIGHT_TRANSFER_NOT_VERIFIED'],
 ['cup shook at release',(a,b)=>{b.frames[8].angle.deg=60},'CUP_MOVED_DURING_RELEASE'],
 ['encoder reads full but cube is stuck',(a,b)=>{b.scanAfter.facelets=CUBE.SOLVED},'ANGLE_ONLY_IS_NOT_CUBE_MOVEMENT'],
 ['a stale timestamp',(a,b)=>{b.frames[3].ms=b.frames[2].ms},'MISSING_SENSOR_DROPOUT_OR_CLOCK'],
 ['drop sensor sample',(a,b)=>{b.frames[3].fresh=false},'MISSING_SENSOR_DROPOUT_OR_CLOCK'],
 ['only position, no real cube scan',(a,b)=>{b.scanAfter.facelets=''},'REAL_LEGAL_FRESH_SCANS_REQUIRED'],
 ['unsupported at release',(a,b)=>{b.frames[8].cup.seated=false},'NEW_SEATING_LOST'],
 ['unsafe extra motor frame',(a,b)=>{b.frames.push({...b.frames.at(-1),ms:b.frames.at(-1).ms+1})},'TRAILING_MOTION_REQUIRES_NEW_RECORD']
]){
 test(label,()=>{const d=ff(mut);assert.equal(d.verified,false);assert.equal(d.reason,reason);assert.equal(d.finalFacelets,null);assert.equal(d.commandsIssued,0);});
}

for(const [label,mut,reason] of [
 ['angle packet too stale while global frame advances',(a,b)=>{b.frames[4].angle.sampleMs-=8},'INDEPENDENT_CHANNEL_TIME_SKEW_OR_STALE'],
 ['cup sample from a later instant',(a,b)=>{b.frames[4].cup.sampleMs+=1},'INDEPENDENT_CHANNEL_TIME_SKEW_OR_STALE'],
 ['claimed closed but the first jaw did not reach force',(a,b)=>{b.frames[3].left.forceN=0.4},'BILATERAL_MEASURED_FORCE_OUTSIDE_SIGNED_WINDOW'],
 ['too much force at stall while jaw reports good',(a,b)=>{b.frames[3].right.forceN=20},'BILATERAL_MEASURED_FORCE_OUTSIDE_SIGNED_WINDOW'],
 ['left jaw falsely open while force high',(a,b)=>{b.frames[0].left.forceN=2.0},'JAW_OPEN_SIGNAL_CONFLICTS_WITH_FORCE'],
 ['right force absent cannot fall back to servo angle',(a,b)=>{delete b.frames[4].right.forceN},'CONTACT_FORCE_NOT_MEASURED'],
]){
 test(label,()=>{const d=ff(mut);assert.equal(d.verified,false);assert.equal(d.reason,reason);assert.equal(d.finalFacelets,null);assert.equal(d.commandsIssued,0);});
}
test('cannot replay a previous scanner packet ID under new timestamps',()=>{
 const A=fixture('D'),rec=A.transition[0],B=fixture("D'",rec.scanAfter.facelets,1,rec.scanAfter.ms+1);
 B.transition[0].scanBefore.id=rec.scanBefore.id;
 A.transition.push(B.transition[0]);
 assert.equal(testRecord(A).reason,'REAL_LEGAL_FRESH_SCANS_REQUIRED');
});
