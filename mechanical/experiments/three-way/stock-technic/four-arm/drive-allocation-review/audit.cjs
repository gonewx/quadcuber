'use strict';
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {readFileSync}=require('node:fs');
const {spawnSync}=require('node:child_process');
const path=require('node:path');
const base='mechanical/experiments/three-way/';
const fixtures=base+'stock-technic/turntable/offline-trace/evidence/';
const repo=path.resolve(process.argv[2]||path.join(__dirname,'../../../../../..'));
const h=s=>createHash('sha256').update(s).digest('hex');
const hashes={
 [base+'core/cube3.js']:'9d90915f3bf67b3b73110c589447ad88a79f11657b4234d8952a686c585ffbc4',
 [base+'core/vendor/cube.js']:'450a53a9acf5033fde7ca23be8fd08ac37d30f04c58aac63f053a1c05a7f5802',
 [base+'core/vendor/solve.js']:'faa0ccffca78f80a5fe7a197a9676af02d79d8ddece9cf3506154fea616fc445',
 [base+'four-arm/runtime.js']:'1838cafc3331f48a4ca154876544dac205473be2e1bbce0297cb7273f7b41730',
 [fixtures+'legal-a.facelets']:'adab19aecbab63a773e2027d06d0c23be2c297fb708be6b4170d931799c22a89',
 [fixtures+'legal-b.facelets']:'99b4b88c1abca1704cb602f9bd81f0b626d4e33619a244743b49ca390005b945',
 'quadcuber/__init__.py':'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
 'quadcuber/cube.py':'d576f0811d71b3939ddfea599f566eb21a9b02a09493fa9c4a5d973363ba09e4',
 'quadcuber/machine.py':'e1ee2842be7a8424df0103589b6ca803e822370c9d284fa63966ddfdf7278dd6',
 'quadcuber/planner.py':'b9d4c6b0ec3d2e0da96dfaf906784117cb6b1be6244d814771bbe6e5889f7406',
 'quadcuber/simulate.py':'817251a8a4cfeead02ed008ff589b70b76376d539ccdd6ca618bb4b1e7e6bb06',
};
const read=f=>readFileSync(path.join(repo,f));
for(const [f,sha] of Object.entries(hashes))assert.equal(h(read(f)),sha,f);
const Q=require(path.join(repo,base,'core/cube3.js'));
const R=require(path.join(repo,base,'four-arm/runtime.js'));
const engine=R.engine((drop,roll)=>({drop,...roll}));
const ARMS=['R','L','F','B'];
const pairs=ARMS.flatMap((a,i)=>ARMS.slice(i+1).map(b=>[a,b]));
const label=a=>a.slice().sort().join('');
const clone=x=>JSON.parse(JSON.stringify(x));
function jaw(s,a,closed){
 const c=clone(s);
 c.arms[a].closed=closed;
 return c;
}
function run(moves){
 const p=engine.plan(moves);
 assert.ok(p.ok,p.error);
 const runSteps=p.trail.flatMap(q=>q.steps);
 const tail=engine.unload(p.context).steps;
 const stages=[...runSteps,...tail];
 const s={stages:stages.length,turnsByArm:{R:0,L:0,F:0,B:0},
   turnAnchors:{LR:0,BF:0},wholeFlips:{LR:0,BF:0},pairedEmpty:{LR:0,BF:0},
   pairedEmptyInLoadUnload:0,pairedEmptyAfterFlip:0,singleEmpty:0,simultaneousLayerTurns:0,
   maximumConcurrentRotation:0,requiredAnchorLossRejected:0,extraOppositeOpenStillAccepted:0,
   splitFlipCandidatesRejected:0,flipSignedDelta:{},sharedPairs:{}};
 for(const [stepIndex,x] of stages.entries()){
  const movers=ARMS.filter(a=>x.before.arms[a].roll!==x.after.arms[a].roll);
  if(movers.length>1)assert.ok(movers.every(a=>R.AXIS[a]===R.AXIS[movers[0]]));
  s.maximumConcurrentRotation=Math.max(s.maximumConcurrentRotation,movers.length);
  if(x.type==='whole-flip'){
   assert.equal(movers.length,2);
   const k=label(movers);
   s.wholeFlips[k]++;
   const deltas=Object.fromEntries(movers.map(a=>[a,x.after.arms[a].roll-x.before.arms[a].roll]));
   assert.ok(Math.abs(deltas[movers[0]])===90&&deltas[movers[0]]===-deltas[movers[1]]);
   if(s.flipSignedDelta[k])assert.deepEqual(s.flipSignedDelta[k],deltas);
   s.flipSignedDelta[k]=deltas;
   for(const a of movers){
    assert.throws(()=>R.advance(x.before,{type:'turn-layer',arm:a,q:1,seq:x.before.seq,
      move:Object.keys(x.before.faceMap).find(f=>x.before.faceMap[f]===R.WORLD_FOR_ARM[a])}),/反扭矩/);
    assert.throws(()=>R.advance(x.before,{type:'empty-roll',end:{[a]:90}}),/开爪/);
    assert.throws(()=>R.advance(x.before,{type:'grip',arms:[a],closed:false}),/承重/);
    s.splitFlipCandidatesRejected+=3;
   }
   s.sharedPairs[k]??={stage:stepIndex+1,moverPair:k,blockedBy:'requires_both_outputs_to_rotate_together'};
  }
  if(x.type==='empty-roll'){
   if(movers.length===2){
    s.pairedEmpty[label(movers)]++;
    if(movers.every(a=>Math.abs(x.before.arms[a].roll)===90&&x.after.arms[a].roll===0)
      && x.before.arms[movers[0]].roll===-x.before.arms[movers[1]].roll)
      s.pairedEmptyAfterFlip++;
    else s.pairedEmptyInLoadUnload++;
   }else if(movers.length===1)s.singleEmpty++;
  }
  if(x.type==='turn-layer'){
   assert.equal(movers.length,1);
   const a=movers[0],anchor=x.evidence.grip.anchor;
   s.turnsByArm[a]++;s.turnAnchors[label(anchor)]++;
   const extra=ARMS.find(b=>b!==a&&R.AXIS[b]===R.AXIS[a]);
   assert.ok(x.before.arms[extra].closed);
   R.advance(jaw(x.before,extra,false),x.command);
   s.extraOppositeOpenStillAccepted++;
   for(const b of anchor){
    assert.throws(()=>R.advance(jaw(x.before,b,false),x.command),/反扭矩/);
    s.requiredAnchorLossRejected++;
    s.sharedPairs[label([a,b])]??={stage:stepIndex+1,drive:a,stationaryAnchor:b,
      blockedBy:'same_motor_cannot_drive_and_secure_detached_anchor'};
   }
  }
 }
 assert.equal(Object.keys(s.sharedPairs).length,pairs.length,'all six fixed 2+1 shared-pair choices witnessed');
 assert.equal(Object.values(s.turnsByArm).reduce((a,b)=>a+b,0),moves.length);
 assert.equal(s.maximumConcurrentRotation,2);
 return s;
}
(async()=>{
 const cases={}, solutions={};
 for(const id of ['legal-a','legal-b']){
  const state=read(fixtures+id+'.facelets').toString('ascii').trim();
  const solution=await Q.solve(state);
  assert.equal(Q.applyMoves(state,solution),Q.SOLVED);
  solutions[id]=solution;
  cases[id]={layerCommands:solution.length,faceletsSha256:h(state),jsRuntime:run(solution)};
 }
 const proc=spawnSync('python3',['-I','-B',path.join(__dirname,'planner-contrast.py'),repo],
   {input:JSON.stringify(solutions),encoding:'utf8',timeout:45000});
 if(proc.error)throw proc.error;
 assert.equal(proc.status,0,proc.stderr);
 const plannerContrast=JSON.parse(proc.stdout);
 const report={schema:'quadcuber.four-arm-three-motor-readonly-review/v1',
   sourceReference:'9b1bc6115f4940d5227bad8dd282f9b5c32c9e27',inputSha256:hashes,
   cases,plannerContrast,decision:'HOLD_ORIGINAL_THREE_MOTOR_TIME_SHARE_UNPROVEN',
   globalActuatorLowerBoundProved:false,physicalAcceptance:false,hardwareCommandsIssued:0};
 console.log(JSON.stringify(report,null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
