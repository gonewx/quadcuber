'use strict';
const assert=require('node:assert/strict');
// This is read-only measurement interpretation, never firmware/device output.
// Angles must be independently unwrapped by a world-referenced observer.
const channel=['cup','d','m','u'];
function verdict(frames,tol){
 if(!Number.isFinite(tol)||tol<=0||!Array.isArray(frames)||frames.length<3)return 'invalid-measurement';
 if(frames.some((f,i)=>!Number.isFinite(f.t)||(i>0&&frames[i-1].t>=f.t)||channel.some(k=>!Number.isFinite(f[k]))))return 'missing-synchronized-observation';
 const start=frames[0], ss=frames.map(f=>Object.fromEntries(channel.map(k=>[k,f[k]-start[k]])));
 const sign=Math.sign(ss.at(-1).cup), travel=sign*ss.at(-1).cup;
 if(sign===0||travel<=tol)return 'no-resolved-turn';
 for(let i=1;i<ss.length;i++)if(sign*(ss[i].cup-ss[i-1].cup)<-tol)return 'nonmonotonic-cup';
 if(ss.some(f=>Math.abs(f.d-f.cup)>tol))return 'cup-and-D-relative-slip';
 if(ss.every(f=>Math.abs(f.m-f.cup)<=tol&&Math.abs(f.u-f.cup)<=tol))return 'whole-cube-yaw';
 if(!ss.every(f=>Math.abs(f.m)<=tol&&Math.abs(f.u)<=tol))return 'mixed-motion';
 const quarter=Math.abs(travel-90)<=tol,half=Math.abs(travel-180)<=tol;
 if(!quarter&&!half)return 'not-a-complete-signed-layer-turn';
 // Witness the intermediate sign and distinguish +180 and -180 paths.
 if(!ss.some(f=>sign*f.d>travel/4&&sign*f.d<travel*3/4))return 'missing-intermediate-angle';
 if(frames.some(f=>f.bottomSeated!==true||f.leftUpperHardFace!==true||f.rightUpperHardFace!==true||f.independentCapturePresent!==true))return 'layer-like-motion-without-custody-proof';
 return (half?'D2':sign>0?'D':"D'")+'-observed-only';
}
module.exports={verdict};
if(require.main===module){
 const S={bottomSeated:true,leftUpperHardFace:true,rightUpperHardFace:true,independentCapturePresent:true};
 const path=(fun,t=[0,1,2,3,4])=>t.map((x,i)=>({t:x,...S,...fun(i)}));
 const d=(sg=1,n=90)=>path(i=>({cup:sg*i*n/4,d:sg*i*n/4,m:0,u:0}));
 const tol=.1; // synthetic numerical fixture, not a physical acceptance margin
 const rows={positive:d(),negative:d(-1),plus180:d(1,180),minus180:d(-1,180),
 entire:path(i=>({cup:i*22.5,d:i*22.5,m:i*22.5,u:i*22.5})),
 angleOnly:path(i=>({cup:i*22.5,d:i*22.5,u:0})),
 mixed:path(i=>({cup:i*22.5,d:i*22.5,m:0,u:i*22.5})),
 slipped:path(i=>({cup:i*22.5,d:i*20,m:0,u:0})),
 upperReleased:d().map((f,i)=>({...f,rightUpperHardFace:i!==2})),
 invisiblePath:d(1,180).filter((f,i)=>i===0||i===1||i===4),
 noMove:path(i=>({cup:0,d:0,m:0,u:0}))};
 const expects={positive:'D-observed-only',negative:"D'-observed-only",plus180:'D2-observed-only',minus180:'D2-observed-only',
 entire:'whole-cube-yaw',angleOnly:'missing-synchronized-observation',mixed:'mixed-motion',slipped:'cup-and-D-relative-slip',
 upperReleased:'layer-like-motion-without-custody-proof',invisiblePath:'missing-intermediate-angle',noMove:'no-resolved-turn'};
 const got=Object.fromEntries(Object.entries(rows).map(([id,f])=>[id,verdict(f,tol)]));
 assert.deepEqual(got,expects);
 console.log(JSON.stringify({status:'synthetic gate control, not any hardware observation',syntheticToleranceOnlyDeg:tol,bothHalfTurnSignsHavingDistinctWitnesses:[90,-90],got},null,2));
}
