/* Digital four-axis mechanics, separated from logical cube state and from hardware. */
(function expose(root,factory){
 const api=factory();
 if(typeof module==='object'&&module.exports)module.exports=api;
 else root.QuadFourArm=api;
})(typeof globalThis==='object'?globalThis:this,function(){
 'use strict';
 const ARMS=['R','L','F','B'];
 const PAIR={x:['R','L'],z:['B','F']}; // In viewer coordinates, physical B sits at +Z.
 const WORLD_FOR_ARM={R:'R',L:'L',F:'B',B:'F'};
 const ARM_FOR_WORLD={R:'R',L:'L',F:'B',B:'F'};
 const NORMAL={R:[1,0,0],L:[-1,0,0],U:[0,1,0],D:[0,-1,0],F:[0,0,1],B:[0,0,-1]};
 const DIR={R:['x',1],L:['x',-1],U:['y',1],D:['y',-1],F:['z',1],B:['z',-1]};
 const AXIS={R:'x',L:'x',F:'z',B:'z'};
 const DROP=40.8, PARK=50;
 const I=[0,0,0,1], VEC={x:[1,0,0],y:[0,1,0],z:[0,0,1]};
 const LIMITS='名义机械轨迹；软件门通过不等于台架夹持、联锁或上电许可。';
 const clone=x=>JSON.parse(JSON.stringify(x));
 const turnToken=m=>{
  const a=typeof m==='string' && /^([URFDLB])([2']?)$/.exec(m);
  if(!a)throw Error('仅支持合法的 Singmaster 外层记号');
  return {face:a[1],q:a[2]==='2'?2:a[2]==="'"?-1:1};
 };
 const qmul=(a,b)=>[
  a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],
  a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],
  a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],
  a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
 const qax=(axis,deg)=>{const t=deg*Math.PI/360;return [...VEC[axis].map(x=>x*Math.sin(t)),Math.cos(t)];};
 const qvec=(q,v)=>qmul(qmul(q,[...v,0]),[-q[0],-q[1],-q[2],q[3]]).slice(0,3);
 const qrot=(q,v)=>qvec(q,v).map(x=>Math.round(x)||0);
 const faceOf=v=>Object.keys(NORMAL).find(f=>NORMAL[f].every((x,i)=>x===v[i]));
 function rotateMap(q){
  return Object.fromEntries(Object.keys(NORMAL).map(f=>[f,faceOf(qrot(q,NORMAL[f]))]));
 }
 function orientation(q){
  const x=qrot(q,NORMAL.R),y=qrot(q,NORMAL.U),z=qrot(q,NORMAL.F);
  return [x[0],y[0],z[0],x[1],y[1],z[1],x[2],y[2],z[2]];
 }
 const vertical=a=>a.roll%180===0;
 const exactPark=a=>a.roll===PARK;
 const closed=(s,p)=>p.every(a=>s.arms[a].closed);
 const opened=(s,p)=>p.every(a=>!s.arms[a].closed);
 const pair=s=>Object.values(PAIR).some(p=>closed(s,p));
 const support=s=>!s.loaded?'未装方':[
  s.drop===0?'托盘':null,closed(s,PAIR.z)?'F/B':null,closed(s,PAIR.x)?'R/L':null
 ].filter(Boolean).join('＋')||'无支撑';
 const armsOppositeAxis=a=>AXIS[a]==='x'?PAIR.z:PAIR.x;
 const validSet=as=>Array.isArray(as)&&as.length>0&&new Set(as).size===as.length&&as.every(a=>ARMS.includes(a));
 function initial(){
  return {drop:0,keys:false,loaded:false,cubeY:208,orientation:[...I],faceMap:rotateMap(I),
   arms:Object.fromEntries(ARMS.map(a=>[a,{roll:PARK,closed:false}])),seq:0,flips:0,phase:'empty'};
 }
 function validContext(s){
  return !!s&&ARMS.every(a=>s.arms?.[a]&&Number.isFinite(s.arms[a].roll)&&typeof s.arms[a].closed==='boolean')&&
   (s.drop===0||s.drop===DROP)&&Array.isArray(s.orientation)&&s.orientation.length===4&&
   s.orientation.every(Number.isFinite)&&Math.abs(Math.hypot(...s.orientation)-1)<1e-7&&
   Object.values(NORMAL).every(v=>qvec(s.orientation,v).every(x=>Math.abs(x-Math.round(x))<1e-7))&&
   s.faceMap&&Object.keys(NORMAL).every(f=>s.faceMap[f]===rotateMap(s.orientation)[f])&&
   Number.isInteger(s.seq)&&s.seq>=0&&typeof s.keys==='boolean'&&typeof s.loaded==='boolean';
 }
 const fail=msg=>{throw Error(msg);};
 function advance(state,k){
  if(!validContext(state))fail('非法的四臂上下文');
  if(!k||typeof k.type!=='string')fail('缺少机械原语');
  const s=clone(state),c=s.arms;
  const loaded=()=>{if(!s.loaded)fail('未装方：没有可操作的承重支撑');};
  const down=()=>{loaded();if(s.drop!==DROP)fail('托盘未退到下限，禁止旋转工作');};
  const ensureSupport=()=>{if(s.loaded&&s.drop!==0&&!pair(s))fail('无完整对臂承重 support');};
  switch(k.type){
   case 'index-keys':
    if(s.drop!==0||typeof k.in!=='boolean'||s.keys===k.in||(!k.in&&s.loaded&&!closed(s,PAIR.z)))fail('32054钥匙只在上位插拔；有方时拔钥前必须F/B承重');
    s.keys=k.in;break;
   case 'insert':
    if(s.loaded||!s.keys||s.drop!==0||!opened(s,ARMS)||!ARMS.every(a=>exactPark(c[a])))fail('装方需要托盘上位及四爪开在装料角');
    s.loaded=true;s.cubeY=140;s.phase='tray';break;
   case 'remove':
    if(!s.loaded||!s.keys||s.drop!==0||!opened(s,ARMS)||!ARMS.every(a=>exactPark(c[a])))fail('卸方需要托盘上位承重及四爪开在装料角');
    s.loaded=false;s.cubeY=208;s.phase='empty';break;
   case 'grip': {
    loaded();
    if(!validSet(k.arms)||typeof k.closed!=='boolean')fail('不合法的夹持命令');
    if(k.arms.some(a=>c[a].closed===k.closed))fail('夹爪已经在目标状态');
    if(s.drop===0&&(!s.keys||k.arms.some(a=>!PAIR.z.includes(a)||c[a].roll!==0)||!PAIR.x.every(a=>!c[a].closed&&exactPark(c[a]))))fail('托盘上位只允许 F/B 零位交接，R/L 必须张开停在50°');
    for(const a of k.arms)c[a].closed=k.closed;
    ensureSupport();break;
   }
   case 'tray':
    loaded();
    if(s.keys||k.drop===s.drop||![0,DROP].includes(k.drop))fail('托盘只能走名义硬止点之间的完整行程');
    if(!closed(s,PAIR.z)||!PAIR.z.every(a=>c[a].roll===0)||!PAIR.x.every(a=>!c[a].closed&&exactPark(c[a])))fail('托盘移动前须F/B零位已承重、R/L开至50°');
    s.drop=k.drop;s.phase=k.drop===0?'tray':'work';break;
   case 'empty-roll':{
    loaded();
    const as=Object.keys(k.end||{});
    if(!validSet(as)||!as.every(a=>AXIS[a]===AXIS[as[0]]&&!c[a].closed))fail('仅可让同轴且开爪的机械头空转');
    const target=as.map(a=>k.end[a]);
    if(s.drop===0){
     if(as.some(a=>AXIS[a]!=='z'||![0,PARK].includes(c[a].roll)||![0,PARK].includes(k.end[a]))||!PAIR.x.every(a=>exactPark(c[a])&&!c[a].closed))fail('上位仅允许 F/B 50°↔0°装卸轨迹');
    }else {
     if(!armsOppositeAxis(as[0]).every(a=>vertical(c[a])))fail('相邻臂不竖直，禁止空转');
     if(!closed(s,armsOppositeAxis(as[0])))fail('空转前相邻承重对必须都夹住');
     if(target.some(x=>!Number.isFinite(x)||x< -180||x>180||(x!==PARK&&x%90!==0)))fail('空转角不在数字门范围');
     if(as.some((a,i)=>(target[i]===PARK||exactPark(c[a]))&&AXIS[a]!=='x'))fail('工作位50°只用于 R/L 装卸让位');
    }
    for(const a of as)c[a].roll=k.end[a];ensureSupport();break;
   }
   case 'whole-flip':{
    down();
    const moving=PAIR[k.axis], other=k.axis==='x'?PAIR.z:PAIR.x;
    if(!moving||![-1,1].includes(k.q)||!closed(s,moving)||!opened(s,other)||!other.every(a=>vertical(c[a]))||!moving.every(a=>c[a].roll===0))fail('整翻须零位同轴夹紧，正交对开且竖直，同步接力');
    c[moving[0]].roll=-k.q*90;c[moving[1]].roll=k.q*90;
    s.orientation=qmul(qax(k.axis,k.q*90),s.orientation);
    s.faceMap=rotateMap(s.orientation);s.flips++;
    break;
   }
   case 'turn-layer':{
    down();
    const t=turnToken(k.move), a=k.arm;
    if(k.seq!==s.seq||!ARMS.includes(a)||WORLD_FOR_ARM[a]!==s.faceMap[t.face])fail('逻辑面到实际夹臂映射错误或序号失配');
    if(k.q!==t.q)fail('目标层实际转角方向 sign 错误');
    if(!c[a].closed||!vertical(c[a])||!closed(s,armsOppositeAxis(a))||!armsOppositeAxis(a).every(b=>vertical(c[b])))fail('目标夹臂或正交双臂反扭矩支撑未确认');
    c[a].roll+=k.q*90;s.seq++;
    break;
   }
   default:fail('未知机械原语');
  }
  ensureSupport();
  return s;
 }
 function engine(makePose){
  const blend=(a,b,t)=>a+(b-a)*t;
  const phase=s=>s.loaded?(s.drop?'work':'tray'):'empty';
  function frames(before,after,k,ms){
   const tmove=k.type==='turn-layer'?turnToken(k.move):null;
   return Array.from({length:13},(_,i)=>{
    const t=i/12,r={},g={};
    for(const a of ARMS){r[a]=blend(before.arms[a].roll,after.arms[a].roll,t);g[a]=Math.round(blend(before.arms[a].closed?0:12,after.arms[a].closed?0:12,t));}
    const cube={position:[0,blend(before.cubeY,after.cubeY,t),0],
     quaternion:k.type==='whole-flip'?qmul(qax(k.axis,k.q*90*t),before.orientation):[...before.orientation]};
    if(tmove){const [axis,side]=DIR[tmove.face];cube.turn={axis,side,degrees:-side*k.q*90*t};}
    const tMs=Math.round(t*ms);
    const pose=makePose(blend(before.drop,after.drop,t),r,g);
    pose.key_R=pose.key_L=blend(before.keys?0:24,after.keys?0:24,t);
    return {tMs,pose,cube,
     mode:phase(i===12?after:before),contact:'承重：'+support(i===12?after:before),warning:LIMITS};
   });
  }
  function makeSteps(ctx){
   let state=clone(ctx); const steps=[];
   function add(k,duration=420){
    const before=state;state=advance(before,k);
    const o={type:k.type,command:k,before,after:state,frames:frames(before,state,k,duration)};
    if(k.type==='turn-layer'){
     const anchor=armsOppositeAxis(k.arm);
     o.evidence={
      grip:{source:'settled rig jaw states',target:k.arm,anchor:[...anchor],targetClosed:before.arms[k.arm].closed,
       pairClosed:closed(before,anchor),pairVertical:anchor.every(a=>vertical(before.arms[a])),physicalForceVerified:false},
      clearance:{scope:'nominal-kinematic-domain',motionId:'v4-down-vertical-perpendicular',
       trayDropMm:before.drop,axis:AXIS[k.arm],angleDeg:k.q*90,adjacentStationary:anchor.every(a=>before.arms[a].roll===state.arms[a].roll),
       chassisSampleSheet:'validation.json',meshCertificate:'mechanical rollout checked by the admissible state rule; not a pairwise continuous whole-machine certificate',
       wholeMachinePhysicalSweepVerified:false}
     };
     o.completion={type:'layer_turn_complete',scope:'digital',seq:k.seq,move:k.move,worldFace:WORLD_FOR_ARM[k.arm],signedQuarterTurns:k.q,
      gripOk:o.evidence.grip.targetClosed&&o.evidence.grip.pairClosed&&o.evidence.grip.pairVertical,
      clearanceOk:o.evidence.clearance.adjacentStationary&&before.drop===DROP};
    }
    steps.push(o);return o;
   }
   return {add,steps,get state(){return state;}};
  }
  function reposition(s,k,close){
   const other=k==='x'?'z':'x', mover=PAIR[k], stable=PAIR[other];
   s.add({type:'grip',arms:stable,closed:false});
   s.add({type:'whole-flip',axis:k,q:1},740);
   s.add({type:'grip',arms:stable,closed:true});
   s.add({type:'grip',arms:mover,closed:false});
   s.add({type:'empty-roll',end:Object.fromEntries(mover.map(a=>[a,0]))},580);
   if(close)s.add({type:'grip',arms:mover,closed:true});
  }
  const combine=steps=>{
   let time=0, result=[];
   for(const s of steps){for(const f of s.frames.slice(result.length?1:0))result.push({...f,tMs:time+f.tMs});time+=s.frames.at(-1).tMs;}
   return result;
  };
  const hold=f=>[{...f,tMs:0},{...f,tMs:220}];
  function compileMove(ctx,req){
   try{
    const {move,seq,actionId}=req||{},t=turnToken(move);
    if(!validContext(ctx)||seq!==ctx.seq)fail('转层请求序号错误');
    const s=makeSteps(ctx);
    if(!s.state.loaded){
     if(!s.state.keys)s.add({type:'index-keys',in:true},320);
     s.add({type:'insert'},900);
     s.add({type:'empty-roll',end:{F:0,B:0}},780);
     s.add({type:'grip',arms:PAIR.z,closed:true});
     s.add({type:'index-keys',in:false},320);
     s.add({type:'tray',drop:DROP},920);
     s.add({type:'empty-roll',end:{R:90,L:90}},560);
     s.add({type:'empty-roll',end:{R:0,L:0}},650);
     s.add({type:'grip',arms:PAIR.x,closed:true});
    }
    if(s.state.drop!==DROP||!closed(s.state,ARMS)||!ARMS.every(a=>s.state.arms[a].roll===0))fail('上一段未回到四爪工作基准，不能续编');
    if(!ARM_FOR_WORLD[s.state.faceMap[t.face]])reposition(s,s.state.flips%2?'z':'x',true);
    const arm=ARM_FOR_WORLD[s.state.faceMap[t.face]];
    if(!arm)fail('整方换姿未把目标面送到实体转轴');
    const layer=s.add({type:'turn-layer',arm,q:t.q,seq,move},Math.abs(t.q)===2?980:700);
    const mark=s.steps.length-1;
    s.add({type:'grip',arms:[arm],closed:false});
    s.add({type:'empty-roll',end:{[arm]:0}},Math.abs(t.q)===1?620:740);
    s.add({type:'grip',arms:[arm],closed:true});
    const before=layer.frames[0], {turn:omit,...baseCube}=before.cube;
    const stationary={...before,cube:baseCube};
    const prefix=s.steps.slice(0,mark), post=s.steps.slice(mark+1);
    const base={seq,actionId};
    const event=(type,frames,fields)=>({...base,type,frames,contact:frames.at(-1).contact,...fields});
    const events=[
     event('approach',prefix.length?combine(prefix):hold(stationary)),
     event('support_confirmed',hold(stationary),{gripOk:layer.completion.gripOk,evidence:layer.evidence.grip,scope:'digital'}),
     event('pose_confirmed',hold(stationary),{orientation:layer.before.faceMap,matrix:orientation(layer.before.orientation),clearanceOk:true,scope:'digital'}),
     event('layer_turn_complete',layer.frames,{worldFace:layer.completion.worldFace,signedQuarterTurns:layer.completion.signedQuarterTurns,driveJoint:{id:arm+'_roll',worldFace:layer.completion.worldFace,degreesPerQuarter:90},gripOk:layer.completion.gripOk,clearanceOk:layer.completion.clearanceOk,evidence:layer.evidence,scope:'digital'}),
     event('release',combine(post.slice(0,1)),{scope:'digital'}),
     event('home',combine(post.slice(1)),{scope:'digital'})
    ];
    return {ok:true,state:s.state,context:s.state,steps:s.steps,events};
   }catch(e){return {ok:false,state:ctx,context:ctx,steps:[],events:[],error:e?.message||String(e)};}
  }
  function unload(ctx){
   const s=makeSteps(ctx);
   if(!s.state.loaded)return {ok:true,state:s.state,context:s.state,steps:[],events:[],frames:[]};
   if(s.state.drop!==DROP||!closed(s.state,ARMS)||!ARMS.every(a=>s.state.arms[a].roll===0))fail('不能在未归位的机构上启动卸料');
   s.add({type:'grip',arms:PAIR.x,closed:false});
   s.add({type:'empty-roll',end:{R:90,L:90}},520);
   s.add({type:'empty-roll',end:{R:PARK,L:PARK}},520);
   s.add({type:'tray',drop:0},920);
   s.add({type:'index-keys',in:true},320);
   s.add({type:'grip',arms:PAIR.z,closed:false});
   s.add({type:'empty-roll',end:{F:PARK,B:PARK}},600);
   s.add({type:'remove'},850);
   return {ok:true,state:s.state,context:s.state,steps:s.steps,events:[],frames:combine(s.steps)};
  }
  function plan(moves,ctx=initial()){
   const trail=[];
   for(const m of moves){const a=compileMove(ctx,{move:m,seq:ctx.seq,actionId:'four-'+ctx.seq});if(!a.ok)return {...a,trail};trail.push(a);ctx=a.context;}
   return {ok:true,context:ctx,trail};
  }
  return {initial,compile:(ctx,move,seq)=>compileMove(ctx,{move,seq,actionId:'four-'+seq}),compileMove,unload,plan};
 }
 function rigFromSamples(meta){
  return (drop,roll,openings)=>{
   const a=Math.asin((meta.noseY+drop-meta.pivotY)/meta.reach),b=Math.asin((meta.noseY-meta.pivotY)/meta.reach);
   const d={tray:drop,lift:(a-b)*180/Math.PI};
   for(const hand of ARMS){
    d[hand+'_roll']=roll[hand];
    for(const [label,value] of Object.entries(meta.jaws[openings[hand]]))d[hand+label]=value;
   }
   return d;
  };
 }
 return {engine,advance,initial,rigFromSamples,orientation,rotateMap,AXIS,WORLD_FOR_ARM};
});
