'use strict';
// Observational guard for one already-recorded whole-cube reorientation; never commands hardware.
const path=require('node:path');
const CUBE=require(path.join(process.env.QC_FROZEN||'/tmp/qc-stock-base','mechanical/experiments/three-way/core/cube3.js'));
const keys=[...CUBE.FACES];
const same=(a,b)=>keys.every(k=>a[k]===b[k]);
const stop=reason=>({verified:false,reason,commandsIssued:0,physicalAccept:false,facelets:null});
function quaternion(axis,signedDegrees){
  const h=signedDegrees*Math.PI/360,y=Math.sin(h),w=Math.cos(h);
  return axis==='X'?[y,0,0,w]:[0,y,0,w];
}
function verifyWholeTransfer(input={}){
  if(input.source!=='bench_observation'||input.synthetic!==false)return stop('NOT_A_PHYSICAL_OBSERVATION');
  if(!['X','Y'].includes(input.worldAxis)||input.signedQuarter!==1)return stop('UNOBSERVED_TRANSFER_TYPE');
  const R=input.calibration,B=input.scanBefore,A=input.scanAfter;
  if(!R||R.authority!=='measured'||!Number.isFinite(R.maximumFrameGapMs)||R.maximumFrameGapMs<=0||
     !Number.isFinite(R.maximumSampleSkewMs)||R.maximumSampleSkewMs<0||R.maximumSampleSkewMs>=R.maximumFrameGapMs||
     !Number.isInteger(R.minimumSettledFrames)||R.minimumSettledFrames<2||
     !R.channels||!['left','right','cup','pose'].every(k=>typeof R.channels[k]==='string'&&R.channels[k].length)||
     new Set(Object.values(R.channels)).size!==4)return stop('CALIBRATION_AND_INDEPENDENT_READBACK_REQUIRED');
  if(!B||!A||!B.id||!A.id||B.id===A.id||B.source!=='independent_view'||A.source!=='independent_view'||
     B.channel!==R.channels.pose||A.channel!==R.channels.pose||
     !Number.isSafeInteger(B.ms)||!Number.isSafeInteger(A.ms)||A.ms<=B.ms)return stop('FRESH_TWO_INDEPENDENT_OBSERVATIONS_REQUIRED');
  const b=CUBE.validateState(B.facelets),a=CUBE.validateState(A.facelets);
  if(!b.valid||!a.valid||b.state!==a.state)return stop('WHOLE_TRANSFER_MUST_NOT_CHANGE_INTRINSIC_FACELETS');
  try{
    const before=CUBE.orientationFromQuaternion(CUBE.orientationToQuaternion(B.worldFaces));
    const after=CUBE.orientationFromQuaternion(CUBE.orientationToQuaternion(A.worldFaces));
    const rotation=CUBE.orientationFromQuaternion(quaternion(input.worldAxis,90));
    const expected=Object.fromEntries(keys.map(f=>[f,rotation[before[f]]]));
    if(!same(after,expected))return stop('MEASURED_CENTER_FACES_DO_NOT_SUPPORT_EXPECTED_RIGID_ROTATION');
  }catch{ return stop('CENTER_FACE_ORIENTATION_INVALID'); }
  const ms=input.frames;if(!Array.isArray(ms)||ms.length<3)return stop('MISSING_SUPPORT_READBACK');
  let t=B.ms, held=0,seated=0, phase='initial',roles=['left','right','cup'];
  const observed={};
  for(const F of ms){
    if(F.source!=='independent_sensor_record'||F.hazard!==false||!Number.isSafeInteger(F.ms)||F.ms<=t||
       F.ms-t>R.maximumFrameGapMs)return stop('SUPPORT_RECORD_INTERRUPTED_OR_HAZARD');
    t=F.ms;
    for(const k of roles){
      const obs=F[k];if(!obs||obs.channel!==R.channels[k]||!Number.isSafeInteger(obs.ms)||obs.ms>t||
       t-obs.ms>R.maximumSampleSkewMs||obs.ms<(observed[k]??B.ms)||typeof obs.truth!=='boolean')
       return stop('STALE_OR_ALIASED_SUPPORT_SIGNAL');
      observed[k]=obs.ms;
    }
    const secure=F.left.truth&&F.right.truth,unheld=!F.left.truth&&!F.right.truth;
    if(input.worldAxis==='Y'){
      if(!F.cup.truth||!unheld||F.phase!=='cup_y')return stop('TURNTABLE_NEEDS_SEATED_CUBE_AND_RELEASED_JAWS');
      continue;
    }
    if(phase==='initial'){
      if(F.phase!=='cup_ready'||!F.cup.truth||!unheld)return stop('START_WITH_PASSIVE_SUPPORT');
      phase='handoff';
    }else if(phase==='handoff'){
      if(F.phase==='both_jaws'&&secure&&F.cup.truth)held++;
      else if(F.phase==='flip_x'&&secure&&held>=R.minimumSettledFrames)phase='flip';
      else return stop('NO_DUAL_CUSTODY_BEFORE_LIFT');
    }else if(phase==='flip'){
      if(!secure)return stop('LOST_JAW_DURING_FLIP_NO_CATCH_ASSUMED');
      if(F.phase==='reseated'&&F.cup.truth){seated++;phase='seated';}
      else if(F.phase!=='flip_x')return stop('NO_ACTUAL_RESEAT_CONFIRMATION');
    }else if(phase==='seated'){
      if(!F.cup.truth)return stop('LOST_CUP_BEFORE_RELEASE');
      if(F.phase==='reseated'&&secure)seated++;
      else if(F.phase==='release'&&unheld&&seated>=R.minimumSettledFrames)phase='released';
      else return stop('RELEASE_BEFORE_FRESH_STABLE_PASSIVE_CUSTODY');
    }else return stop('UNPLANNED_EVENT_AFTER_RELEASE');
  }
  if(t>=A.ms||A.ms-t>R.maximumFrameGapMs||input.worldAxis==='X'&&phase!=='released')
    return stop('ACTUAL_FINAL_CUSTODY_OR_SCAN_MISSING');
  return {verified:true,facelets:b.state,worldFaces:A.worldFaces,commandsIssued:0,physicalAccept:false};
}
module.exports={verifyWholeTransfer};
