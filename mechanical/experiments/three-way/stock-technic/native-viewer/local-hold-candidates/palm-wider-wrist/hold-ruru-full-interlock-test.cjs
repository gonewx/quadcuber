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
function plan(moves,initial='Z'){let s={Q:ID,holder:initial};let macro=[];for(let m of moves){if(!/^[URFDLB](?:2|')?$/.test(m))throw Error('invalid move '+m);let r=route(s,m[0]);macro.push(...r.path,{type:'L',face:m[0],holder:r.holder,dir:m.endsWith("'")?1:-1,amount:m.endsWith('2')?180:90});s={Q:r.Q,holder:r.holder};}return {macro,final:s,initial};}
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

const assert=require('node:assert/strict');
const planCandidate=plan(['R','U',"R'","U'"]);planCandidate.initial='Z';
let Q=ID,h='Z';
for(const m of planCandidate.macro){if(m.type==='L'){assert.deepEqual(transform(Q,dirs[m.face]),dirs.U);assert.equal(m.holder,h);}else{assert.equal(m.axis,h);if(m.type==='G')Q=Q.map(v=>turn(v,h,m.dir));assert.equal(m.holder,other(h));h=m.holder;}}
assert.deepEqual({Q,holder:h},planCandidate.final);
assert.deepEqual(planCandidate.macro.filter(x=>x.type==='L').map(x=>x.dir),[-1,-1,1,1]);
const stages=expand(planCandidate);assert.ok(stages.every(x=>!x.releaseApproved));
const TEST_FIXTURE=Symbol('test only, non-production');
class DryState {
 constructor(){this.holder='Z';this.closed={X:false,Z:true};this.preload={X:false,Z:true};this.d={X:24,Z:0,Y:32};this.angle={X:0,Z:0,Y:0};this.Q=ID;}
 command(o){
 let axis=o.axis,otherAxis=axis==='X'?'Z':'X';
 switch(o.type){
 case 'release':if(!this.preload[otherAxis]||!this.closed[otherAxis]||this.d.Y!==32)throw Error('release interlock');this.closed[axis]=false;this.preload[axis]=false;this.d[axis]=24;this.holder=otherAxis;break;
 case 'close':if(this.d.Y!==32||this.closed[axis]||!this.preload[otherAxis]||this.d[axis]!==24)throw Error('close interlock');this.closed[axis]=true;this.d[axis]=0;break;
 case 'confirm':if(!this.closed[axis]||o.evidence!==TEST_FIXTURE)throw Error('preload missing');this.preload[axis]=true;break;
 case 'roll':if(this.d.Y!==32||!this.closed[axis]||!this.preload[axis]||this.closed[otherAxis]||this.d[otherAxis]!==24)throw Error('roll interlock');this.angle[axis]+=o.dir*90;this.Q=this.Q.map(v=>turn(v,axis,o.dir));break;
 case 'reset':if(this.closed[axis]||this.d[axis]!==24||!this.preload[otherAxis]||this.d.Y!==32)throw Error('reset interlock');this.angle[axis]=0;break;
 case 'cap-in':if(this.d.Y!==32||!this.preload[this.holder]||this.closed[other(this.holder)]||this.angle[this.holder]!==0||this.angle.Y%90!==0||!same(transform(this.Q,dirs[o.face]),dirs.U))throw Error('cap-in interlock');this.d.Y=0;break;
 case 'cap-turn':if(![-1,1].includes(o.dir)||![90,180].includes(o.amount)||this.d.Y!==0||!this.preload[this.holder]||this.closed[other(this.holder)]||this.angle[this.holder]!==0||!same(transform(this.Q,dirs[o.face]),dirs.U))throw Error('cap-turn interlock');this.angle.Y+=o.dir*o.amount;break;
 case 'cap-out':if(this.d.Y!==0||this.angle.Y%90!==0||!this.preload[this.holder])throw Error('cap-out interlock');this.d.Y=32;break;
 default:throw Error('unknown');
 } }
}
let d=new DryState();
assert.throws(()=>d.command({type:'release',axis:'Z'}));
d.command({type:'close',axis:'X'});
assert.throws(()=>d.command({type:'release',axis:'Z'}));
assert.throws(()=>d.command({type:'roll',axis:'Z',dir:1}));
assert.throws(()=>d.command({type:'confirm',axis:'X'}));
d=new DryState();d.command({type:'roll',axis:'Z',dir:1});
d.command({type:'close',axis:'X'});
assert.throws(()=>d.command({type:'release',axis:'Z'}));
// Synthetic proof only exercises the software state machine; is not real release authority.
d.command({type:'confirm',axis:'X',evidence:TEST_FIXTURE});
d.command({type:'release',axis:'Z'});d.command({type:'reset',axis:'Z'});
assert.throws(()=>d.command({type:'cap-in',face:'U'}));
d.command({type:'cap-in',face:'R'});assert.throws(()=>d.command({type:'roll',axis:'X',dir:1}));
assert.throws(()=>d.command({type:'cap-turn',face:'R',dir:-1,amount:45}));assert.throws(()=>d.command({type:'cap-turn',face:'R',dir:NaN,amount:90}));d.angle.Y=-45;assert.throws(()=>d.command({type:'cap-out'}));d.angle.Y=0;d.command({type:'cap-turn',face:'R',dir:-1,amount:90});d.command({type:'cap-out'});
// independent sticker positions/normals and RH quarter moves
function cross3(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
function rotFace(v,n,quarter){let out=[...v];for(let i=0;i<((quarter%4+4)%4);i++){const c=cross3(n,out),z=n.reduce((s,t,k)=>s+t*out[k],0);out=c.map((x,k)=>x+n[k]*z);}return out}
const stickers=[];for(const [face,normal] of Object.entries(dirs)){for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){let q=normal.slice(),axes=[0,1,2].filter(x=>normal[x]===0);q[axes[0]]=i;q[axes[1]]=j;stickers.push({face,pos:q,n:normal});}}
const sig=s=>s.map(x=>x.face+':'+x.pos.join(',')+'/'+x.n.join(',')).join('|');
function direct(s,face,n){let axis=dirs[face];return s.map(x=>x.pos.reduce((v,j,k)=>v+j*axis[k],0)===1?{...x,n:rotFace(x.n,axis,n),pos:rotFace(x.pos,axis,n)}:x);}
let t=stickers;for(const [f,q] of [['R',-1],['U',-1],['R',1],['U',1]])t=direct(t,f,q);assert.notEqual(sig(t),sig(stickers));for(const [f,q] of [['U',-1],['R',-1],['U',1],['R',1]])t=direct(t,f,q);assert.equal(sig(t),sig(stickers));
console.log('HOLD candidate states',stages.length,'negative interlock tests PASS; independent RURU+inverse sticker identity PASS; no release approved');

for(const start of ['X','Z']){const p=plan(['R','U',"R'","U'"],start);let st=new DryState();if(start==='X'){st.holder='X';st.closed={X:true,Z:false};st.preload={X:true,Z:false};st.d.X=0;st.d.Z=24;}for(const m of p.macro){let hold=st.holder,n=other(hold);if(m.type==='G'||m.type==='H'){if(m.type==='G')st.command({type:'roll',axis:hold,dir:m.dir});st.command({type:'close',axis:n});st.command({type:'confirm',axis:n,evidence:TEST_FIXTURE});st.command({type:'release',axis:hold});if(m.type==='G')st.command({type:'reset',axis:hold});}else{st.command({type:'cap-in',face:m.face});st.command({type:'cap-turn',face:m.face,dir:m.dir,amount:m.amount});st.command({type:'cap-out'});}}assert.deepEqual({Q:st.Q,holder:st.holder},p.final);assert.equal(st.d.Y,32);assert.equal(st.angle.Y%90,0);console.log('full candidate macro simulated through interlocks',start,p.macro.length,'TEST ONLY');}
