'use strict';
// Policy replay for already-captured, injected events. Not a plant-state estimator or driver.
const cube=require('../../repo-root.cjs').load('core/cube3.js');
const frozen='6657c1764615616d557398b0ba78e36b98d43e679b8d062cc7f4cfd952d5e5ed';
const roles={rest:'absolute-cup-rest',seat:'independent-support',pose:'absolute-cube-orientation',state54:'independent-six-faces'};
function evaluate(events){
 let mode='IDLE_SIM_ONLY',model=null,old=null,faultTick=null,lastTick=-Infinity,candidate=null,planReview=null;
 return events.map(e=>{
  let reason='REJECT_EVENT';
  if(!Number.isFinite(e.tick)||e.tick<lastTick)reason='REJECT_TIME_ORDER';
  else if(e.type==='AUTO_HOME'||e.type==='RESUME'||e.type==='AUTO_RESET')reason='NO_AUTOMATIC_OPERATION';
  else if(e.type==='START_MIRROR'&&mode==='IDLE_SIM_ONLY'&&e.model===frozen&&e.clock==='sim-tick'){
   mode='SIM_MOTION_ACTIVE';model=e.model;old=e.request;reason='MIRROR_REPLAY_ONLY';lastTick=e.tick;
  } else if(e.type==='OBSERVATION_LOST'&&mode==='SIM_MOTION_ACTIVE'&&e.request===old){
   mode='FAULT_LATCHED';faultTick=e.tick;reason=e.reason;lastTick=e.tick;
  } else if(e.type==='LATE_END'&&old===e.request&&mode==='FAULT_LATCHED')reason='ORIGINAL_COMPLETION_INVALIDATED';
  else if(e.type==='REVIEW_INDEPENDENT_EVIDENCE'&&mode==='FAULT_LATCHED'){
   const w=e.channels??{};
   const bound=e.mode==='INJECTED_ONLY'&&e.sourceRequest===old&&e.model===model&&e.clock==='sim-tick'&&
       typeof e.request==='string'&&e.request!==old&&e.request.length>0;
   if(!bound||!Number.isFinite(e.capture)||e.capture<=faultTick||e.capture>e.tick)reason='UNBOUND_OR_INVALID_RECOVERY_EPOCH';
   else if(!Object.keys(roles).every(k=>w[k]?.token===roles[k])||w.rest.value!=='STOP_WITNESSED'||w.seat.value!=='SUPPORT_WITNESSED')reason='MISSING_INDEPENDENT_REVIEW_WITNESS';
   else {
    const scan=cube.validateState(w.state54.value);let orientation=null;
    try { orientation=cube.orientationFromQuaternion(w.pose.value); } catch { /* ambiguous pose is not a recovery */ }
    if(!orientation||!scan.valid)reason='POSE_OR_SIX_FACES_NOT_VALIDATED';
    else {
     candidate={id:e.request,model,orientation,facelets:scan.state,mode:'INJECTED_REFERENCE_NOT_MACHINE_STATE',captured:e.capture};
     mode='REFERENCE_REVIEWED_NOT_RUNNING';reason='REFERENCE_ONLY';lastTick=e.tick;
    }
   }
  } else if(e.type==='REPLAN_REVIEW_ONLY'&&mode==='REFERENCE_REVIEWED_NOT_RUNNING'){
   if(e.request===old)reason='FAULTED_REQUEST_MAY_NOT_BE_REUSED';
   else if(typeof e.request==='string'&&e.request.length>0&&e.request!==candidate.id&&e.recoveryId===candidate.id){
    planReview={request:e.request,referTo:candidate.id,status:'PENDING_RECOMPUTE_FROM_OBSERVED_54_AND_ABSOLUTE_ORIENTATION'};
    mode='NEW_PLAN_REVIEW_ONLY';reason='NO_EXISTING_PLAN_CONTINUES';lastTick=e.tick;
   }
  }
  return {mode,reason,candidate,planReview,mayIssueHardware:false,physicalStopVerified:false,currentPhysicalPose:null,
          simulatedOrientationUpdates:0,simulatedLayerUpdates:0,hardwareCommands:0};
 });
}
module.exports={evaluate};
