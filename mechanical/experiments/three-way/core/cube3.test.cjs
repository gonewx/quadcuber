'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const Q = require('./cube3.js');
const SOLVED = 'UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB';
const expectedU = 'UUUUUUUUUBBBRRRRRRRRRFFFFFFDDDDDDDDDFFFLLLLLLLLLBBBBBB';
const S = 'F U2 L D B2 R2 U F2 D2 R B L2 D R F U2 L D2 F2 U R2 F L2 B D2 U B2 D L2';
const swap = (s,a,b) => {const c=[...s]; [c[a],c[b]]=[c[b],c[a]]; return c.join('');};
const cycle = (s,a,b,c) => {const f=[...s]; [f[a],f[b],f[c]]=[f[c],f[a],f[b]]; return f.join('');};
const I = {U:'U',R:'R',F:'F',D:'D',L:'L',B:'B'};
const Y = {U:'U',R:'B',F:'R',D:'D',L:'F',B:'L'};
function syntheticCompiler(changes = {}) {
 return ({seq,actionId,move,orientation}) => {
   const env = {seq,actionId};
   const next = changes.pose || orientation;
   const phase = { ...env, type:'pose_confirmed', orientation:next, clearanceOk:true };
   const held = { ...env, type:'support_confirmed', gripOk:true };
   const turn = {...env,type:'layer_turn_complete',worldFace:next[move[0]],signedQuarterTurns:move.endsWith('2')?2:move.endsWith("'")?-1:1,gripOk:true,clearanceOk:true};
   const [axis,side] = ({R:['x',1],L:['x',-1],U:['y',1],D:['y',-1],F:['z',1],B:['z',-1]})[move[0]];
   turn.frames=[{tMs:0,cube:{turn:{axis,side,degrees:-side*turn.signedQuarterTurns*90}}}];
   const events = [held,phase,{...turn,...changes.turn},{...env,type:'home'}];
   if(changes.skipSupport) events.shift();
   if(changes.repeat) events.push(turn);
   if(changes.blocked) return {events:[{...env,type:'approach'},{...env,type:'blocked',reason:'reach bound'}]};
   return {events};
 };
}
test('URFDLB 外观逐行与顺时针 U 的独立已知贴纸条匹配',()=>{
 assert.equal(Q.SOLVED,SOLVED); assert.equal(Q.applyMove(SOLVED,'U'),expectedU);
 assert.equal(Q.fromMoves("R U F2 D' L B2 B2 L' D F2 U' R'"),SOLVED);
 const vendor=require('./vendor/cube.js');
 for(const m of Q.parseMoves("U R F D L B U' R' F' D' L' B' U2 R2 F2 D2 L2 B2"))
   assert.equal(Q.applyMove(SOLVED,m),new vendor().move(m).asString(),m);
});
test('独立审计拒绝单棱翻转、单角扭转、两棱互换和中心错配',()=>{
 for(const [bad,msg] of [[swap(SOLVED,5,10),/棱.*翻/],[cycle(SOLVED,8,9,20),/角.*扭/],[swap(SOLVED,10,19),/奇偶/],[swap(SOLVED,4,13),/中心/]]) {
    const out=Q.validateState(bad); assert.equal(out.valid,false); assert.match(out.reason,msg);
 }
 assert.equal(Q.validateState(Q.fromMoves(S)).valid,true);
});
test('随机状态与自定义状态由真实求解器解出，与机械事件逐步一致', {timeout:30000}, async()=>{
 const custom=Q.fromMoves(S), input=[custom,Q.randomState(mulberry32(0x51a7)),Q.randomState(mulberry32(0x9be1)),Q.randomState(mulberry32(0x7f3e))];
 assert.equal(new Set(input).size,4); for(const state of input) {
   assert.equal(Q.validateState(state).valid,true);
   const solution=await Q.solve(state);
   if(state===custom) assert.ok(solution.length < Q.parseMoves(S).length,"不得直接倒放长输入");
   const run=Q.createRun({state,solution,compileMove:syntheticCompiler({pose:Y})});
   const seen=[];let before=state;
   for(let i=0;i<solution.length*4 && !run.snapshot().done;i++) {
     const {event,snapshot}=run.step(); assert.equal(snapshot.failed,false);
     if(event.type==='layer_turn_complete') {seen.push(event.worldFace);before=Q.applyMove(before,solution[seen.length-1]);}
     assert.equal(snapshot.state,before);
   }
   assert.equal(run.snapshot().state,SOLVED);
   assert.equal(run.snapshot().done,true);assert.equal(run.snapshot().solved,true);assert.equal(seen.length,solution.length);
 }
});
test('漏夹、碰撞、错误世界面、反方向、错序和跨动作不提交',()=>{
 for(const [changes,msg] of [
   [{skipSupport:true},/夹持/],
   [{turn:{gripOk:false}},/夹持/],
   [{turn:{clearanceOk:false}},/间隙/],
   [{turn:{worldFace:'U'}},/世界面/],
   [{turn:{signedQuarterTurns:1}},/方向/],
   [{turn:{seq:8}},/动作/],
   [{turn:{actionId:'copied-other-step'}},/动作/],
 ]){
    const start=Q.fromMoves('F'); const run=Q.createRun({state:start,solution:["F'"],compileMove:syntheticCompiler(changes)});
    for(let i=0;i<4&&!run.snapshot().failed;i++) run.step();
    assert.equal(run.snapshot().failed,true);assert.match(run.snapshot().reason,msg);
    assert.equal(run.snapshot().state,start);assert.equal(run.snapshot().completed,0);
 }
});
test('阻断动作保留前缀但不改变状态，已提交转层不能重放',()=>{
 const start=Q.fromMoves('F');
 const blocked=Q.createRun({state:start,solution:["F'"],compileMove:syntheticCompiler({blocked:true})});
 assert.equal(blocked.step().event.type,'approach'); blocked.step();
 assert.equal(blocked.snapshot().state,start); assert.equal(blocked.snapshot().failed,true);
 const duplicate=Q.createRun({state:start,solution:["F'"],compileMove:syntheticCompiler({repeat:true})});
 let seenDoneAtTurn;
 for(let i=0;i<5;i++) {const x=duplicate.step();if(x.event?.type==='layer_turn_complete'&&!x.snapshot.failed)seenDoneAtTurn=x.snapshot.done;}
 assert.equal(seenDoneAtTurn,false);
 assert.equal(duplicate.snapshot().failed,true);assert.equal(duplicate.snapshot().state,SOLVED);
 assert.equal(duplicate.snapshot().completed,1);
});
test('实体→世界映射右手保向，整方旋转本身不改变贴纸',()=>{
 const s=Math.SQRT1_2;
 assert.deepEqual(Q.orientationFromQuaternion([0,s,0,s]),Y);
 assert.throws(()=>Q.orientationFromQuaternion([0,0.1,0,Math.sqrt(0.99)]),/轴向/);
 const start=Q.fromMoves('F'); const run=Q.createRun({state:start,solution:["F'"],compileMove:syntheticCompiler({pose:Y})});
 run.step(); const x=run.step();
 assert.deepEqual(x.snapshot.orientation,Y);assert.equal(x.snapshot.state,start);
 assert.equal(run.step().event.worldFace,'R'); assert.equal(run.snapshot().solved,true); assert.equal(run.snapshot().done,false);
 run.step(); assert.equal(run.snapshot().done,true);
});
function mulberry32(seed){return()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};}


test('24 个正交实体端姿态往返，镜像不冒充整方旋转',()=>{
 const s=Math.SQRT1_2, x=[s,0,0,s], y=[0,s,0,s];
 const multiply=([ax,ay,az,aw],[bx,by,bz,bw])=>[aw*bx+ax*bw+ay*bz-az*by,aw*by+ay*bw+az*bx-ax*bz,aw*bz+az*bw+ax*by-ay*bx,aw*bw-ax*bx-ay*by-az*bz];
 const seen=new Set(), queue=[[0,0,0,1]];
 for(let i=0;i<queue.length;i++){
   const quat=queue[i], ori=Q.orientationFromQuaternion(quat), mark=JSON.stringify(ori);
   if(seen.has(mark))continue;
   seen.add(mark);
   assert.deepEqual(Q.orientationFromQuaternion(Q.orientationToQuaternion(ori)),ori);
   for(const axis of [x,y])queue.push(multiply(axis,quat));
 }
 assert.equal(seen.size,24);
 assert.throws(()=>Q.orientationToQuaternion({U:'U',R:'L',F:'F',D:'D',L:'R',B:'B'}),/右手/);
});
test('浏览器式 classic 脚本离线完成一次真实三阶状态求解', {timeout:30000},async()=>{
 const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
 const browser=vm.createContext({setTimeout,fetch:()=>{throw Error('不可访问网络')}});
 for(const relative of ['vendor/cube.js','vendor/solve.js','cube3.js'])
   vm.runInContext(fs.readFileSync(path.join(__dirname,relative),'utf8'),browser,{filename:relative});
 const state=Q.randomState(mulberry32(0x843d)); const moves=await browser.QuadCube3.solve(state);
 assert.equal(Q.applyMoves(state,Array.from(moves)),SOLVED);
});


test('机械声明与末帧相悖时，缺角、错轴或旋向不提交',()=>{
 const plans=[{axis:'z',side:1,degrees:80},{axis:'x',side:1,degrees:90},
   {axis:'z',side:1,degrees:-90},null];
 const state=Q.fromMoves('F');
 for(const turn of plans){
   const compileMove=req=>{
      const r=syntheticCompiler()(req);
      r.events.find(e=>e.type==='layer_turn_complete').frames=[{tMs:0,cube:{turn}}];
      return r;
   };
   const run=Q.createRun({state,solution:["F'"],compileMove});
   run.step();run.step();run.step();
   const snap=run.snapshot();assert.equal(snap.failed,true);assert.equal(snap.completed,0);assert.equal(snap.state,state);
 }
});


test('实际四臂和转台适配器都执行同一组三阶真解，每步只提交一次贴纸', {timeout:30000},async()=>{
 const engines = [require('../four-arm/runtime.js').engine((_,roll)=>Object.fromEntries(Object.entries(roll).map(([a,v])=>[a+'_roll',v]))),require('../turntable/mechanism.js')];
 const state = Q.fromMoves("B U2 F R' F2 D R U F2 L' D2 B2");
 const solution = await Q.solve(state);
 for (const engine of engines){
   let context=engine.initial();
   const seen=[];
   const run=Q.createRun({state,solution,compileMove:req=>{
      const result=engine.compileMove(context,req);
      assert.ok(result.ok,result.reason??result.error);
      context=result.context;
      return result;
   }});
   for(let n=0;n<1800&&!run.snapshot().done;n++){
     const before=run.snapshot();const {event,snapshot}=run.step();
     assert.equal(snapshot.failed,false,snapshot.reason||event?.type);
     if(snapshot.completed!==before.completed){
       assert.equal(event.type,'layer_turn_complete');
       assert.equal(snapshot.completed,before.completed+1);
       assert.equal(snapshot.state,Q.applyMove(before.state,solution[before.completed]));
     }else assert.equal(snapshot.state,before.state,event?.type);
     seen.push(event?.type);
   }
   assert.equal(run.snapshot().done,true);
   assert.equal(run.snapshot().state,SOLVED);
   assert.equal(seen.filter(e=>e==='layer_turn_complete').length,solution.length);
   assert.equal(seen.at(-1),'home');
 }
});
test('实际转台的短转、丢夹、干涉不提交，最多播放已经允许的动作前缀',()=>{
 const engine=require('../turntable/mechanism.js'), state=Q.fromMoves("F'");
 for(const fault of ['incomplete','grip','collision']){
   const run=Q.createRun({state,solution:['F'],compileMove:req=>engine.compileMove(engine.initial(),{...req,fault})});
   for(let i=0;i<100&&!run.snapshot().done;i++)run.step();
   assert.equal(run.snapshot().failed,true,fault);
   assert.equal(run.snapshot().completed,0,fault);
   assert.equal(run.snapshot().state,state,fault);
 }
});


test('驱动关节缺证、短转、反向、出序或换错关节时，贴纸不提交',()=>{
 const start=Q.fromMoves("F'");
 const pathCorrect=[{tMs:0,pose:{head:0}},{tMs:50,pose:{head:45}},{tMs:100,pose:{head:90}}];
 const proof={id:'head',worldFace:'F',degreesPerQuarter:90};
 const cases=[
   [pathCorrect,null],
   [pathCorrect,{...proof,id:'other'}],
   [pathCorrect,{...proof,worldFace:'U'}],
   [pathCorrect.map((f,i)=>({...f,pose:{head:i*40}})),proof],
   [pathCorrect.map((f,i)=>({...f,pose:{head:-i*45}})),proof],
   [pathCorrect.map((f,i)=>({...f,tMs:[0,110,100][i]})),proof],
   [[...pathCorrect.slice(0,1),{tMs:20,pose:{head:-15}},...pathCorrect.slice(1)],proof],
 ];
 for(const [frames,driveJoint] of cases){
    const run=Q.createRun({state:start,solution:['F'],compileMove:req=>{
      const r=syntheticCompiler()(req), last=r.events.find(e=>e.type==='layer_turn_complete');
      last.frames=frames.map((f,i)=>({...f,cube:{turn:{axis:'z',side:1,degrees:i===frames.length-1?-90:0}}}));
      last.driveJoint=driveJoint;
      return r;
    }});
    for(let i=0;i<4&&!run.snapshot().done;i++) run.step();
    assert.equal(run.snapshot().failed,true);
    assert.match(run.snapshot().reason,/关节/);
    assert.equal(run.snapshot().state,start);assert.equal(run.snapshot().completed,0);
 }
});
