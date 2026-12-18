'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const test=require('node:test');
const {createHash,generateKeyPairSync,sign}=require('node:crypto');
const {reviewV1}=require('./reviewer.cjs');
const {readBaseline}=require('./baseline.cjs');
const {root,legacyPath,corePath,fixtureDir}=readBaseline({repoRoot:process.env.QC_REPO_ROOT});
const actualLegacy=require(legacyPath).audit;
const Q=require(corePath);
const fixturePath=fixtureDir;
const ids=['legal-a','legal-b'];
const expected=['d437beb6d344370f1bb5a4ec84f8c239f50483db7c3cd7c9b63a7437fbad533b',
'4afc221add18778b8cfb968332f537f0070cdae321742f1a79526633f7ab1a9a'];
const sha=s=>createHash('sha256').update(s).digest('hex');
const serialize=x=>x===null||typeof x!=='object'?JSON.stringify(x)
  :Array.isArray(x)?'['+x.map(serialize).join(',')+']'
  :'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+serialize(x[k])).join(',')+'}';
const msign=m=>m.endsWith('2')?2:m.endsWith("'")?-1:1;
const msId=x=>({id:x,rawSha256:sha(x)});
const I=Q.IDENTITY_ORIENTATION;
const Y=Q.orientationFromQuaternion([0,Math.SQRT1_2,0,Math.SQRT1_2]);
const keys=Object.fromEntries(['left','right','limit'].map(k=>[k,generateKeyPairSync('ed25519')]));
const q0=Object.fromEntries(ids.map((k,i)=>{
  const s=fs.readFileSync(path.join(fixturePath,k+'.facelets'),'ascii').trim();
  assert.equal(sha(s),expected[i]);assert(Q.validateState(s).valid);return[k,s];
}));
let plans;
test.before(async()=>{plans=await Promise.all(ids.map(k=>Q.solve(q0[k])));});
function legacy(variant='four-arm') {
  const C={variant,machineId:'TEST-ONLY-'+variant,cubeId:'TEST-CUBE',
    clock:'TEST-CLOCK',scanner:'TEST-SCANNER',commandSource:'TEST-COMMAND',motionSource:'TEST-MOTION',
    buildSha256:sha('test-build-'+variant),firmwareSha256:sha('test-fw'),calibrationSha256:sha('test-cal'),
    initialWorldFaces:I,centerColors:{U:'white',R:'red',F:'green',D:'yellow',L:'orange',B:'blue'}};
  const runs=ids.map((cs,j)=>{
    const epoch='test-epoch-'+j,runId='test-run-'+j,clock=C.clock;
    let t=1000+1000*j,s=q0[cs],world=I;
    const art=x=>msId('e'+j+'-'+x);
    const scan=(x,ms)=>({...art(x),source:'independent_scan',channel:C.scanner,epoch,clock,ms,
      facelets:s,worldFaces:world,obscured:false});
    const startMs=t, initial=scan('initial',t);
    const steps=[];
    function push(kind,cmd,p){
      const seq=steps.length,startMs=t+4,endMs=t+8,token=art('cmd-'+seq);
      steps.push({...token,seq,kind,...cmd,epoch,clock,source:C.commandSource,startMs,endMs,
        proof:{...art('proof-'+seq),...p,epoch,clock,seq,channel:C.motionSource,source:'independent_motion',
          commandId:token.id,startMs:t+1,endMs:t+10},after:scan('after-'+seq,t+12)});
      t+=12;
    }
    world=Y;push('rigid',{axis:'Y',q:1},{worldAxis:'Y',signedQuarter:1});
    for(const m of plans[j]){
      s=Q.applyMove(s,m);push('layer',{move:m},{worldFace:world[m[0]],signedQuarter:msign(m)});
    }
    const final=scan('final',t+6);
    return{id:runId,epoch,case:cs,machineId:C.machineId,cubeId:C.cubeId,buildSha256:C.buildSha256,
      firmwareSha256:C.firmwareSha256,calibrationSha256:C.calibrationSha256,initial,final,steps,
      solverInput:{facelets:initial.facelets,inputScanId:initial.id},
      coverage:{...art('coverage'),source:'independent_motion',channel:C.motionSource,clock,epoch,startMs,endMs:t+8,
        gap:false,manualContact:false,retry:false,fault:false,observedTransitions:steps.length,dispatchedTransitions:steps.length}};
  });
  return {schema:'quadcuber-e2e-observation/v0',recordClass:'bench_evidence',context:C,runs};
}
function policyFor(v0){
  return {schema:'quadcuber-mechanical-review-policy/v1',contextSha256:sha(serialize(v0.context)),
    sources:Object.fromEntries(Object.keys(keys).map(role=>[role,{sourceId:'separate-lab-'+role,
      maxTimeErrorMs:1,publicKeyPem:keys[role].publicKey.export({type:'spki',format:'pem'})}])),
    limitsByKind:{rigid:['rigid-safe-stop'],layer:['layer-safe-stop','carrier-safe-stop']}};
}
function signed(body, signer=body.role){
  return {body,signature:sign(null,Buffer.from(serialize(body)),keys[signer].privateKey).toString('base64')};
}
function build(variant){
  const v0=legacy(variant),policy=policyFor(v0);
  const contextSha256=policy.contextSha256;
  const record={schema:'quadcuber-mechanical-review/v1',base:v0,mechanical:{runs:v0.runs.map(run=>({
    runId:run.id,steps:run.steps.map((step)=> {
      const eventSha256=sha(serialize({runId:run.id,epoch:run.epoch,caseId:run.case,step}));
      const pack=(role,subject,assertion)=>signed({
        ...msId(run.id+'-'+step.seq+'-'+role+'-'+subject),
        role,subject,assertion,sourceId:policy.sources[role].sourceId,contextSha256,eventSha256,
        startMs:step.startMs-1,endMs:step.endMs+1
      });
      return {seq:step.seq,contactBySide:{
        left:pack('left','left','holding'),right:pack('right','right','holding')},
        hardLimits:policy.limitsByKind[step.kind].map(k=>pack('limit',k,'at-required-stop'))};
    })
  }))}};
  return {record,policy,expectedPolicySha256:sha(serialize(policy))};
}
function run(x){return reviewV1(x.record,{repoRoot:root,policy:x.policy,expectedPolicySha256:x.expectedPolicySha256});}
function expectHold(r,reason,complete=false){
  assert.equal(r.status,'HOLD');assert.equal(r.reason,reason);assert.equal(r.mechanicalRecordStructurallyComplete,complete);
  assert.equal(r.physicalAccept,false);assert.equal(r.commandsIssued,0);assert.equal(r.committedPhysicalFacelets,0);
}
const m=(x,i=0,k=1)=>x.record.mechanical.runs[i].steps[k];
test('valid separately signed two-run packets in all three variants can be reviewed but never qualify a physical result',()=>{
  for(const a of ['four-arm','turntable','in-hand']){
    const x=build(a);assert(actualLegacy(x.record.base).structurallyComplete);
    const r=run(x);expectHold(r,'SIGNED_EVIDENCE_CHAIN_ONLY_AWAITS_INDEPENDENT_PHYSICAL_REVIEW',true);
    assert.deepEqual(r.runs.map(y=>[y.case,y.transitions]),[['legal-a',23],['legal-b',23]]);
    assert.equal(r.mechanicalPacketsVerified,182);
  }
});
for(const [name,mutate,error] of [
 ['missing outside policy pin',x=>{delete x.expectedPolicySha256;},'INDEPENDENT_POLICY_PIN_REQUIRED'],
 ['self-published trust object with a magic pin',x=>{x.expectedPolicySha256='aa'.repeat(32);},'INDEPENDENT_POLICY_PIN_MISMATCH'],
 ['same trusted signer on two sides under two names',x=>{
   x.policy.sources.right.publicKeyPem=x.policy.sources.left.publicKeyPem;
   x.expectedPolicySha256=sha(serialize(x.policy));},'ROLE_SOURCES_NOT_INDEPENDENT'],
 ['positive hardware proof omitted',x=>{delete m(x).hardLimits;},'MISSING_REQUIRED_HARD_LIMIT'],
 ['limit for different axis relabeled correctly signed',x=>{
   const p=m(x).hardLimits[0];m(x).hardLimits[0]=signed({...p.body,subject:'other-stop'});
 },'MISSING_OR_EXTRA_LIMIT_ROLES'],
 ['missing mandatory limits entirely in otherwise signed outside policy',x=>{
   x.policy.limitsByKind.layer=[];
   x.expectedPolicySha256=sha(serialize(x.policy));
 },'MISSING_REQUIRED_HARD_LIMIT_POLICY'],
 ['old generic v0 proof cannot count as independent side raw evidence',x=>{
   const baseline=x.record.base.runs[0].steps[1].proof;
   const p=m(x).contactBySide.left;
   m(x).contactBySide.left=signed({...p.body,rawSha256:baseline.rawSha256});
 },'REPLAYED_MECHANICAL_PACKET'],
 ['wrong signed context under a legitimate role key',x=>{
   const p=m(x).contactBySide.left;
   m(x).contactBySide.left=signed({...p.body,contextSha256:sha('other machine context')});
 },'PACKET_NOT_BOUND_TO_THIS_EVENT'],
 ['false hard-limit packet even with genuine witness signature',x=>{
   const p=m(x).hardLimits[0];m(x).hardLimits[0]=signed({...p.body,assertion:'not-at-stop'});
 },'WRONG_WITNESS_ASSERTION'],
 ['only a left physical signature exists',x=>{delete m(x).contactBySide.right;},'MISSING_BILATERAL_CONTACT'],
 ['copy the entire left packet into the right slot',x=>{
   m(x).contactBySide.right=structuredClone(m(x).contactBySide.left);
 },'WRONG_ROLE_OR_SOURCE'],
 ['encode a right packet with the left key',x=>{
   m(x).contactBySide.right=signed(m(x).contactBySide.right.body,'left');
 },'INVALID_PACKET_SIGNATURE'],
 ['reuse raw side identifier/digest in a correctly signed right packet',x=>{
   const {left,right}=m(x).contactBySide;
   m(x).contactBySide.right=signed({...right.body,id:left.body.id,rawSha256:left.body.rawSha256});
 },'REPLAYED_MECHANICAL_PACKET'],
 ['reuse first-case packet in second case',x=>{
   m(x,1).contactBySide.left=structuredClone(m(x,0).contactBySide.left);
 },'PACKET_NOT_BOUND_TO_THIS_EVENT'],
 ['unmodified signature with altered capture digest',x=>{
   m(x).contactBySide.left.body.rawSha256=sha('invented-video');
 },'INVALID_PACKET_SIGNATURE'],
 ['same-clock latest rear support starts a tick too late after uncertainty',x=>{
   const p=m(x).contactBySide.left;const t=x.record.base.runs[0].steps[1].startMs;
   m(x).contactBySide.left=signed({...p.body,startMs:t});
 },'WITNESS_WINDOW_NOT_COVERING_EVENT'],
 ['signed side witness older than the whole motion proof',x=>{
   const p=m(x).contactBySide.right;const t=x.record.base.runs[0].steps[1].proof.startMs;
   m(x).contactBySide.right=signed({...p.body,startMs:t-1,endMs:t+1});
 },'WITNESS_WINDOW_NOT_COVERING_EVENT'],
 ['right packet drifts outside the admitted observed stream',x=>{
   const p=m(x).contactBySide.right;const t=x.record.base.runs[0].steps[1].proof.endMs;
   m(x).contactBySide.right=signed({...p.body,endMs:t+1});
 },'WITNESS_WINDOW_NOT_COVERING_EVENT'],
 ['duplicated old transition cannot enter the side gate',x=>{x.record.base.runs[0].steps[2].seq=1;},'ORIGINAL_V0_RECORD_REJECTED'],
 ['mechanical transition independently reordered',x=>{m(x).seq=2;},'MECHANICAL_SEQUENCE_MISMATCH'],
 ['extra live-release flag is rejected as a different input shape',x=>{x.record.actuate=true;},'INVALID_V1_RECORD_SHAPE']
]){
  test(name,()=>{const x=build('turntable');mutate(x);expectHold(run(x),error);});
}
