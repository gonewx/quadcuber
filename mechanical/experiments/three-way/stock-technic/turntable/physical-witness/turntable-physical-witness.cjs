'use strict';
// An offline inspector for real recorded observations. No ports, GPIO, sockets, motion, scanner or fallback estimates.
const path=require('node:path');
const Cube=require(path.join(process.env.QC_FROZEN||'/tmp/qc-stock-base','mechanical/experiments/three-way/core/cube3.js'));
const bool=v=>v===true||v===false;
const normal=v=>Cube.validateState(v);
const isMove=m=>typeof m==='string'&&/^[URFDLB][2']?$/.test(m);
function testRecord(input){
  const {approvedCalibration,transition}=input??{};
  let previous,seq=-1,epoch,channel=new Set(),priorFrame=0;
  const trace=[];
  function fail(reason,i=0){
    return {verified:false,reason,blockedAt:i,commandsIssued:0,physicalAccept:false,
      finalFacelets:null,lastPreviouslyObservedFacelets:previous??null,
      safeInstruction:'Do not advance or repeat. Keep any confirmed passive support. Observe, return to a mechanical zero only with verified support, then independently re-scan.'};
  }
  const C=approvedCalibration;
  if(!C||C.authority!=='measured'||
     ![C.maximumFrameGapMs,C.minimumSettledFrames,C.angularToleranceDeg,C.maximumSensorSkewMs].every(Number.isFinite)||
     C.maximumFrameGapMs<=0||C.maximumSensorSkewMs<0||C.maximumSensorSkewMs>=C.maximumFrameGapMs||C.minimumSettledFrames<2||!Number.isInteger(C.minimumSettledFrames)||
     C.angularToleranceDeg<=0||C.angularToleranceDeg>=45||
     !C.channels||Object.values(C.channels).some(x=>typeof x!=='string'||!x)||
     Object.keys(C.channels).sort().join(',')!=='angle,cup,left,right,scan'||
     new Set(Object.values(C.channels)).size!==5||
     !['left','right'].every(side=>{const v=C.contactForceN?.[side];return Array.isArray(v)&&v.length===2&&v.every(Number.isFinite)&&v[0]>0&&v[1]>v[0];}))
    return fail('CALIBRATION_MUST_BE_MEASURED_AND_CHANNELS_INDEPENDENT');
  if(!Array.isArray(transition)||!transition.length)return fail('NO_REAL_TRANSITION_RECORD');
  const scanIds=new Set(),lastSampleMs=Object.create(null);
  for(const [index,rec0] of transition.entries()){
    const rec=rec0??{},id=index+1;
    if(!(typeof rec.cycleId==='string'&&rec.cycleId.length)||!Number.isInteger(rec.seq)||rec.seq!==seq+1||
       typeof rec.epoch!=='string'||!rec.epoch||(epoch&&rec.epoch!==epoch))return fail('STALE_OR_OUT_OF_SEQUENCE',id);
    if(rec.source!=='bench_observation'||rec.synthetic===true||rec.injected===true)return fail('MODEL_OR_SYNTHETIC_FEEDBACK_IS_NOT_HARDWARE',id);
    if(channel.has(rec.cycleId))return fail('DUPLICATE_MECHANICAL_CYCLE',id);
    channel.add(rec.cycleId);epoch=rec.epoch;seq=rec.seq;
    if(!isMove(rec.move))return fail('ILLEGAL_FACE_MOVE',id);
    const before=normal(rec.scanBefore?.facelets),after=normal(rec.scanAfter?.facelets);
    if(!before.valid||!after.valid||rec.scanBefore?.channel!==C.channels.scan||rec.scanAfter?.channel!==C.channels.scan||
       typeof rec.scanBefore.id!=='string'||!rec.scanBefore.id||typeof rec.scanAfter.id!=='string'||!rec.scanAfter.id||
       rec.scanBefore.id===rec.scanAfter.id||scanIds.has(rec.scanBefore.id)||scanIds.has(rec.scanAfter.id)||
       !Number.isSafeInteger(rec.scanBefore.ms)||!Number.isSafeInteger(rec.scanAfter.ms)||
       rec.scanBefore.ms<=priorFrame)return fail('REAL_LEGAL_FRESH_SCANS_REQUIRED',id);
    scanIds.add(rec.scanBefore.id);scanIds.add(rec.scanAfter.id);
    if(index&&before.state!==previous)return fail('CUBE_STATE_NOT_RECONCILED',id);
    previous=before.state;
    if(!Array.isArray(rec.frames)||rec.frames.length<6)return fail('NO_CONTINUOUS_OBSERVATION_RECORD',id);
    let released=false,turning=false,seenClose=false,settled=0,settledAfter=0;
    let t=rec.scanBefore.ms,lastAngle;
    const direction=rec.move.endsWith("'")?-1:1,delta=90*(rec.move.endsWith('2')?2:direction);
    const allowance=C.angularToleranceDeg;
    let phase='start';
    for(const F of rec.frames){
      if(F.source!=='independent_sensor_record'||!Number.isSafeInteger(F.ms)||F.ms<=t||F.ms-t>C.maximumFrameGapMs||
         !bool(F.left?.held)||!bool(F.right?.held)||!bool(F.cup?.seated)||!Number.isFinite(F.angle?.deg)||
         ![F.left.channel,F.right.channel,F.cup.channel,F.angle.channel].every((c,i)=>c===[C.channels.left,C.channels.right,C.channels.cup,C.channels.angle][i])||
         F.fresh!==true||F.alert!==false)return fail('MISSING_SENSOR_DROPOUT_OR_CLOCK',id);
      for(const k of ['left','right','cup','angle']){
        const z=F[k];
        if(!Number.isSafeInteger(z.sampleMs)||z.sampleMs>F.ms||F.ms-z.sampleMs>C.maximumSensorSkewMs||
           z.sampleMs<(lastSampleMs[k]??0)||z.sampleMs<rec.scanBefore.ms)
          return fail('INDEPENDENT_CHANNEL_TIME_SKEW_OR_STALE',id);
        lastSampleMs[k]=z.sampleMs;
      }
      for(const k of ['left','right']){
        const f=F[k].forceN;
        if(!Number.isFinite(f)||f<0)return fail('CONTACT_FORCE_NOT_MEASURED',id);
        const [lo,hi]=C.contactForceN[k];
        if(F[k].held&&(f<lo||f>hi))return fail('BILATERAL_MEASURED_FORCE_OUTSIDE_SIGNED_WINDOW',id);
        if(!F[k].held&&f>=lo)return fail('JAW_OPEN_SIGNAL_CONFLICTS_WITH_FORCE',id);
      }
      t=F.ms;
      const both=F.left.held&&F.right.held,lost=!F.left.held||!F.right.held,open=!F.left.held&&!F.right.held;
      if(phase==='start'){
        if(F.phase!=='supported_open'||!open||!F.cup.seated)return fail('START_ON_CUP_WITH_BOTH_JAWS_OPEN',id);
        phase='approach';
        if(Math.abs(F.angle.deg)>allowance)return fail('UNVERIFIED_START_ANGLE',id);
      }else if(phase==='approach'||phase==='ready'){
        if(F.phase==='held_ready'){
          if(!both||!F.cup.seated||Math.abs(F.angle.deg)>allowance)return fail('BOTH_JAWS_AND_TRACKING_NOT_CONFIRMED',id);
          seenClose=true;settled++;phase='ready';lastAngle=F.angle.deg;
        }else if(F.phase==='turning'){
          if(!seenClose||settled<C.minimumSettledFrames)return fail('NO_STABLE_PRELOAD_BEFORE_TORQUE',id);
          phase='turning';turning=true;
        }else return fail('ILLEGAL_MECHANICAL_TRANSITION',id);
      }
      if(phase==='turning'){
        if(lost||!F.cup.seated)return fail('LOST_SUPPORT_DO_NOT_RELEASE_OR_COMMIT',id);
        if(F.phase==='turning'){
          if((F.angle.deg-lastAngle)*direction<-allowance||Math.abs(F.angle.deg)>Math.abs(delta)+allowance)
            return fail('WRONG_DIRECTION_OR_OVERSHOOT',id);
          lastAngle=F.angle.deg;
        }else if(F.phase==='seat_verified'){
          if(!turning||Math.abs(delta-F.angle.deg)>allowance)return fail('NOT_FULL_LAYER_TRAVEL',id);
          phase='settled';settledAfter++;
        }else return fail('UNVERIFIED_EXIT_FROM_TORQUE',id);
      }else if(phase==='settled'){
        if(!F.cup.seated)return fail('NEW_SEATING_LOST',id);
        if(F.phase==='seat_verified'){
          if(!both||Math.abs(delta-F.angle.deg)>allowance)return fail('LANDING_OR_MOTOR_NOT_STABLE',id);
          settledAfter++;
        }else if(F.phase==='release'){
          if(settledAfter<C.minimumSettledFrames||!open)return fail('SAFE_WEIGHT_TRANSFER_NOT_VERIFIED',id);
          if(Math.abs(delta-F.angle.deg)>allowance)return fail('CUP_MOVED_DURING_RELEASE',id);
          released=true;phase='done';
        }else return fail('UNRECOGNIZED_FINAL_PHASE',id);
      }else if(phase==='done')return fail('TRAILING_MOTION_REQUIRES_NEW_RECORD',id);
    }
    priorFrame=rec.scanAfter.ms;
    if(!released||rec.scanAfter.ms<=t||rec.scanAfter.ms-t>C.maximumFrameGapMs)return fail('FRESH_SCAN_AFTER_VERIFIED_DROP_TO_CUP_REQUIRED',id);
    if(after.state!==Cube.applyMove(before.state,rec.move))return fail('ANGLE_ONLY_IS_NOT_CUBE_MOVEMENT',id);
    previous=after.state;
    trace.push({cycleId:rec.cycleId,mechanicalSeq:seq,verifiedFacelets:previous});
  }
  return {verified:true,finalFacelets:previous,solved:previous===Cube.SOLVED,commandsIssued:0,physicalAccept:false,trace};
}
module.exports={testRecord};
