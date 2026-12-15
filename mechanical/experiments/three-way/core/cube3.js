/* Standalone three-way study: fixed-center facelets, physical execution gate, two-phase solver adapter. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    const Cube = require('./vendor/cube.js');
    require('./vendor/solve.js');
    module.exports = factory(Cube);
  } else {
    root.QuadCube3 = factory(root.Cube);
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (VendorCube) {
  'use strict';
  const FACES = 'URFDLB';
  const SOLVED = [...FACES].map(f => f.repeat(9)).join('');
  const I = Object.freeze(Object.fromEntries([...FACES].map(f => [f, f])));
  const normals = {U:[0,1,0], R:[1,0,0], F:[0,0,1], D:[0,-1,0], L:[-1,0,0], B:[0,0,-1]};
  const opposite = {U:'D',D:'U',R:'L',L:'R',F:'B',B:'F'};
  const corners = ['U9 R1 F3','U7 F1 L3','U1 L1 B3','U3 B1 R3','D3 F9 R7','D1 L9 F7','D7 B9 L7','D9 R9 B7'];
  const edges = ['U6 R2','U8 F2','U4 L2','U2 B2','D6 R8','D2 F8','D4 L8','D8 B8','F6 R4','F4 L6','B6 L4','B4 R6'];
  const index = s => FACES.indexOf(s[0])*9+Number(s[1])-1;
  const layout = names => names.map(n => n.split(' ').map(index));
  const cornerSlots = layout(corners), edgeSlots = layout(edges);
  const faceColor = rows => rows.map(row => row.map(i=>SOLVED[i]).join(''));
  const cornerColors=faceColor(cornerSlots), edgeColors=faceColor(edgeSlots);
  const unit = v => Math.sqrt(v.reduce((sum,x)=>sum+x*x,0));
  const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const dot = (a,b) => a.reduce((sum,x,i)=>sum+x*b[i],0);
  const vectorFace = v => [...FACES].find(f=>normals[f].every((x,i)=>Math.abs(x-v[i])<1e-6));
  const parity = a => a.reduce((p,v,i)=>p^a.slice(i+1).reduce((s,w)=>s^(v>w?1:0),0),0);
  const normalizedState = input => typeof input==='string' ? input.replace(/\s+/g,'').toUpperCase() : '';
  const possibleChars = /^[URFDLB]{54}$/;
  function validateState(input) {
    const state=normalizedState(input);
    const bad = reason => ({valid:false,reason});
    if(!possibleChars.test(state)) return bad('须按 URFDLB 输入 54 个面片字母');
    for(const f of FACES) if([...state].filter(c=>c===f).length!==9) return bad('每种颜色（U/R/F/D/L/B）必须恰好 9 格');
    for(let i=0;i<6;i++) if(state[i*9+4]!==FACES[i]) return bad('中心面片与 URFDLB 面序不符');
    function readCubies(slots, colors, name) {
      const ids=[], orientations=[];
      for(const row of slots){
        const actual=row.map(i=>state[i]).join('');
        let id=-1, rot=-1;
        for(let i=0;i<colors.length;i++){
          const color=colors[i];
          for(let r=0;r<row.length;r++){
            if([...color].every((c,j)=>actual[(j+r)%row.length]===c)){id=i;rot=r;break;}
          }
          if(id>=0)break;
        }
        if(id<0 || ids.includes(id)) return bad(name+'颜色组合不存在、镜像或重复');
        ids.push(id);orientations.push(rot);
      }
      return {valid:true,ids,orientations};
    }
    const c=readCubies(cornerSlots,cornerColors,'角块');
    if(!c.valid) return c;
    const e=readCubies(edgeSlots,edgeColors,'棱块');
    if(!e.valid) return e;
    if(c.orientations.reduce((a,v)=>a+v,0)%3) return bad('角块扭转总量非法');
    if(e.orientations.reduce((a,v)=>a+v,0)%2) return bad('棱块翻转总量非法');
    if(parity(c.ids)!==parity(e.ids)) return bad('角块与棱块排列的奇偶性不同');
    return {valid:true,state,cp:c.ids,co:c.orientations,ep:e.ids,eo:e.orientations};
  }
  function requireState(input) {
    const v=validateState(input);
    if(!v.valid) throw Error(v.reason);
    return v.state;
  }
  function parseMoves(input) {
    const moves = Array.isArray(input) ? input.slice() : typeof input==='string' ? input.trim().split(/\s+/).filter(Boolean) : null;
    if(!moves || moves.some(x=>typeof x!=='string'||!/^[URFDLB][2']?$/.test(x))) throw Error('非法转层；使用空格分隔的 U R F D L B，可带 2 或单引号');
    return moves;
  }
  const signedMove = m => m.endsWith('2')?2:m.endsWith("'")?-1:1;
  // Independent sticker geometry: local +X=R,+Y=U,+Z=F; each face is row-major
  // looking from its exterior. Positive signedMove means clockwise from outside.
  const grid = {
    U:(r,c)=>[c-1,1,r-1], R:(r,c)=>[1,1-r,1-c], F:(r,c)=>[c-1,1-r,1],
    D:(r,c)=>[c-1,-1,1-r], L:(r,c)=>[-1,1-r,c-1], B:(r,c)=>[1-c,1-r,-1],
  };
  const stickers = [...FACES].flatMap(f=>Array.from({length:9},(_,i)=>({p:grid[f](Math.floor(i/3),i%3),n:normals[f]})));
  const key = (p,n) => p.join(',')+';'+n.join(',');
  const stickerIndex = new Map(stickers.map(({p,n},i)=>[key(p,n),i]));
  function cw90(v,n) {
    const axis=dot(v,n), tangent=cross(n,v);
    return v.map((_,i)=>axis*n[i]-tangent[i]);
  }
  const permutation = Object.fromEntries([...FACES].map(f=>[f,stickers.map(({p,n},i)=>{
    const axis=normals[f];
    return dot(p,axis)===1 ? stickerIndex.get(key(cw90(p,axis),cw90(n,axis))) : i;
  })]));
  function applyMove(input, move) {
    const s=normalizedState(input);
    if(!possibleChars.test(s)) throw Error('须输入54个面片字母');
    const [m]=parseMoves([move]), p=permutation[m[0]];
    let out=s;
    for(let turn=0;turn<(signedMove(m)+4)%4;turn++){
      const f=Array(54);
      for(let i=0;i<54;i++) f[p[i]]=out[i];
      out=f.join('');
    }
    return out;
  }
  function applyMoves(state, moves) {return parseMoves(moves).reduce(applyMove,requireState(state));}
  function fromMoves(moves) {return applyMoves(SOLVED,moves);}
  function randBelow(n,rng) {const x=rng();if(typeof x!=='number'|| !(x>=0&&x<1))throw Error('随机源须返回 [0,1)');return Math.floor(x*n);}
  function randomScramble(length=25,rng=Math.random) {
    if(!Number.isInteger(length)||length<1||length>999)throw Error('打乱步数须为 1–999 整数');
    const moves=[];
    for(let i=0;i<length;i++){
      const prev=moves[i-1]?.[0];const candidates=[...FACES].filter(f=>f!==prev&&f!==opposite[prev]);
      moves.push(candidates[randBelow(candidates.length,rng)]+['','2',"'"][randBelow(3,rng)]);
    }
    return moves;
  }
  function randomState(rng=Math.random) {
    function shuffle(n) {
      const a=Array.from({length:n},(_,i)=>i);
      for(let i=n-1;i>0;i--){const j=randBelow(i+1,rng);[a[i],a[j]]=[a[j],a[i]];}
      return a;
    }
    function orientation(n,mod) {
      const a=Array.from({length:n-1},()=>randBelow(mod,rng));
      a.push((mod-a.reduce((s,x)=>s+x,0)%mod)%mod);
      return a;
    }
    const cp=shuffle(8), ep=shuffle(12);
    if(parity(cp)!==parity(ep))[ep[0],ep[1]]=[ep[1],ep[0]];
    const out=[...SOLVED];
    function place(positions, colors, perm, ori) {
      positions.forEach((row,i)=>row.forEach((_,j)=>{out[row[(j+ori[i])%row.length]]=colors[perm[i]][j];}));
    }
    place(cornerSlots,cornerColors,cp,orientation(8,3));
    place(edgeSlots,edgeColors,ep,orientation(12,2));
    return out.join('');
  }
  let warmed=false;
  async function solve(input) {
    const state=requireState(input);
    if(state===SOLVED) return [];
    if(typeof VendorCube?.initSolver!=='function') throw Error('离线求解器缺失');
    // Yield a task before one-time table generation so the viewer can display status.
    if(!warmed){
      await new Promise(resolve=>setTimeout(resolve,0));
      if(!warmed){VendorCube.initSolver();warmed=true;}
    }
    const moves=parseMoves(VendorCube.fromString(state).solve(22));
    if(applyMoves(state,moves)!==SOLVED)throw Error('两阶段求解返回未通过独立面片回放，未提交');
    return moves;
  }
  function checkedOrientation(input){
    if(!input||typeof input!=='object')throw Error('缺少实体→世界轴向映射');
    const out={};
    for(const f of FACES){if(!Object.hasOwn(normals,input[f]))throw Error('实体→世界轴向映射非法');out[f]=input[f];}
    if(new Set(Object.values(out)).size!==6||[...FACES].some(f=>out[opposite[f]]!==opposite[out[f]])
      || vectorFace(cross(normals[out.R],normals[out.U]))!==out.F) throw Error('实体→世界轴向不是右手刚体姿态');
    return out;
  }
  function orientationFromQuaternion(input) {
    if(!Array.isArray(input)||input.length!==4||!input.every(Number.isFinite))throw Error('缺少有效整方四元数');
    const len=unit(input);
    if(len<1e-8)throw Error('缺少有效整方四元数');
    const [x,y,z,w]=input.map(v=>v/len), a=[x,y,z];
    const out={};
    for(const f of FACES){
      const v=normals[f], b=cross(a,v), c=cross(a,b);
      out[f]=vectorFace(v.map((t,i)=>t+2*w*b[i]+2*c[i]));
      if(!out[f])throw Error('整方姿态未落在正交轴向');
    }
    return checkedOrientation(out);
  }
  function orientationToQuaternion(input){
    const o=checkedOrientation(input);
    const [a,d,g]=normals[o.R], [b,e,h]=normals[o.U], [c,f,i]=normals[o.F];
    const trace=a+e+i;
    let s,q;
    if(trace>0){s=Math.sqrt(1+trace)*2;q=[(h-f)/s,(c-g)/s,(d-b)/s,s/4];}
    else if(a>e&&a>i){s=Math.sqrt(1+a-e-i)*2;q=[s/4,(b+d)/s,(c+g)/s,(h-f)/s];}
    else if(e>i){s=Math.sqrt(1+e-a-i)*2;q=[(b+d)/s,s/4,(f+h)/s,(c-g)/s];}
    else{s=Math.sqrt(1+i-a-e)*2;q=[(c+g)/s,(f+h)/s,s/4,(d-b)/s];}
    return q;
  }
  function logicalToWorld(face,orientation=I){
    if(!Object.hasOwn(normals,face))throw Error('非法逻辑面');
    return checkedOrientation(orientation)[face];
  }
  function worldToLogical(face,orientation=I){
    const o=checkedOrientation(orientation), answer=[...FACES].find(f=>o[f]===face);
    if(!answer)throw Error('非法世界面');
    return answer;
  }
  function createRun({state:input,solution:inputSolution,compileMove,orientation:initialOrientation=I}) {
    let state=requireState(input), orientation=checkedOrientation(initialOrientation);
    const solution=parseMoves(inputSolution);
    if(solution.length&&!compileMove)throw Error('求解执行需真实机构动作编译器');
    let sequence=0, completed=0, active=null, failed=false, reason=null, phase='ready';
    let done=solution.length===0;
    if(done&&state!==SOLVED){failed=true;reason='非复原状态没有任何解步';phase='blocked';}
    const snapshot=()=>({state,orientation:{...orientation},completed,total:solution.length,solved:state===SOLVED,phase,done,failed,reason,
      activeMove:done?null:solution[sequence],seq:done?null:sequence});
    function stop(message,event=null){
      failed=true;reason=message;phase='blocked';done=true;
      return {event,snapshot:snapshot()};
    }
    function step(){
      if(done) return {event:null,snapshot:snapshot()};
      if(!active){
        const move=solution[sequence], actionId='turn-'+sequence;
        let program;
        try {program=compileMove(Object.freeze({seq:sequence,move,expectedMove:move,state,actionId,orientation:Object.freeze({...orientation})}));}
        catch(err){return stop('机构无法规划：'+err.message);}
        if(!Array.isArray(program?.events)||!program.events.length) return stop('机构动作没有可执行的证据事件');
        // Only this closure consumes events. Viewer cannot push a success into the stream.
        active={move,actionId,events:program.events.slice(),cursor:0,held:false,located:false,turned:false,turnFrames:null};
      }
      const token=active.events[active.cursor++], {move,actionId}=active;
      if(!token||token.seq!==sequence||token.actionId!==actionId) return stop('动作序号或 ID 不匹配');
      if(token.type==='blocked') return stop(token.reason||'机构报告阻断',token);
      if(token.clearanceOk===false) return stop('机构没有通过间隙检查');
      try {
        switch(token.type){
          case 'approach': phase='approach';break;
          case 'support_confirmed':
            if(token.gripOk!==true)return stop('未确认夹持/承托');
            active.held=true;phase='support_confirmed';break;
          case 'pose_confirmed': {
            if(token.clearanceOk!==true)return stop('整方换姿未确认间隙');
            const o=checkedOrientation(token.orientation);
            const last=token.frames?.at(-1)?.cube?.quaternion;
            if(last&&JSON.stringify(orientationFromQuaternion(last))!==JSON.stringify(o))return stop('画面整方姿态与轴向证据不符');
            orientation=o;active.located=true;phase='pose_confirmed';break;
          }
          case 'reorient_y':
          case 'turn_whole_x': {
            if(token.type==='turn_whole_x'&&!active.held)return stop('翻整方前未确认夹持');
            if(token.type==='reorient_y'&&active.held)return stop('托盘偏航前需解除侧夹');
            const q=token.frames?.at(-1)?.cube?.quaternion;
            if(!q)return stop('整方换姿缺少末帧姿态证据');
            orientation=orientationFromQuaternion(q);
            active.located=false;
            phase=token.type;
            break;
          }
          case 'lift_for_reindex':
          case 'empty_cup_home':
          case 'reseat':
            if(!active.held)return stop('换抓/托盘回位期间未确认夹持');
            active.located=false;phase=token.type;break;
          case 'recover_rocker':
            if(active.held)return stop('夹持未释放，禁止空摇臂回程');
            active.located=false;phase=token.type;break;
          case 'turn_layer':
            if(!active.held||token.gripOk!==true)return stop('转层时持方/夹持未确认');
            if(!active.located)return stop('转层前未确认实体世界面姿态');
            if(token.clearanceOk!==true)return stop('转层间隙未确认');
            if(token.worldFace!==orientation[move[0]])return stop('执行的物理世界面与所需面不符');
            active.turnFrames=token.frames;
            phase=token.type;break;
          case 'layer_turn_complete': {
            if(active.turned)return stop('同一动作不能重复提交转层');
            if(!active.held||token.gripOk!==true)return stop('转层时持方/夹持未确认');
            if(!active.located)return stop('转层前未确认实体世界面姿态');
            if(token.clearanceOk!==true)return stop('转层间隙未确认');
            if(orientation[move[0]]!==token.worldFace)return stop('完成的物理世界面与所需面不符');
            const q=token.signedQuarterTurns, expected=signedMove(move);
            if(![-2,-1,1,2].includes(q)||((q-expected)%4)!==0)return stop('未走完整格、转向或方向与所需层转不符');
            const face=worldToLogical(token.worldFace,orientation);
            const motion=token.frames?.at(-1)?.cube?.turn ? token.frames : active.turnFrames;
            const evidence=motion?.at(-1)?.cube;
            const turn=evidence?.turn, n=normals[face], axis='xyz'[n.findIndex(v=>v!==0)], side=n.find(v=>v!==0);
            if(!turn||turn.axis!==axis||turn.side!==side||!Number.isFinite(turn.degrees))
              return stop('机械末帧缺转层证据或轴、侧与世界面不符');
            const actualTurns=-side*turn.degrees/90, actualRounded=Math.round(actualTurns);
            if(![-2,-1,1,2].includes(actualRounded)||Math.abs(actualTurns-actualRounded)>1e-6||actualRounded!==q)
              return stop('机械末帧角度未达到整格或方向不一致');
            const drive=token.driveJoint;
            const hasRigPose=motion.some(f=>f.pose&&Object.keys(f.pose).length);
            if(hasRigPose||drive) {
              if(!drive||typeof drive.id!=='string'||!drive.id||drive.worldFace!==token.worldFace
                 ||!Number.isFinite(drive.degreesPerQuarter)||Math.abs(drive.degreesPerQuarter)<1e-6)
                return stop('驱动关节缺少与物理世界面对应的固定校准');
              if(motion.length<2)return stop('需要驱动关节起止动作帧');
              const expectedDelta=drive.degreesPerQuarter*actualRounded, epsilon=1e-4;
              const samples=motion.map(f=>f.pose&&Object.hasOwn(f.pose,drive.id)?f.pose[drive.id]:NaN);
              if(samples.some(a=>!Number.isFinite(a))||motion.some((f,i)=>!Number.isFinite(f.tMs)||(i>0&&f.tMs<=motion[i-1].tMs)))
                return stop('驱动关节帧缺失或时间顺序不正确');
              if(Math.abs(samples.at(-1)-samples[0]-expectedDelta)>epsilon)
                return stop('驱动关节起止角度未达到正确的整层命令');
              if(samples.some((a,i)=>i>0&&(a-samples[i-1])*Math.sign(expectedDelta)<-epsilon))
                return stop('驱动关节中途运动与命令方向相反');
            }
            if(evidence.quaternion&&JSON.stringify(orientationFromQuaternion(evidence.quaternion))!==JSON.stringify(orientation))
              return stop('转层末帧不能改变整方姿态');
            const logical=face+(Math.abs(actualRounded)===2?'2':actualRounded<0?"'":'');
            state=applyMove(state,logical);active.turned=true;completed++;phase='layer_turn_complete';break;
          }
          case 'release': active.held=false;active.located=false;phase='release';break;
          case 'home': phase='home';break;
          default: return stop('未识别的机构事件：'+token.type);
        }
      } catch(err){return stop(err.message);}
      if(active.cursor===active.events.length){
        if(!active.turned)return stop('机构动作结束但没有到位的完整转层证据',token);
        active=null;sequence++;
        if(sequence===solution.length){
          if(state!==SOLVED)return stop('动作结束但当前 54 格尚未复原',token);
          done=true;phase='finished';
        }
      }
      return {event:token,snapshot:snapshot()};
    }
    return Object.freeze({step,snapshot});
  }
  return Object.freeze({FACES,SOLVED,IDENTITY_ORIENTATION:I,parseMoves,applyMove,applyMoves,fromMoves,validateState,randomScramble,randomState,
    solve,orientationFromQuaternion,orientationToQuaternion,logicalToWorld,worldToLogical,createRun});
});
