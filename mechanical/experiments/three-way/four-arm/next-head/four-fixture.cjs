'use strict';
// Synthetic fixture exclusively for protocol regression. Never a design load or a CAD certificate.
const P=require('./four-protocol.cjs');
const Q=require('../../core/cube3.js');
const I={U:'U',R:'R',F:'F',D:'D',L:'L',B:'B'};
const opened=()=>({jaw:'open',seenStop:true,source:'fixture-limit',driveIndexSettled:true});
const held=role=>({jaw:'closed',seenStop:true,source:'fixture-clamp',role,seated:true,noSlip:true,retainedWithoutDrive:true,staysInsideLayer:true,driveIndexSettled:true});
const fixtureEvidence=(s,step)=>{
 const p={stepId:step.id,scope:'digital',source:'fixture-only',sweep:{id:'fixture-clearance',complete:true,lowerGapMm:.3},
  catcher:{id:'fixture-catch',normalPathClear:true,passive:true,interceptsSingleLoss:true},
  tray:{position:s.tray,locked:s.tray==='up',seated:true,clearOfSweep:s.tray==='down'},
  arms:{R:opened(),L:opened(),F:opened(),B:opened()},clampStops:{open:true,closed:true,overtravelExcluded:true},handsClear:true,
  orientation:step.expectedOrientation??s.orientation,rollGuards:{hardEndStops:true,cablesClear:true,independentPosition:true},
 };
 for(const a of P.PAIRS[s.carrier]??[])p.arms[a]=held('body');
 for(const a of P.PAIRS[step.pair]??[])p.arms[a]=held('body');
 if(step.type==='release-pair')for(const a of P.PAIRS[step.pair]??[])p.arms[a]=opened();
 if(s.activeTarget)p.arms[s.activeTarget]=held('target');
 if(step.type==='capture')p.arms[step.arm]=held('target');
 if(step.type==='withdraw'||step.type==='home')p.arms[step.arm]=opened();
 if(step.type==='turn-layer')p.arms[step.arm]=held('target');
 if(step.type==='lower-tray') p.tray={position:'down',locked:false,seated:false,clearOfSweep:true};
 if(step.type==='raise-tray') p.tray={position:'up',locked:true,seated:true,clearOfSweep:false};
 if(step.type==='turn-layer'){
  const [axis,side]=({R:['x',1],L:['x',-1],U:['y',1],D:['y',-1],F:['z',1],B:['z',-1]})[step.move[0]];
  const turn={axis,side,degrees:-side*step.q*90}; const drive=step.arm+'_roll';
  const quaternion=Q.orientationToQuaternion(s.orientation);
  p.frames=[{tMs:0,pose:{[drive]:0},cube:{quaternion,turn:{...turn,degrees:0}}},{tMs:100,pose:{[drive]:step.q*90},cube:{quaternion,turn}}];
  p.drive={worldFace:step.worldFace,signedQuarterTurns:step.q};
 }
 if(step.type==='whole-index'){
  const a=P.PAIRS[s.carrier], roll=step.sign*90;
  p.whole={worldAxis:s.carrier,anglesDeg:{[a[0]]:-roll,[a[1]]:roll},syncWitness:true};
  p.frames=[0,0.5,1].map((t)=>({tMs:t*100,pose:{[a[0]+'_roll']:-roll*t,[a[1]+'_roll']:roll*t},
    cube:{quaternion:t===0?Q.orientationToQuaternion(s.orientation):Q.orientationToQuaternion(step.expectedOrientation)}}));
 }
 return p;
};
function walk(state,program,patch){
 let out;const events=[];
 for(const step of program.steps){
  const evidence=fixtureEvidence(state,step);
  patch?.(evidence,step);
  out=P.advance(state,program,evidence); events.push(out.event);
  state=out.state;if(out.event.type==='blocked') break;
 }
 return {state,events};
}
const load=()=>{const s=P.initialPose();return walk(s,P.plan(s,{type:'load',pair:'x',actionId:'load'})).state;};

module.exports={I,fixtureEvidence,walk,load};
