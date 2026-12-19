'use strict';
// Frozen offline source replay, not a recorder, driver, calibration, or release.
// Run with Node.js 20+ from this repository, or pass a local checkout as argv[2].
// The original commit and its dependency blobs must already exist locally.
const {execFileSync} = require('node:child_process');
const A = require('node:assert/strict');
const path = require('node:path').posix;
const {createHash} = require('node:crypto');
const revision = '5a8ff1d9105ad455d52b531b47dac928615194ac';
const base = 'mechanical/experiments/three-way/';
const repo = process.argv[2] || '.';
const gitEnv = {
  ...process.env,
  GIT_ALLOW_PROTOCOL: '',
  GIT_NO_LAZY_FETCH: '1',
  GIT_OPTIONAL_LOCKS: '0',
  GIT_NO_REPLACE_OBJECTS: '1',
  GIT_TERMINAL_PROMPT: '0',
};
const witness = base + 'stock-technic/turntable/physical-witness/';
const manifest = [
  [witness + 'test-physical-witness.cjs', 'dbca290bb489567fa1c805b5c7d116a537740857'],
  [witness + 'turntable-physical-witness.cjs', '8ed6eb34784642d5e9bd1fc8542ca01b8989722f'],
  [base + 'core/cube3.js', '61ae4be4fa911e753d1843d88f2f06c0fa38af99'],
  [base + 'core/vendor/cube.js', '01d706be7d7a91313d3490f21636e958d0098652'],
  [base + 'core/vendor/solve.js', 'd263e3aa2989b6798ac5b208351e3263b9c8527c'],
];

const files = manifest.map(([filename, sha]) => ({filename, sha,
  bytes: execFileSync('git', ['-C', repo, 'show', revision + ':' + filename], {env: gitEnv})}));
const lookup=new Map(files.map(f=>[f.filename,f]));
const products=new Map();
const core = base + 'core/cube3.js';
const dir = base + 'stock-technic/turntable/physical-witness/';
for(const f of files){
 const hex = createHash('sha1').update('blob ' + f.bytes.length + '\0').update(f.bytes).digest('hex');
 A.equal(hex, f.sha, f.filename);
}
function load(file){
 if(products.has(file))return products.get(file).exports;
 const src=lookup.get(file); A.ok(src,file);
 const module={exports:{}};products.set(file,module);
 const local=id=>{
  if(id.startsWith('node:'))return require(id);
  if (id === '/pinned-source/' + core) return load(core);
  if(id.startsWith('.'))return load(path.normalize(path.join(path.dirname(file),id+(path.extname(id)?'':'.js'))));
  throw Error('Unrecognized require '+id);
 };
 new Function('require','module','exports','process',src.bytes.toString('utf8')+
  (file.endsWith('test-physical-witness.cjs')?'\nmodule.exports.fixture=fixture;':''))(local,module,module.exports,{env:{QC_FROZEN:'/pinned-source'}});
 return module.exports;
}
const {fixture}=load(dir+'test-physical-witness.cjs');
const {testRecord}=load(dir+'turntable-physical-witness.cjs');
const test=require('node:test');
function inspect(record){
 const result=testRecord(record);
 A.equal(result.physicalAccept,false);
 A.equal(result.commandsIssued,0);
 return result;
}
function pair(){
 const a=fixture('D'),first=a.transition[0];
 a.transition.push(fixture("D'",first.scanAfter.facelets,1,first.scanAfter.ms+1).transition[0]);
 return a;
}
test('Same stickers at consecutive boundaries are valid with separate scan IDs and strictly later times',()=>{
 const a=pair();A.equal(a.transition[0].scanAfter.facelets,a.transition[1].scanBefore.facelets);
 A.ok(inspect(a).verified);
});
test('Reusing the first final native scan ID fails even with a fresh nominal time',()=>{
 const a=pair();a.transition[1].scanBefore.id=a.transition[0].scanAfter.id;
 A.equal(inspect(a).reason,'REAL_LEGAL_FRESH_SCANS_REQUIRED');
});
test('Reusing the first final time fails even with a fresh nominal ID',()=>{
 const a=pair();a.transition[1].scanBefore.ms=a.transition[0].scanAfter.ms;
 A.equal(inspect(a).reason,'REAL_LEGAL_FRESH_SCANS_REQUIRED');
});
test('A copied scan relabeled with both fresh strings cannot be identified from shape alone',()=>{
 const a=pair(),old=a.transition[0].scanAfter,independent=a.transition[1].scanBefore;
 a.transition[1].scanBefore={...old,id:independent.id,ms:independent.ms};
 A.deepEqual(a,pair());
 A.ok(inspect(a).verified);
});
