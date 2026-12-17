'use strict';
const A=require('node:assert/strict'), fs=require('node:fs'), P=require('node:path');
const {createHash}=require('node:crypto'),{spawnSync}=require('node:child_process');
const repo=P.resolve(process.argv[2]||P.join(__dirname,'../../../../../..'));
const base='mechanical/experiments/three-way/', ep=base+'stock-technic/turntable/offline-trace/evidence/';
const files=fs.readFileSync(P.join(__dirname,'SOURCE-SHA256SUMS'),'ascii').trim().split('\n').map(s=>s.split('  '));
A.equal(files.length,16);
for(const [h,f] of files)A.equal(createHash('sha256').update(fs.readFileSync(P.join(repo,f))).digest('hex'),h,f);
A.deepEqual(fs.readdirSync(P.join(repo,'mechanical/parts')).filter(s=>s.endsWith('.dat')).sort(),
  files.map(x=>x[1]).filter(f=>f.startsWith('mechanical/parts/')).map(f=>P.basename(f)).sort());
const Q=require(P.join(repo,base,'core/cube3.js')),R=require(P.join(repo,base,'four-arm/runtime.js'));
const e=R.engine(()=>({})), S=e.plan(['R']).trail[0].steps.find(q=>q.type==='turn-layer').before;
const pole=(s,m)=>['R','L','F'].find(a=>R.WORLD_FOR_ARM[a]===s.faceMap[m[0]]);
function transition(s,k,logs){
 const n=R.advance(s,k);A.equal(n.arms.B.roll,0);
 logs.push([k,s,n]);return n;
}
function flip(s,q,logs){
 const g=(arms,closed)=>({type:'grip',arms,closed});
 for(const k of [g(['F','B'],false),{type:'whole-flip',axis:'x',q},g(['F','B'],true),
   g(['R','L'],false),{type:'empty-roll',end:{R:0,L:0}},g(['R','L'],true)])
  s=transition(s,k,logs);
 return s;
}
function work(moves,s=S){
 const l=[],layer={R:0,L:0,F:0}; let wholeX=0;
 for(const m of moves){
  const a0=pole(s,m);
  if(!a0){
   const route=[[1],[-1],[1,1]].find(seq=>pole(seq.reduce((x,q)=>flip(x,q,[]),s),m));
   A.ok(route);for(const q of route){s=flip(s,q,l);wholeX++;}
  }
  const a=pole(s,m),q=m.endsWith('2')?2:m.endsWith("'")?-1:1;
  s=transition(s,{type:'turn-layer',move:m,arm:a,q,seq:s.seq},l);layer[a]++;
  for(const k of [{type:'grip',arms:[a],closed:false},{type:'empty-roll',end:{[a]:0}},
    {type:'grip',arms:[a],closed:true}])s=transition(s,k,l);
 }
 const movesWitnessed=l.filter(([a])=>a.type==='turn-layer').map(([a])=>a.move);
 A.deepEqual(movesWitnessed,moves);
 return {wholeX,layer,stepCount:l.length,finalB_deg:s.arms.B.roll,
  BRotations:l.filter(([,s,n])=>s.arms.B.roll!==n.arms.B.roll).length,
  nominalFBOnlyCustodySteps:l.filter(([,q])=>q.arms.F.closed&&q.arms.B.closed&&(!q.arms.R.closed||!q.arms.L.closed)).length,
  movesWitnessed};
}
(async()=>{
 const orbit=[S];
 for(let i=1;i<4;i++)orbit.push(flip(orbit.at(-1),1,[]));
 let checks=0;
 for(const s of orbit)for(const f of Q.FACES)for(const suf of ['', "'", '2']){
  work([f+suf],s);checks++;
 }
 const states=orbit.map(s=>Object.fromEntries([...Q.FACES].filter(f=>pole(s,f)).map(f=>[f,pole(s,f)])));
 const B0=R.initial();B0.arms.B.roll=0;
 A.throws(()=>R.advance(R.advance(B0,{type:'index-keys',in:true}),{type:'insert'}),/装料角/);
 const B50={...S,arms:{...S.arms,R:{closed:false,roll:50},L:{closed:false,roll:50},B:{closed:true,roll:50}}};
 A.throws(()=>R.advance(B50,{type:'tray',drop:0}),/F\/B零位/);
 const cases={};
 for(const id of ['legal-a','legal-b']){
  const s=fs.readFileSync(P.join(repo,ep+id+'.facelets')).toString('ascii').trim();
  const {movesWitnessed,...summary}=work(await Q.solve(s));
  A.equal(Q.applyMoves(s,movesWitnessed),Q.SOLVED);
  cases[id]={...summary,mathematicallySolved:true};
 }
 const g=spawnSync('python3',['-I','-B',P.join(__dirname,'B-oem-bridge.py'),repo],{encoding:'utf8',timeout:45000});
 if(g.error)throw g.error;
 A.equal(g.status,0,g.stderr);
 console.log(JSON.stringify({status:'HOLD_FIXED_B_WORK_MODEL_ONLY',workStartsAlreadyLoaded:true,
  inputOrientationOrbit:states,legalTurnChecks:checks,legacyFixedB0InsertRejects:true,
  legacyFixedB50TrayHandoffRejects:true,cases,oneNativeReversibleBridgeAttempt:JSON.parse(g.stdout),
  physicalAcceptance:false,hardwareCommandsIssued:0},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
