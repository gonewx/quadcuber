'use strict';
// Reference for post-run evaluation of injected intervals only; no device output.
const endpoint=require('../observations/contract.cjs');
function adjudicate(f){
 const d=endpoint.run(f);
 const result={...d,realHardwareStoppedVerified:false};
 if(d.reason!=='OK_SIMULATED')return result;
 // For an injected completion to be audited, require coverage from the admission
 // tick through the latest conservatively bounded post-pose acquisition tick.
 const start=f.start.now, end=Math.max(...['cupYaw','cubeYaw'].map(k=>f.after.signals[k].captured[1]));
 let tick=start;
 function deny(reason){
  return {...result,reason,yawUpdated:false,after:d.before,firstUnprovenTick:tick,
   diagnosticFaultLatchedForThisSimulatedRequest:true};
 }
 if(!Array.isArray(f.inflight))return deny('INFLIGHT_GAP');
 for(const interval of f.inflight){
  if(!interval||interval.from!==tick||!Number.isFinite(interval.to)||interval.to<=tick||interval.to>end)
   return deny('INFLIGHT_GAP');
  if(interval.source!=='continuous-coverage-injected-only'||
     ['request','session','model','binding','clock'].some(k=>interval[k]!==f.start[k]))
   return deny('INFLIGHT_BINDING');
  if(interval.left!=='OPEN')return deny('LEFT_OPEN_UNPROVEN');
  if(interval.right!=='OPEN')return deny(interval.right==='NOT_OPEN'?'RIGHT_NOT_OPEN':'RIGHT_OPEN_UNPROVEN');
  if(interval.cupSeat!=='SUPPORTED')return deny('CUP_SUPPORT_UNPROVEN');
  tick=interval.to;
 }
 return tick===end?result:deny('INFLIGHT_GAP');
}
module.exports={adjudicate};
