/* One driven bilateral four-bar, one table. No physical-I/O or acceptance claims. */
(function (root,factory) {
  const engine=factory();
  if(typeof module==='object'&&module.exports) module.exports=engine;
  if(root) root.TurntableMechanism=engine;
})(typeof window!=='undefined'?window:globalThis, function(){
'use strict';
const R=Math.PI/180, TOL=1e-8, OPEN=16, MIDDLE=20, STEP=1.5;
const axes={U:[0,1,0],R:[1,0,0],F:[0,0,1],D:[0,-1,0],L:[-1,0,0],B:[0,0,-1]};
const I=[0,0,0,1], IDMAP=Object.fromEntries(Object.keys(axes).map(x=>[x,x]));
const add=(a,b)=>a.map((x,i)=>x+b[i]), minus=(a,b)=>a.map((x,i)=>x-b[i]), mul=(a,s)=>a.map(x=>x*s);
const len=a=>Math.hypot(...a), unit=a=>mul(a,1/len(a));
const rot2=(a,t)=>[a[0]*Math.cos(t)-a[1]*Math.sin(t),a[0]*Math.sin(t)+a[1]*Math.cos(t)];
const yaw=a=>Math.atan2(a[1],a[0])/R;
const round=x=>Math.abs(x)<TOL?0:x;
const qrot=(axis,deg)=>{const q=[0,0,0,Math.cos(deg*R/2)];q['xyz'.indexOf(axis)]=Math.sin(deg*R/2);return q;};
function qm(a,b){const [x,y,z,w]=a,[u,v,t,k]=b;return [w*u+x*k+y*t-z*v,w*v-x*t+y*k+z*u,w*t+x*v-y*u+z*k,w*k-x*u-y*v-z*t];}
function qvec(q,v){return qm(qm(q,[...v,0]),[-q[0],-q[1],-q[2],q[3]]).slice(0,3);}
function orientation(q){
  const result={};
  for(const [k,v] of Object.entries(axes)){
    const det=qvec(q,v).map(x=>Math.round(x)).join(',');
    const f=Object.keys(axes).find(x=>axes[x].join(',')===det);
    if(!f)throw Error('not a proper face orientation');
    result[k]=f;
  }
  if(new Set(Object.values(result)).size!==6)throw Error('orientation is not bijective');
  return result;
}
function reach(q,face){
  const stack=[{q,path:[]}], seen=new Set();
  while(stack.length){
    const cur=stack.shift(),o=orientation(cur.q),k=Object.values(o).join('');
    if(seen.has(k))continue;
    if(face&&o[face]==='D')return cur.path;
    seen.add(k);
    for(const move of ['y','x']){
      stack.push({q:qm(qrot(move,90),cur.q),path:[...cur.path,move]});
    }
  }
  return face?null:seen.size;
}
function linkage(input){
  if(!Number.isFinite(input)||input<0||input>90)throw Error('crank outside 0°..90°');
  const A=[-48,-48],B=[-32,-96],P0=[-48,0],Q0=[-32,-16],pq0=minus(Q0,P0);
  const p=add(A,rot2(minus(P0,A),-input*R));
  const v=minus(B,p),dist=len(v),e=unit(v),n=rot2(e,Math.PI/2);
  const r=len(pq0),s=80,m=(r*r+dist*dist-s*s)/(2*dist);
  const hs=r*r-m*m;
  if(hs<=0)throw Error('four-bar tangent/branch loss');
  const q=add(p,add(mul(e,m),mul(n,Math.sqrt(hs))));
  const delta=yaw(minus(q,p))-yaw(pq0);
  const roll=Math.atan2(Math.sin(delta*R),Math.cos(delta*R))/R;
  const center=minus(p,rot2(P0,roll*R)).map(round);
  return {p,q,roll:round(roll),center,follower:round(yaw(minus(q,B))-yaw(minus(Q0,B))),branchHeight:Math.sqrt(hs)};
}
function initial(){return {orientation:I.slice(),map:{...IDMAP},deckDeg:0,crank:0,jaw:OPEN,cupSeated:true,gripOk:false,seq:0,moves:[],fault:null};}
function geom(s){
  const f=linkage(s.crank);
  return {table:s.deckDeg,drive:-3*s.deckDeg,
     crank:-s.crank,follower:f.follower, carriage_y:f.center[0],carriage_z:f.center[1],
     carriage_roll:f.roll,jaw_left:s.jaw,jaw_right:s.jaw,jaw_gear:(s.jaw*180)/(6*Math.PI)};
}
function cameraCube(s,{turn=null,stand=false,applyRoll=false}={}){
  const f=linkage(s.crank);
  let cube={position:[0,0,0],quaternion:s.orientation.slice(),moves:s.moves.slice()};
  if(!stand&&applyRoll){
    cube.position=[0,...f.center];
    cube.quaternion=qm(qrot('x',f.roll),cube.quaternion);
  }
  if(turn) cube.turn=turn;
  return cube;
}
function sampling(period,fn){
  const n=Math.max(1,Math.ceil(period/STEP));
  return Array.from({length:n+1},(_,i)=>fn(i/n,i,n));
}
const normalize=f=>({no_grip:'grip',noGrip:'grip',missing_support:'grip',blocked_clearance:'collision',unseated:'seat',
  not_seated:'seat',incomplete_turn:'incomplete',motion_incomplete:'incomplete',broken_latch:'latch',
  interlock:'collision'}[f]??f);
function compileMove(ctx,req){
  const {move,seq,actionId}=req??{};
  let fault=req?.fault;fault=normalize(typeof fault==='object'&&fault!==null?fault.kind:fault);
  const s=ctx?{...ctx,orientation:ctx.orientation?.slice(),moves:ctx.moves?.slice()} : initial();
  const events=[];
  const tag=(type,frames=[],payload={})=>{
    events.push({type,seq,actionId,frames,...payload});return events.at(-1);
  };
  function blocked(reason){s.fault=reason;tag('blocked',[],{reason,gripOk:false,clearanceOk:false});return {ok:false,reason,events,context:s};}
  if(!/^([URFDLB])([2']?)$/.test(move??'')||!Number.isInteger(seq)||seq!==s.seq||typeof actionId!=='string'||!actionId)return blocked('invalid_command_or_sequence');
  if(s.fault||!s.cupSeated||s.crank!==0||s.jaw!==OPEN||s.deckDeg!==0)return blocked('unknown_or_non_home_state');
  if(fault&&!['grip','collision','seat','incomplete','latch'].includes(fault))return blocked('unknown_feedback_fault');
  const [face,suf]=[move[0],move[1]??''];
  const q=suf==="'"?-1:suf==='2'?2:1;
  const v=axes[face],localAxis='xyz'[v.findIndex(x=>x)],side=v.find(x=>x);
  const frame=(st,ms,contact,opt)=>({tMs:Math.round(ms),pose:geom(st),cube:cameraCube(st,opt),contact,mode:st.jaw===0?'CAPTURE':'CLEAR'});
  const transition=(kind,percent,ms,label,fn,d={})=>tag(kind,sampling(percent,(t)=>{const f=fn(t);return frame(f.s,t*ms,label,f.options);}),d);
  const park=(kind='release')=>{
    if(!s.cupSeated||s.crank!==0)throw Error('cannot release before weight transfer');
    const from=s.jaw;transition(kind,OPEN,210,'方已落座，解除对夹；夹头向外退，杯托承重。',t=>({s:{...s,jaw:from+(OPEN-from)*t}}));
    s.jaw=OPEN;s.gripOk=false;
  };
  const clamp=(forOperation)=>{
    if(!s.cupSeated||s.crank!==0)return false;
    const from=s.jaw;
    transition('approach',OPEN,230,'转台停止；双侧夹指沿 +/−X 合拢，全程杯托承重。',t=>({s:{...s,jaw:from*(1-t)}}),{operation:forOperation});
    s.jaw=0;
    if(fault==='grip'||fault==='latch')return false;
    s.gripOk=true;
    tag('support_confirmed',[frame(s,0,'模型反馈：两面均已夹住，过中心硬止挡承力。'),frame(s,65,'保持状态已确认；未改变贴纸。')],{gripOk:true,operation:forOperation});
    return true;
  };
  const rotateWholeY=()=>{
    const u=s.deckDeg,k=s.orientation;
    transition('reorient_y',90,550,'夹头已张开；转台带整个魔方绕世界 +Y，内部层不转。',t=>({s:{...s,deckDeg:u+90*t,orientation:qm(qrot('y',90*t),k)}}));
    s.deckDeg+=90;s.orientation=qm(qrot('y',90),k);
  };
  const restoreCup=(target=0)=>{
    if(Math.abs(s.deckDeg-target)<TOL)return true;
    if(!s.gripOk&&!clamp('reindex'))return false;
    if(fault==='seat'||fault==='collision')return false;
    transition('lift_for_reindex',MIDDLE,390,'夹头完全接管；同一四杆输入前 20°使方抬离杯唇。',t=>({s:{...s,crank:MIDDLE*t},options:{applyRoll:true}}));
    s.crank=MIDDLE;s.cupSeated=false;
    let from=s.deckDeg;
    transition('empty_cup_home',Math.abs(from-target),520,'魔方由夹头持住，空杯回定位；不改变刚体朝向或贴纸。',t=>({s:{...s,deckDeg:from+(target-from)*t},options:{applyRoll:true}}));
    s.deckDeg=target;
    transition('reseat',MIDDLE,360,'杯到零位并停稳；四杆复位将魔方落回原朝向。',t=>({s:{...s,crank:MIDDLE*(1-t)},options:{applyRoll:true}}));
    s.crank=0;s.cupSeated=true;
    return true;
  };
  const flip=()=>{
    if(!restoreCup(90))return false;
    if(Math.abs(s.deckDeg-90)>TOL)return false;
    if(!s.gripOk&&!clamp('flip'))return false;
    if(fault==='seat'||fault==='collision')return false;
    const origin=s.orientation;
    transition('turn_whole_x',90,1100,'A—P/B—Q 驱动，四杆完全约束质心移动；落座前始终保夹。',t=>({s:{...s,crank:90*t},options:{applyRoll:true}}));
    s.crank=90;s.orientation=qm(qrot('x',90),origin);s.cupSeated=true;
    transition('release',OPEN,180,'新面正落在托盘；两侧夹指张开，重量交还杯托。',t=>({s:{...s,jaw:OPEN*t},options:{stand:true}}),{operation:'flip'});
    s.jaw=OPEN;s.gripOk=false;
    transition('recover_rocker',90,750,'张开夹指后，空四杆沿原路返回；魔方留在新姿态。',t=>({s:{...s,crank:90*(1-t)},options:{stand:true}}));
    s.crank=0;
    return true;
  };
  if(fault==='collision')return blocked('mechanical_clearance_not_confirmed');
  if(fault==='seat')return blocked('cube_not_confirmed_seated');
  const route=reach(s.orientation,face);
  if(!route)return blocked('no_orientation_route');
  for(const op of route){
    if(op==='x'&&!flip())return blocked('clamp_or_landing_not_confirmed');
    if(op==='y'){
      if(s.jaw!==OPEN)park();
      rotateWholeY();
    }
  }
  // Orient the low cup to its validated longitudinal lips before engaging the layer.
  if(!restoreCup())return blocked('could_not_reindex_cup_with_support');
  if(!s.gripOk&&!clamp('bottom'))return blocked('upper_two_layers_not_supported');
  const map=orientation(s.orientation);
  if(map[face]!=='D'||!s.cupSeated||!s.gripOk)return blocked('reference_face_or_support_mismatch');
  tag('pose_confirmed',[frame(s,0,'世界下方是目标面；上两层夹紧，托盘座实，允许 D。')],{orientation:map,clearanceOk:true});
  const angle=q*90;
  const complete=fault==='incomplete'?0.55:1;
  transition('turn_layer',Math.abs(angle*complete),720,'夹头固定上两层，杯扭底层；方的整体四元数不变。',t=>({s:{...s,deckDeg:angle*complete*t},
    options:{turn:{axis:localAxis,side,degrees:-side*angle*complete*t}}}),{worldFace:'D',gripOk:true,clearanceOk:true});
  s.deckDeg=angle*complete;
  if(complete!==1)return blocked('turn_stopped_short_requires_rescan');
  s.moves=[...s.moves,move];
  tag('layer_turn_complete',[frame(s,0,'实际杯角到达整步，提交该外层。')],{orientation:map,worldFace:'D',move,
    signedQuarterTurns:q,gripOk:true,clearanceOk:true,driveJoint:{id:'table',worldFace:'D',degreesPerQuarter:90}});
  if(!restoreCup())return blocked('layer_done_cup_rehome_failed');
  park();
  s.seq++;s.map=map;
  tag('home',[frame(s,0,'杯、翻压臂和双夹指均恢复；整方姿态取本次实值。')],{orientation:map,cupSeated:true,clearanceOk:true});
  return {ok:true,events,context:s};
}
return Object.freeze({initial,compileMove,linkage,orientation,orientationCount:()=>reach(I,null),geom});
});
