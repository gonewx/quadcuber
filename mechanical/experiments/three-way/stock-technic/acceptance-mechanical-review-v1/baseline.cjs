'use strict';
// All paths are relative to an approved, unchanged repository tree. No fetch.
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const DECLARATION_SHA='e204fd9623c482ec59e76bb6d3bdbc048ac06a3a6145f5f45fb53db6bed66928';
const PREFIX='mechanical/experiments/three-way/';
const legacyEntry=PREFIX+'stock-technic/acceptance-log-review/acceptance-log-review.cjs';
const cubeCore=PREFIX+'core/cube3.js';
const fixtureDir=PREFIX+'stock-technic/turntable/offline-trace/evidence';
function failure(code,rel=null){
  const e=new Error(code);
  e.code=code;e.baselineFailure=true;e.baselinePath=rel;
  throw e;
}
function readBaseline({repoRoot=path.resolve(__dirname,'../../../../..'),includeTests=false}={}){
  let root;
  try{root=fs.realpathSync(repoRoot);if(!fs.statSync(root).isDirectory())failure('BASELINE_ROOT_UNAVAILABLE');}
  catch{failure('BASELINE_ROOT_UNAVAILABLE');}
  let raw,manifest;
  try{raw=fs.readFileSync(path.join(__dirname,'baseline.json'));}catch{failure('BASELINE_DECLARATION_MISSING','baseline.json');}
  if(crypto.createHash('sha256').update(raw).digest('hex')!==DECLARATION_SHA)
    failure('BASELINE_DECLARATION_MISMATCH','baseline.json');
  try{manifest=JSON.parse(raw);}catch{failure('BASELINE_DECLARATION_MISMATCH','baseline.json');}
  const inventory=manifest.files;
  if(manifest.schema!=='quadcuber-read-only-baseline/v1'||manifest.repository!=='gonewx/quadcuber'||!Array.isArray(inventory))
    failure('BASELINE_DECLARATION_MISMATCH','baseline.json');
  for(const row of inventory){
    if(!includeTests&&row.requiredFor!=='runtime')continue;
    const rel=row.path;
    let p,body;
    try{p=fs.realpathSync(path.join(root,rel));}
    catch(e){failure(e.code==='ENOENT'?'BASELINE_FILE_MISSING':'BASELINE_FILE_UNREADABLE',rel);}
    const within=path.relative(root,p);
    if(within.startsWith('..'+path.sep)||within==='..'||path.isAbsolute(within))
      failure('BASELINE_FILE_OUTSIDE_REPO',rel);
    try{body=fs.readFileSync(p);}
    catch{failure('BASELINE_FILE_UNREADABLE',rel);}
    if(crypto.createHash('sha256').update(body).digest('hex')!==row.sha256)failure('BASELINE_DIGEST_MISMATCH',rel);
  }
  return {root,inventory,sourceCommit:manifest.baseline_commit,
    legacyPath:path.join(root,legacyEntry),corePath:path.join(root,cubeCore),fixtureDir:path.join(root,fixtureDir)};
}
module.exports={readBaseline};
if(require.main===module){
  try{
    const b=readBaseline({repoRoot:process.argv[2],includeTests:true});
    process.stdout.write(JSON.stringify({status:'BASELINE_PIN_VERIFIED_DIGITAL_ONLY',sourceCommit:b.sourceCommit,count:b.inventory.length})+'\n');
  }catch(e){
    process.stderr.write(JSON.stringify({status:'HOLD',reason:e.code,baselinePath:e.baselinePath})+'\n');
    process.exitCode=2;
  }
}
