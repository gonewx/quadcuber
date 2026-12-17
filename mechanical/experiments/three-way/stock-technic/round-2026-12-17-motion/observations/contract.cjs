'use strict';
// Pure offline reference. No device, network, driver or command surface.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
const model='6657c1764615616d557398b0ba78e36b98d43e679b8d062cc7f4cfd952d5e5ed';
const sourceHash='972b51668544ad694ab0f2bc2b97cad59e120c77d0651e4fe85031a3534f5b9c';
const observerPath=path.join(__dirname,'observability.json');
const bindings={left:'terminal-left',right:'terminal-right',cupSeat:'seat',
                cupYaw:'cup-nonsymmetric-yaw',cubeYaw:'cube-rigid-yaw'};
const calibration='fixture-profile-only';
const copy=structuredClone;
const band=x=>Array.isArray(x)&&x.length===2&&Number.isFinite(x[0])&&Number.isFinite(x[1])&&x[0]<=x[1];
function check(packet,roles,phase){
 if(!packet||packet.mode!=='injected_only'||packet.model!==model||packet.phase!==phase||
   packet.session!=='fixture-session'||packet.binding!==calibration||packet.clock!=='sim-tick'||
   typeof packet.request!=='string'||!packet.request||!Number.isInteger(packet.event)||!Number.isFinite(packet.now))return 'UNQUALIFIED_PACKET';
 const records=[];
 for(const role of roles){
  const r=packet?.signals?.[role], name=role.toUpperCase();
  if(!r||r.health!=='VALID')return name+'_UNKNOWN';
  if(r.channel!==bindings[role]||r.binding!==calibration||!r.rawRef||!r.id)
   return name+'_BINDING';
  if(r.clock!==packet.clock||!band(r.captured))return name+'_CLOCK';
  if(r.event!==packet.event)return name+'_EVENT';
  if(r.captured[1]>packet.now||r.received>packet.now)return name+'_FUTURE';
  if(!Number.isFinite(r.received)||r.received<r.captured[1])return name+'_CLOCK';
  if(packet.now-r.captured[0]>10)return name+'_STALE';
  records.push(r);
 }
 if(new Set(records.map(r=>r.id)).size!==records.length)return 'ALIASED_OBSERVATION';
 if(Math.max(...records.map(r=>r.captured[1]))-Math.min(...records.map(r=>r.captured[0]))>4)
  return 'CAPTURE_SKEW';
 return null;
}
function run(x){
 const before={yaw:0,layers:'fixture-unchanged'};
 const verdict=(reason,maySimulate=false,yawUpdated=false)=>{
  const after=yawUpdated?{...before,yaw:x.target}:before;
  return {reason,maySimulate,yawUpdated,before,after,hardwareCommands:0,layerUpdates:0};
 };
 let err=check(x.start,['left','right','cupSeat'],'pre');
 if(err)return verdict(err);
 if(x.start.signals.left.value!=='OPEN')return verdict('LEFT_NOT_OPEN');
 if(x.start.signals.right.value!=='OPEN')return verdict('RIGHT_NOT_OPEN');
 if(x.start.signals.cupSeat.value!=='SUPPORTED')return verdict('CUP_NOT_SEATED');
 if(!x.after)return verdict('NO_COMPLETION',true);

 const roles=['cupYaw','cubeYaw'];
 const startSamples=roles.map(k=>x.before?.signals?.[k]?.captured);
 const endSamples=roles.map(k=>x.after?.signals?.[k]?.captured);
 if([...startSamples,...endSamples].every(band)&&
   (Math.max(...startSamples.map(a=>a[1]))>x.start.now||
    Math.min(...endSamples.map(a=>a[0]))<=x.start.now||
    x.before.event>=x.after.event))return verdict('ANGLE_TIME_ORDER',true);
 if(x.before?.request!==x.start.request||x.after?.request!==x.start.request||
   x.before?.session!==x.start.session||x.after?.session!==x.start.session)
  return verdict('RUN_BINDING',true);
 if((err=check(x.before,roles,'baseline'))||(err=check(x.after,roles,'post')))return verdict(err,true);
 const ids=roles.flatMap(k=>[x.before.signals[k].id,x.after.signals[k].id]);
 if(new Set(ids).size!==ids.length)return verdict('REUSED_ANGLE_OBSERVATION',true);
 const delta=key=>{
  const b=x.before.signals[key].value,a=x.after.signals[key].value;
  if(!band(a)||!band(b))return null;
  const d=[a[0]-b[1],a[1]-b[0]];
  return d[0]>-180&&d[1]<180?d:null;
 };
 const cup=delta('cupYaw'),cube=delta('cubeYaw');
 const contained=(a,b)=>a!==null&&a[0]>=b[0]&&a[1]<=b[1];
 if(!contained(cup,[x.target-1,x.target+1]))return verdict('CUP_NOT_AT_TARGET',true);
 const relative=cube&&[cube[0]-cup[1],cube[1]-cup[0]];
 if(!contained(relative,[-1,1]))return verdict('CUBE_NOT_FOLLOWING',true);
 return verdict('OK_SIMULATED',true,true);
}
function cases(){
 const data=fs.readFileSync(observerPath);
 if(crypto.createHash('sha256').update(data).digest('hex')!==sourceHash)throw Error('Wrong frozen five-case source');
 const spec=JSON.parse(data).same_frame_single_fixed_oblique_camera_synthetic_cases;
 const packet=(phase,event,stamp,now,vals)=>({
   mode:'injected_only',model,binding:calibration,session:'fixture-session',request:'synthetic-b-test',
   phase,event,clock:'sim-tick',now,
   signals:Object.fromEntries(Object.entries(vals).map(([role,value])=>[role,{
     id:event+':'+role,event,clock:'sim-tick',channel:bindings[role],binding:calibration,
     rawRef:'synthetic:'+event+':'+role,health:'VALID',captured:[stamp-1,stamp],
     received:stamp+1,value,
   }]))
 });
 return Object.entries(spec).map(([id,item],i)=>{
  const pose=item.synthetic_physical_pose, a=v=>[v-.1,v+.1];
  return {id,command:item.indistinguishable_by_motor_or_pwm_snapshot,target:-90,
   start:packet('pre',7,38,40,{left:pose.L===34?'OPEN':'NOT_OPEN',
                    right:pose.R===34?'OPEN':'NOT_OPEN',cupSeat:'SUPPORTED'}),
   before:packet('baseline',6,37,40,{cupYaw:a(0),cubeYaw:a(0)}),
   after:i<2?null:packet('post',8,107,109,{cupYaw:a(pose.cup_world_deg),cubeYaw:a(pose.actual_cube_world_deg)}),
  };
 });
}
function hookProbe(){
 const engine=require('../repo-root.cjs').load('turntable/mechanism.js');
 const p=engine.compileMove(engine.initial(),{move:'R',seq:0,actionId:'offline-hook-inspection'});
 if(!p.ok)throw Error('Frozen preview route changed');
 const k=p.events.findIndex(e=>e.type==='reorient_y');
 return {simulatedCommand:'R',type:p.events[k].type,firstEvent:k,frames:p.events[k].frames.length,
         approach:'before event creation; completion at orientation consumer',attached:false,hardwareCommands:0};
}
if(require.main===module){
 const fixtures=cases();
 console.log(JSON.stringify({status:'HOLD_SYNTHETIC_ONLY',model,sourceHash,
   thresholds:{maximumFixtureAgeTicks:10,maximumFixtureSkewTicks:4,fixtureAngleToleranceDeg:1},
   inputs:fixtures,results:fixtures.map(v=>({id:v.id,...run(v)})),hook:hookProbe(),
   hardwareCommands:0,layerUpdates:0},null,2));
}
module.exports={cases,run,copy,hookProbe};
