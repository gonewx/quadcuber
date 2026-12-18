'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const test=require('node:test');
const {spawnSync}=require('node:child_process');
const {readBaseline}=require('./baseline.cjs');
const {reviewV1}=require('./reviewer.cjs');
const root=process.env.QC_REPO_ROOT || path.resolve(__dirname,'../../../../..');
const raw=()=>({schema:'quadcuber-mechanical-review/v1',base:{},mechanical:{runs:[]}});
function deny(r,code,p){
  assert.equal(r.status,'HOLD');
  assert.equal(r.reason,code);
  assert.equal(r.baselinePath,p??null);
  assert.equal(r.mechanicalRecordStructurallyComplete,false);
  assert.equal(r.physicalAccept,false);
  assert.equal(r.commandsIssued,0);assert.equal(r.committedPhysicalFacelets,0);
}
const pinnedBase=path.join('mechanical','experiments','three-way');
const frozen=name=>pinnedBase+'/'+name;
function sandbox(t){
  const d=fs.mkdtempSync(path.join(os.tmpdir(),'quad-v1-baseline-test-'));
  t.after(()=>fs.rmSync(d,{force:true,recursive:true}));
  const source=readBaseline({repoRoot:root,includeTests:true});
  for(const p of source.inventory){
    const x=path.join(d,p.path);fs.mkdirSync(path.dirname(x),{recursive:true});
    fs.copyFileSync(path.join(root,p.path),x);
  }
  return {d,source};
}
test('all 12 declared blobs are present and hash-pinned without Git/network/scratch dependencies',()=>{
  const b=readBaseline({repoRoot:root,includeTests:true});
  assert.equal(b.inventory.length,12);
  assert.equal(b.sourceCommit,'9ac0a781a7f34b0bd9fe046e15f68468430b1df0');
  for(const p of b.inventory){assert.match(p.gitBlob,/^[a-f0-9]{40}$/);assert.match(p.sha256,/^[a-f0-9]{64}$/);}
});
test('in a trimmed repo resolver anchors to module, not launch cwd',t=>{
  const {d}=sandbox(t);
  const local=path.join(d,pinnedBase,'stock-technic','acceptance-mechanical-review-v1');
  fs.mkdirSync(local,{recursive:true});
  for(const f of ['baseline.cjs','baseline.json'])fs.copyFileSync(path.join(__dirname,f),path.join(local,f));
  const set=path.join(local,'baseline.cjs');
  const p=spawnSync(process.execPath,['-e','const b=require(process.argv[1]).readBaseline(); process.stdout.write(b.sourceCommit)',set],
    {cwd:os.tmpdir(),encoding:'utf8'});
  assert.equal(p.status,0,p.stderr);
  assert.equal(p.stdout,'9ac0a781a7f34b0bd9fe046e15f68468430b1df0');
});
test('missing v0 produces a scoped unambiguous HOLD, not a fallback',t=>{
  const {d}=sandbox(t),p=frozen('stock-technic/acceptance-log-review/acceptance-log-review.cjs');
  fs.unlinkSync(path.join(d,p));
  deny(reviewV1(raw(),{repoRoot:d}),'BASELINE_FILE_MISSING',p);
});
test('wrong file bytes in same repo produce HOLD naming the dependency',t=>{
  const {d}=sandbox(t),p=frozen('core/vendor/solve.js');
  fs.appendFileSync(path.join(d,p),'\n// fixture drift\n');
  deny(reviewV1(raw(),{repoRoot:d}),'BASELINE_DIGEST_MISMATCH',p);
});
test('missing legal B fixture is a baseline HOLD, not an accepted single case',t=>{
  const {d}=sandbox(t),p=frozen('stock-technic/turntable/offline-trace/evidence/legal-b.facelets');
  fs.unlinkSync(path.join(d,p));
  deny(reviewV1(raw(),{repoRoot:d}),'BASELINE_FILE_MISSING',p);
});
test('a changed or unpinned declaration cannot ask for another old reviewer path',t=>{
  const d=fs.mkdtempSync(path.join(os.tmpdir(),'quad-v1-declaration-test-'));
  t.after(()=>fs.rmSync(d,{force:true,recursive:true}));
  const p=path.join(d,'baseline.cjs');
  fs.copyFileSync(path.join(__dirname,'baseline.cjs'),p);
  fs.writeFileSync(path.join(d,'baseline.json'),'{"files":[]}\n');
  const mod=require(p);
  assert.throws(()=>mod.readBaseline({repoRoot:root}),e=>e.code==='BASELINE_DECLARATION_MISMATCH');
});
test('a missing repo gives diagnostic HOLD without reading a guessed machine path',t=>{
  const d=fs.mkdtempSync(path.join(os.tmpdir(),'quad-v1-root-test-'));
  t.after(()=>fs.rmSync(d,{force:true,recursive:true}));
  deny(reviewV1(raw(),{repoRoot:path.join(d,'no_repo')}),'BASELINE_ROOT_UNAVAILABLE');
});
