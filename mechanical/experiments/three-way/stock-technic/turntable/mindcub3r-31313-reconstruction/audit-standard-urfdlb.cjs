#!/usr/bin/env node
/* Standalone orientation-only audit. No motor commands, no physical clearance/hold claims.
   Run: node audit-standard-urfdlb.cjs
   Uses legacy JSON only for regression audit; new permutations derive from world vectors.
   610 fixed shelf model: cube support datum Z=-69, cube above datum in -Z;
   front is defined +X (must be physically labeled on build), right -Y.
   F+ matches the existing R_y(+90) carrier replay.
   Y+ denotes R_z(-90), NOT a verified motor/encoder sign. */
const fs=require('node:fs');
const path=require('node:path');
const std='URFDLB';
const legacySlots='UDFRBL';
const vec={U:[0,0,-1],R:[0,-1,0],F:[1,0,0],D:[0,0,1],L:[0,1,0],B:[-1,0,0]};
const rotate={
  'Y+':([x,y,z])=>[y,-x,z],
  'Y-':([x,y,z])=>[-y,x,z],
  'F+':([x,y,z])=>[z,y,-x]
};
const assert=(ok,msg)=>{if(!ok)throw new Error(msg)};
const ops=Object.fromEntries(Object.entries(rotate).map(([cmd,rot])=>{
  const p=Array(6);
  for(const label of std){
    const v=rot(vec[label]);
    const dest=[...std].find(c=>vec[c].every((w,i)=>w===v[i]));
    assert(dest,'unknown face vector');
    p[std.indexOf(dest)]=std.indexOf(label);
  }
  return [cmd,p];
}));
function apply(s,p){return p.map(i=>s[i]).join('')}
assert(String(ops['Y+'])==='0,2,4,3,5,1','Y+ sign or slots');
assert(String(ops['Y-'])==='0,5,1,3,2,4','Y- sign or slots');
assert(String(ops['F+'])==='2,1,3,5,4,0','F+ sign or slots');
assert(apply(apply(std,ops['Y+']),ops['Y-'])===std,'yaw inverse');
for(const p of Object.values(ops)){
  let s=std;
  for(let i=0;i<4;i++)s=apply(s,p);
  assert(s===std,'quarter-turn cycle');
}
const opposites=[['U','D'],['R','L'],['F','B']];
for(const p of Object.values(ops)){
  for(const pair of opposites){
    let [a,b]=pair.map(c=>std[p.indexOf(std.indexOf(c))]);
    assert(opposites.some(x=>x.includes(a)&&x.includes(b)),'not rigid cube rotation');
  }
}
function bfs(start,stop=()=>false){
  const found=new Map([[start,[]]]),q=[start];
  for(let i=0;i<q.length;i++){
    const s=q[i];
    if(stop(s))return found.get(s);
    for(const [cmd,p] of Object.entries(ops)){
      const n=apply(s,p);
      if(!found.has(n)){found.set(n,[...found.get(s),cmd]);q.push(n);}
    }
  }
  return found;
}
const reachable=bfs(std);
assert(reachable.size===24,'not the 24 rigid orientations');
for(const s of reachable.keys()){
  for(const [a,b] of opposites){
    const pa=std[s.indexOf(a)],pb=std[s.indexOf(b)];
    assert(opposites.some(p=>p.includes(pa)&&p.includes(pb)),'opposites lost');
  }
}
let cases=0,maxMacros=0,maxForwardFlips=0;
for(const s of reachable.keys())for(const target of std){
  const seq=bfs(s,p=>p[std.indexOf('D')]===target);
  assert(Array.isArray(seq),'unreachable bottom '+s+' '+target);
  assert(seq.reduce((p,cmd)=>apply(p,ops[cmd]),s)[3]===target,'bad replay');
  cases++; maxMacros=Math.max(maxMacros,seq.length);
  maxForwardFlips=Math.max(maxForwardFlips,seq.filter(c=>c==='F+').length);
}
assert(cases===144&&maxMacros===3&&maxForwardFlips===2,'coverage mismatch');
const original=JSON.parse(fs.readFileSync(path.join(__dirname,'dock-q0-q90-orientation-coverage.json'),'utf8'));
assert(original.slots===std,'legacy file changed; reevaluate audit');
const asNamedFailures=original.cases.filter(c=>c.end[3]!==c.target).length;
assert(asNamedFailures===144,'legacy discrepancy changed; reevaluate audit');
// Original values are abstract labels according to the same erroneous index order.
// Translate both slots and abstract labels, not just the displayed header.
function translate(s){return [...std].map(label=>legacySlots[std.indexOf(s[legacySlots.indexOf(label)])]).join('')}
let translated=0;
for(const c of original.cases){
  assert(c.end[1]===c.target,'legacy target is not index 1');
  const s=translate(c.start),e=translate(c.end),t=legacySlots[std.indexOf(c.target)];
  assert(reachable.has(s)&&reachable.has(e),'legacy case is not a rigid orientation under corrected convention');
  assert(c.commands.reduce((v,cmd)=>apply(v,ops[cmd]),s)===e&&e[3]===t,'legacy case cannot be consistently reinterpreted');
  translated++;
}
console.log(JSON.stringify({status:'HOLD: orientation mathematics only',slots:std,world:vec,ops,states:reachable.size,cases,maxMacros,maxForwardFlips,legacyAsNamedFailures:asNamedFailures,legacyReinterpretedCases:translated,unknown:['physical front label','motor/encoder sign and gear backlash','clamp retention and load','actual mechanical F+/Y+/Y-','bottom-layer turn and complete solve']},null,2));
