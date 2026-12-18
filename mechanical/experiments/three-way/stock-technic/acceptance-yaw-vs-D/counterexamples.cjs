'use strict';
// Computed counterfactuals only. Never makes or reads a real bench record.
const assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto');
const {gunzipSync}=require('node:zlib');
const {spawnSync}=require('node:child_process');
const sourceCommit='ffead0a764484d449eed4b536eb91ca47b781a4f';
const part='mechanical/experiments/three-way/';
const exp=part+'stock-technic/';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const physical=()=>({status:'HOLD',physicalAcceptance:false,commandsIssued:0,physicalFaceletsCommitted:0});
function open(root,file,expected){
 let raw;
 try{raw=fs.readFileSync(path.join(root,file));}catch{throw Error('FROZEN_FILE_MISSING: '+file);}
 if(expected&&sha(raw)!==expected)throw Error('FROZEN_FILE_CHANGED: '+file);
 return raw;
}
const contract=exp+'acceptance-prelayer-contract/contracts.cjs';
const contractResults=exp+'acceptance-prelayer-contract/FIXTURE-RESULTS.json';
const baseline=exp+'acceptance-route-debug/baseline.json';
const oracleProgram='import json,runpy,sys\na=runpy.run_path(sys.argv[1]); x=json.load(sys.stdin); print(json.dumps(a["apply"](x["before"],[x["move"]])))';
function independentStickerDelta(file,before,move) {
 const r=spawnSync('python3',['-I','-B','-c',oracleProgram,file],{encoding:'utf8',input:JSON.stringify({before,move}),timeout:10000});
 if(r.status!==0)throw Error('INDEPENDENT_ORACLE_FAILED');
 return JSON.parse(r.stdout);
}
function unequalFacelets(a,b){return [...a].filter((x,i)=>x!==b[i]).length;}
const sameMap=(a,b)=>'URFDLB'.split('').every(f=>a[f]===b[f]);
function checkPredicate(expected,counterfactual){
 // Immutable measured identity would have to be obtained independently by a real reviewer.
 // These identities are only fixture scopes, NEVER install IDs or signed records.
 if(counterfactual.originModel!==expected.model)return ['MECHANICAL_EVIDENCE_BUILD_MISMATCH'];
 const fail=[];
 if(!sameMap(counterfactual.afterOrientation,expected.beforeOrientation))fail.push('RIGID_WORLD_ORIENTATION_CHANGED_IN_LAYER');
 if(counterfactual.afterIntrinsic!==expected.afterIntrinsic)fail.push('WRONG_INTRINSIC_LAYER_DELTA');
 return fail;
}
async function run(repo=path.resolve(__dirname,'../../../../..')){
 open(repo,contract,'4805d3d5deb1b3b22a8d3d8eeb98a97d5df9fe5bffc23a41fb57e59ea7758521');
 const frozen=JSON.parse(open(repo,contractResults,'cd8b58ebef05d37dde59d87285a94171fdd93fb6b99ceba340c226d7436ecf12'));
 const upstream=await require(path.resolve(repo,contract)).run(repo);
 assert.deepEqual(upstream,frozen,'first-gate report is not byte-equivalent in meaning');
 const pins=JSON.parse(open(repo,baseline,'07faa392edc3b3013692f7a621098f2a81a79915d7f9faac787a805db3962eb9')).files;
 const pinned=k=>open(repo,pins[k].path,pins[k].sha256);
 pinned('core');pinned('cubeVendor');pinned('solveVendor');pinned('oracle');
 const Q=require(path.resolve(repo,pins.core.path));
 const cases=[];
 for(const key of ['a','b']){
  const id='legal-'+key;
  const match=upstream.contracts.find(x=>x.caseId===id&&x.variant==='turntable');
  const gate=upstream.syntheticPositive.find(x=>x.caseId===id&&x.variant==='turntable');
  assert(match?.nominalModel==='600'&&match.nativePreview==='239');
  assert(gate?.reason==='STRUCTURE_ONLY_SYNTHETIC'&&gate.structurallyComplete&&gate.physical.status==='HOLD');
  const f=pinned(key), before=f.subarray(0,54).toString('ascii');
  assert(f.length===55&&f[54]===10&&Q.validateState(before).valid);
  const tab=JSON.parse(gunzipSync(pinned(key==='a'?'traceA':'traceB'),{maxOutputLength:25000000}));
  const move=tab.algorithm.moves[0], stage=tab.stages.find(s=>s.seq===0&&s.name==='bottom_layer_turn');
  assert(tab.input.facelets===before&&match.firstMove===move&&tab.physical.stickersCommitted===0);
  const prior=Q.orientationFromQuaternion(stage.firstPose.cube.quaternion);
  const target=move[0], deck=stage.lastPose.joints.table-stage.firstPose.joints.table;
  assert.equal(Q.logicalToWorld(target,prior),'D');
  const intrinsicExpected=Q.applyMoves(before,[move]);
  assert.equal(independentStickerDelta(path.resolve(repo,pins.oracle.path),before,move),intrinsicExpected);
  const half=deck*Math.PI/360, yaw=Q.orientationFromQuaternion([0,Math.sin(half),0,Math.cos(half)]);
  const compose=Object.fromEntries([...Q.FACES].map(f=>[f,yaw[prior[f]]]));
  assert.equal(Q.logicalToWorld(target,compose),'D');
  assert(!sameMap(prior,compose)&&intrinsicExpected!==before);
  const expected={model:'600',beforeOrientation:prior,afterIntrinsic:intrinsicExpected};
  const good={originModel:'600',afterOrientation:prior,afterIntrinsic:intrinsicExpected};
  const yawOnly={originModel:'600',deckDeltaDeg:deck,afterOrientation:compose,afterIntrinsic:before};
  const sameScope=checkPredicate(expected,good);
  assert.deepEqual(sameScope,[]);
  const yawAsLayer=checkPredicate(expected,yawOnly);
  const scopeSwap=checkPredicate({...expected,model:'239'},good);
  cases.push({caseId:id,logicalMove:move,inputFaceletSha256:sha(before),structureFirstGate:gate.reason,
   hypotheticalAllowance:'Even granting valid pre-start prerequisites and the correct cup scalar, never assert measured action.',
   expected:{targetWorldFace:'D',deckDeltaDeg:deck,orientationPreserved:true,physicalModelRequired:'same as independent installed identity'},
   witness:{sameCupDelta:yawOnly.deckDeltaDeg===deck,targetStillFacesWorldD:Q.logicalToWorld(target,compose)==='D',yawIntrinsicChanges:unequalFacelets(before,yawOnly.afterIntrinsic),
    yawOrientationFixed:sameMap(prior,compose),worldCenterDirectionChanges:[...Q.FACES].filter(f=>prior[f]!==compose[f]),
    intendedLayerIntrinsicChanges:unequalFacelets(before,intrinsicExpected),independentOracleAgrees:true},
   sourceScope:{originModel:'600',disallowedDestination:'239',traceFileSha256:pins[key==='a'?'traceA':'traceB'].sha256},
   rejections:{yawAsLayer,scopeSwap},sameScopeMathControl:'MATHEMATICALLY_CONSISTENT_ONLY',committedFacelets:0});
 }
 return {reportClass:'EXCLUSIVELY_COMPUTED_COUNTERFACTUALS_NO_PHYSICAL_DATA',sourceCommit,physical:physical(),cases};
}
module.exports={run};
if(require.main===module){
 const a=process.argv.slice(2);
 if(a.length!==0&&(a.length!==2||a[0]!=='--repo')){
  process.stderr.write('Usage: node counterexamples.cjs [--repo /checkout]\n');process.exitCode=2;
 }else run(a[1]).then(x=>process.stdout.write(JSON.stringify(x,null,2)+'\n')).catch(e=>{
  process.stderr.write(e.message+'\n');process.stdout.write(JSON.stringify({physical:physical(),error:e.message})+'\n');process.exitCode=2;
 });
}
