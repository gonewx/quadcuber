'use strict';
/** HOLD planner. Mechanical edges are NOT release-approved until force, stop and
 * full-model evidence are supplied. No command to a motor is generated. */
const X=v=>[v[0],-v[2],v[1]],Z=v=>[-v[1],v[0],v[2]];
const n=v=>v.map(x=>x===0?0:x);
const turn=(v,axis,dir)=>{let r=axis==='X'?X:Z;for(let i=0;i<(dir>0?1:3);i++)v=r(v);return n(v)};
const dirs={U:[0,1,0],R:[1,0,0],F:[0,0,1],D:[0,-1,0],L:[-1,0,0],B:[0,0,-1]};
const same=(a,b)=>a.every((v,i)=>v===b[i]);
const ID=[dirs.R,dirs.U,dirs.F];
const transform=(Q,v)=>[0,1,2].map(i=>Q[0][i]*v[0]+Q[1][i]*v[1]+Q[2][i]*v[2]);
const other=h=>h==='X'?'Z':'X';
const key=(s)=>JSON.stringify([s.Q,s.holder]);
function neighbors(s){
return [{Q:s.Q,holder:other(s.holder),op:'H',axis:s.holder,dir:0},
...[-1,1].map(dir=>({Q:s.Q.map(v=>turn(v,s.holder,dir)),holder:other(s.holder),op:'G',axis:s.holder,dir}))];
}
function route(s,face){let q=[{...s,path:[]}],seen=new Set([key(s)]);while(q.length){let s=q.shift();if(same(transform(s.Q,dirs[face]),dirs.U))return s;for(let t of neighbors(s)){if(seen.has(key(t)))continue;seen.add(key(t));q.push({...t,path:[...s.path,{type:t.op,axis:t.axis,dir:t.dir,holder:t.holder}]})}}throw Error('unreachable');}
function plan(moves,initial='Z'){let s={Q:ID,holder:initial};let macro=[];for(let m of moves){if(!/^[URFDLB](?:2|')?$/.test(m))throw Error('invalid move '+m);let r=route(s,m[0]);macro.push(...r.path,{type:'L',face:m[0],holder:r.holder,dir:m.endsWith("'")?1:-1,amount:m.endsWith('2')?180:90});s={Q:r.Q,holder:r.holder};}return {macro,final:s};}
function expand(macro){let out=[],s={holder:macro.initial||'Z',holding:new Set([macro.initial||'Z']),X:24,Z:0,Y:32,XR:0,ZR:0};if(s.holder==='X'){s.X=0;s.Z=24}let step=(type,args)=>{out.push({type,...args,releaseApproved:false,gate:'HOLD: mechanical geometry, preload, hard stops, actual force and assembly safety are not all verified.'});};
for(const m of macro.macro){let h=s.holder,o=other(h);
if(m.type==='G'||m.type==='H'){
if(m.axis!==h||s.Y!==32||s[h]!==0||s[o]!==24||s.holding.size!==1)throw Error('invalid macro pose');
if(m.type==='G'){step('whole-roll',{axis:h,dir:m.dir,amount:90,requires:'current pair preloaded, opposite clear, Y fully retracted'});s[h+'R']=90*m.dir}
step('new-pair-close',{axis:o,from:24,to:0,requires:'old pair stays closed and still'});s[o]=0;s.holding.add(o);
step('confirm-dual-preload',{old:h,new:o,requires:'physical sensor/force proof'});step('old-pair-release',{axis:h,from:0,to:24,requires:'new pair already confirmed'});s[h]=24;s.holding.delete(h);s.holder=o;
if(m.type==='G'){step('empty-active-wrist-reset',{axis:h,from:s[h+'R'],to:0,requires:'both jaws of old pair clear; passive angle not commanded'});s[h+'R']=0}
}else if(m.type==='L'){if(m.holder!==h||s.Y!==32||s[h]!==0||s[o]!==24||s[h+'R']!==0)throw Error('layer precondition');
step('layer-cap-in',{axis:'Y',from:32,to:0,requires:'held pair safe clock phase, face at +Y, layer and cap indexed'});s.Y=0;
step('target-layer-turn',{axis:'Y',face:m.face,dir:m.dir,amount:m.amount,gearRatio:-3,requires:'target layer only, opposite 18 cubies remain held'});step('layer-cap-out',{axis:'Y',from:0,to:32,requires:'layer stopped at integer quarter angle'});s.Y=32;
}else throw Error('unknown macro');}
return out;}
const p=plan(['R','U',"R'","U'"]);p.initial='Z';const stages=expand(p);console.log(JSON.stringify({p,stages},null,2));if(stages.some(x=>x.releaseApproved))throw Error('HOLD breach');
