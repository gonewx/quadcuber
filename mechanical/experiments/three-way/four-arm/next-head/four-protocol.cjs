'use strict';
/* Next-head digital motion proof. No hardware output or hardware permission. */
const cube=require('../../core/cube3.js');
const AXES=Object.freeze(['jaw','roll']);
const PAIRS=Object.freeze({x:Object.freeze(['R','L']),z:Object.freeze(['B','F'])});
const WORLD=Object.freeze({R:'R',L:'L',B:'F',F:'B'});
const ARMS=Object.freeze(Object.keys(WORLD));
const ARM=Object.freeze(Object.fromEntries(Object.entries(WORLD).map(([a,f])=>[f,a])));
const AX={R:'x',L:'x',F:'z',B:'z'};
const LOCAL={R:['x',1],L:['x',-1],U:['y',1],D:['y',-1],F:['z',1],B:['z',-1]};
const NOMINAL_JAW=Object.freeze({closeDeg:3.8417,openDeg:25,pushrodStrokeMm:12.923,status:'candidate-design-not-verified-hard-stops'});
const X={U:'F',F:'D',D:'B',B:'U',R:'R',L:'L'};
const Z={R:'U',U:'L',L:'D',D:'R',F:'F',B:'B'};
const I=cube.IDENTITY_ORIENTATION;
const copy=x=>JSON.parse(JSON.stringify(x));
const other=k=>k==='x'?'z':'x';
const eq=(a,b)=>['U','R','F','D','L','B'].every(f=>a?.[f]===b?.[f]);
const known=o=>{try{return eq(o,cube.orientationFromQuaternion(cube.orientationToQuaternion(o)));}catch{return false;}};
const assert=(ok,why)=>{if(!ok)throw Error(why);};
const snapshotKey=s=>JSON.stringify([s.loaded,s.tray,s.carrier,s.pairHeld,s.activeTarget,s.orientation,s.seq,s.revision]);
function initialPose(){
 return {loaded:false,tray:'up',carrier:null,pairHeld:[],activeTarget:null,orientation:{...I},seq:0,revision:0,inFlight:null,fault:null,physicalAcceptance:false};
}
function rotated(o,axis,q){
 const forward=axis==='x'?X:Z; const turn=q===1?forward:Object.fromEntries(Object.entries(forward).map(([k,v])=>[v,k]));
 return Object.fromEntries(Object.entries(o).map(([f,w])=>[f,turn[w]]));
}
function plan(state,req){
 assert(state&&!state.fault&&!state.inFlight,'状态需要核对，或上一动作未结束');
 assert(typeof req?.actionId==='string'&&req.actionId.trim().length&&req.actionId.length<=100,'动作需有唯一 ID');
 assert(known(state.orientation),'方位不明，先核对');
 const src=snapshotKey(state), out=[];
 const add=(type,params={})=>out.push(Object.freeze({type,id:req.actionId+':'+state.revision+':'+state.seq+':'+out.length,...params}));
 let carrier=state.carrier, facing={...state.orientation};
 function transfer(pair){
  assert(Object.hasOwn(PAIRS,pair)&&pair!==carrier,'接管须为另一独立双腕');
  add('transfer',{from:carrier,pair});add('release-pair',{pair:carrier,keep:pair});carrier=pair;
 }
 switch(req.type){
  case 'load': {
   assert(!state.loaded&&state.tray==='up','装料仅限空机、上位托盘');
   const p=req.pair??'z';assert(Object.hasOwn(PAIRS,p),'未知接方对');
   add('seat');add('acquire',{pair:p});add('lower-tray');
   break;
  }
  case 'unload':
   assert(state.loaded&&state.tray==='down'&&state.carrier,'未知持方状态不能自动卸料');
   add('raise-tray');add('release-pair',{pair:carrier,keep:'tray'});add('unload');
   break;
  case 'transfer':
   assert(state.loaded&&state.tray==='down'&&state.carrier,'未稳定承重不能传递');
   transfer(req.pair);break;
  case 'flip': {
   assert(state.loaded&&state.tray==='down'&&state.carrier&&[-1,1].includes(req.sign),'整方翻只有持方双腕、托盘在下、±一格才可计划');
   add('whole-index',{pair:carrier,sign:req.sign,expectedOrientation:rotated(facing,carrier,req.sign)});
   break;
  }
  case 'turn': {
   assert(state.loaded&&state.tray==='down'&&state.carrier&&req.seq===state.seq,'转层需要托盘退下、持方及匹配的序号');
   const [move]=cube.parseMoves([req.move]);const logical=move[0], q=move.endsWith('2')?2:move.endsWith("'")?-1:1;
   if(!ARM[facing[logical]]){
    facing=rotated(facing,carrier,1);
    add('whole-index',{pair:carrier,sign:1,expectedOrientation:facing});
   }
   const worldFace=facing[logical],arm=ARM[worldFace];
   assert(arm,'换向后仍无该面轴');
   if(carrier===AX[arm])transfer(other(carrier));
   add('capture',{arm,worldFace,move});add('confirm-pose',{arm,worldFace,move,expectedOrientation:facing});
   add('turn-layer',{arm,worldFace,move,q});add('withdraw',{arm});add('home',{arm});
   break;
  }
  default:throw Error('不支持的原语');
 }
 return Object.freeze({id:req.actionId,seq:state.seq,basis:src,steps:Object.freeze(out),scope:'digital',physicalAcceptance:false});
}
const recovery=Object.freeze({autoMove:false,autoRelease:false,requireReconcile:true,requiresRescanAfterPossibleMotion:true,
  preserveConfirmedHold:true,doNotBackDriveOrResume:true,instructions:'锁停并隔离动力；不盲开未故障夹爪、不推过卡点。如回弹/滑移/掉电后姿态未知，先从安全区加独立托护，重新确认受力、止点和 54 格，另开计划。'});
function event(program,step,type,fields={}){return {type,seq:program.seq,actionId:program.id,mechanicalPhase:step.type,scope:'digital',...fields};}
function advance(state,program,p){
 const s=copy(state), cursor=s.inFlight?.cursor??0, step=program?.steps?.[cursor];
 function reject(why){
  const f=copy(state);f.fault={reason:why,step:step?.type??'unknown',lastVerifiedRevision:state.revision,poseMustBeReconciled:true};
  return {state:f,event:{type:'blocked',seq:program?.seq??state.seq,actionId:program?.id??'unknown',reason:why,scope:'digital'},finished:true,recovery};
 }
 try{
  assert(!s.fault&&step&&program.scope==='digital','动作已阻断或计划缺失');
  assert(s.inFlight?(s.inFlight.id===program.id&&s.inFlight.basis===program.basis):snapshotKey(s)===program.basis,'动作已出序或计划不是当前状态');
  assert(p?.scope==='digital'&&p.stepId===step.id&&typeof p.source==='string'&&p.source.length,'证据过期、身份不明或不是数字范围');
  assert(!Object.values(p.health??{}).some(Boolean),'掉电、失持、故障或传感器冲突，保持原接管并锁停');
  assert(p.handsClear===true,'操作区未确认清空');
  const sk=p.sweep;
  assert(sk?.id&&sk.complete===true&&Number.isFinite(sk.lowerGapMm)&&sk.lowerGapMm>0,'当前步骤的整程净空证据不足');
  const ca=p.catcher;
  assert(ca?.id&&ca.passive===true&&ca.normalPathClear===true&&ca.interceptsSingleLoss===true,'独立被动接方证据缺失、与正常路径干涉或不能接住单失持');
  const jaw=p.clampStops;
  assert(jaw?.open===true&&jaw.closed===true&&jaw.overtravelExcluded===true,'开合硬限位、死点前止动或独立端位证明缺失');
  const arms=p.arms??{};
  const opened=(a,needsIndex=false)=>assert(arms[a]?.jaw==='open'&&arms[a]?.seenStop===true&&arms[a]?.source&&(!needsIndex||arms[a]?.driveIndexSettled===true),'机械头 '+a+' 未实证打开/退出或无可靠回零');
  const held=(a,role)=>{
   const h=arms[a];
   assert(h?.jaw==='closed'&&h?.seenStop===true&&h?.source&&h?.role===role&&h.seated===true&&h.noSlip===true&&h.retainedWithoutDrive===true&&h.staysInsideLayer===true&&h.driveIndexSettled===true,
          '机械头 '+a+' 未证明正位、正确层、无滑移及无驱动保持');
  };
  const requirePair=name=>{assert(Object.hasOwn(PAIRS,name),'缺少独立双腕');PAIRS[name].forEach(a=>held(a,'body'));};
  const verifyTray=(pos)=>assert(p.tray?.position===pos&&(pos==='up'?p.tray.locked===true&&p.tray.seated===true:p.tray.clearOfSweep===true),'托盘未在要求的止点/锁定或未清出扫掠');
  const verifyRoll=()=>assert(p.rollGuards?.hardEndStops===true&&p.rollGuards?.cablesClear===true&&p.rollGuards?.independentPosition===true,'滚转硬止点、线缆/路径或独立到位证明缺失');
  function withFrames(type,props={}){
   return event(program,step,type,{frames:p.frames??[],evidence:{source:p.source,sweepId:sk.id,catcherId:ca.id,physicalAcceptance:false},...props});
  }
  let out=withFrames('approach');
  switch(step.type){
   case 'seat':
    verifyTray('up');ARMS.forEach(a=>opened(a));s.loaded=true;break;
   case 'acquire':
    verifyTray('up');requirePair(step.pair);
    s.carrier=step.pair;s.pairHeld=[step.pair];
    break;
   case 'lower-tray':
    requirePair(s.carrier);verifyTray('down');
    s.tray='down';break;
   case 'transfer':
    verifyTray('down');requirePair(step.from);requirePair(step.pair);
    assert(s.carrier===step.from,'原持方腕记录不符');
    s.carrier=step.pair;s.pairHeld=[step.from,step.pair];
    break;
   case 'release-pair':
    if(step.keep==='tray'){assert(s.tray==='up','落方到托盘前禁止释放');verifyTray('up');}
    else {assert(s.carrier===step.keep&&s.carrier!==step.pair,'不可释放唯一持方');requirePair(step.keep);verifyTray('down');}
    PAIRS[step.pair].forEach(a=>opened(a));s.pairHeld=s.pairHeld.filter(x=>x!==step.pair);
    if(step.keep==='tray')s.carrier=null;
    out=withFrames('release');break;
   case 'whole-index': {
    verifyRoll();verifyTray('down');requirePair(step.pair);
    assert(s.carrier===step.pair,'整翻轴不等于承重轴');
    PAIRS[other(step.pair)].forEach(a=>opened(a));
    const [a,b]=PAIRS[step.pair], w=p.whole, f=p.frames, na=a+'_roll', nb=b+'_roll', eps=1e-4;
    assert(w?.worldAxis===s.carrier&&w.syncWitness===true&&Math.abs(w.anglesDeg?.[a]+step.sign*90)<eps&&Math.abs(w.anglesDeg?.[b]-step.sign*90)<eps,'同轴两腕旋转不成对、错向或不同步');
    assert(Array.isArray(f)&&f.length>1&&f.every((x,i)=>Number.isFinite(x.tMs)&&(!i||x.tMs>f[i-1].tMs)&&Number.isFinite(x.pose?.[na])&&Number.isFinite(x.pose?.[nb])),'整方翻必须有两腕的独立有序轨迹');
    const da=f.map(x=>x.pose[na]-f[0].pose[na]), db=f.map(x=>x.pose[nb]-f[0].pose[nb]);
    assert(Math.abs(da.at(-1)+step.sign*90)<eps&&Math.abs(db.at(-1)-step.sign*90)<eps&&da.every((x,i)=>Math.abs(x+db[i])<eps&&(!i||(db[i]-db[i-1])*step.sign>=-eps)),'同轴两腕中途失步、反向或终点误差');
    assert(known(p.orientation)&&eq(p.orientation,step.expectedOrientation),'整方实际到位方向不符');
    const start=f[0]?.cube?.quaternion,end=f.at(-1)?.cube?.quaternion;
    assert(start&&eq(cube.orientationFromQuaternion(start),s.orientation)&&end&&eq(cube.orientationFromQuaternion(end),p.orientation),'整翻画面起末姿不符');
    s.orientation={...p.orientation}; break;
   }
   case 'capture':
   case 'confirm-pose':
    verifyTray('down');verifyRoll();requirePair(s.carrier);held(step.arm,'target');
    assert(s.carrier===other(AX[step.arm]),'反扭矩支承不是正交双腕');
    PAIRS[AX[step.arm]].filter(a=>a!==step.arm).forEach(a=>opened(a));
    if(step.type==='capture'){s.activeTarget=step.arm;out=withFrames('support_confirmed',{gripOk:true});}
    else {
     assert(s.activeTarget===step.arm&&known(p.orientation)&&eq(s.orientation,p.orientation)&&WORLD[step.arm]===p.orientation[step.move[0]],'转层实际世界面/关节方向没有确认');
     out=withFrames('pose_confirmed',{orientation:{...p.orientation},clearanceOk:true});
    }
    break;
   case 'turn-layer': {
    verifyTray('down');verifyRoll();requirePair(s.carrier);held(step.arm,'target');
    assert(s.carrier===other(AX[step.arm])&&s.activeTarget===step.arm&&s.seq===program.seq,'正交反扭矩或转层序号不符');
    PAIRS[AX[step.arm]].filter(a=>a!==step.arm).forEach(a=>opened(a));
    const f=p.frames, name=step.arm+'_roll', drive=p.drive;
    assert(known(p.orientation)&&eq(s.orientation,p.orientation)&&p.orientation[step.move[0]]===step.worldFace,'当前整方位姿或层不符');
    assert(drive?.worldFace===step.worldFace&&drive.signedQuarterTurns===step.q,'驱动回报面或顺逆不符');
    assert(Array.isArray(f)&&f.length>1&&f.every((a,i)=>Number.isFinite(a.tMs)&&(!i||a.tMs>f[i-1].tMs)&&Number.isFinite(a.pose?.[name])),'关节轨迹缺失或乱序');
    assert(Math.abs(f.at(-1).pose[name]-f[0].pose[name]-step.q*90)<1e-4&&f.every((a,i)=>!i||(a.pose[name]-f[i-1].pose[name])*Math.sign(step.q)>=-1e-4),'实关节短转、超转或中途反向');
    const [axis,side]=LOCAL[step.move[0]], end=f.at(-1).cube?.turn;
    assert(end?.axis===axis&&end.side===side&&Math.abs(end.degrees+side*step.q*90)<1e-4&&
      f.every(a=>eq(cube.orientationFromQuaternion(a.cube?.quaternion),s.orientation)),'转层角证据不符，或让整方跟着转');
    s.seq++;
    out=withFrames('layer_turn_complete',{worldFace:drive.worldFace,signedQuarterTurns:drive.signedQuarterTurns,
        driveJoint:{id:name,worldFace:drive.worldFace,degreesPerQuarter:90},gripOk:true,clearanceOk:true});
    break;
   }
   case 'withdraw':
    verifyTray('down');requirePair(s.carrier);opened(step.arm);s.activeTarget=null;
    out=withFrames('release');break;
   case 'home':
    verifyTray('down');requirePair(s.carrier);verifyRoll();opened(step.arm,true);
    out=withFrames('home');break;
   case 'raise-tray':
    requirePair(s.carrier);verifyTray('up');s.tray='up';break;
   case 'unload':
    assert(!s.carrier,'持方未交托盘，不可卸料');verifyTray('up');ARMS.forEach(a=>opened(a));s.loaded=false;break;
   default:throw Error('未知数字原语');
  }
  s.revision++;
  const finished=cursor+1===program.steps.length;
  s.inFlight=finished?null:{id:program.id,basis:program.basis,cursor:cursor+1};
  return {state:s,event:out,finished};
 }catch(e){return reject(e.message);}
}
module.exports=Object.freeze({AXES,PAIRS,WORLD,NOMINAL_JAW,initialPose,plan,advance,recovery});

