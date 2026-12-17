'use strict';
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), a=require('node:assert/strict'), crypto0=require('node:crypto');
const [baseFile,patchedFile,indexFile,harnessFile,variant='valid']=process.argv.slice(2);
const before=fs.readFileSync(baseFile,'utf8'),built=fs.readFileSync(patchedFile,'utf8');
const hash=s=>crypto0.createHash('sha256').update(s).digest('hex');
const get=(h,id)=>h.match(new RegExp('<script id="'+id+'"[^>]*>([\\s\\S]*?)</script>'))[1];
const old=JSON.parse(get(before,'payload')), good=JSON.parse(get(built,'payload'));
a.equal(hash(before),'542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c');
a.deepEqual(good.reviewEntries,old.reviewEntries);a.deepEqual(good.families,old.families);a.deepEqual(good.shaftFault,old.shaftFault);
a.deepEqual(good.nativeGeometry,old.nativeGeometry);a.deepEqual(good.mpdBlocks.slice(0,-1),old.mpdBlocks);
a.equal(get(before,'pose-review-gate'),get(built,'pose-review-gate'));
const p=good.holdLoss.sample,k=p.id;
const work=structuredClone(good);
if(variant==='wrong-root') work.holdLoss.sample.root='outboard50-yf40p25-reject-native-pin-collision.ldr';
if(variant==='bad-asset') work.nativeGeometry[0][1]=work.nativeGeometry[0][1].replace(/./,'X');
if(variant==='bad-block') work.mpdBlocks[p.parts[0]]=old.mpdBlocks[2];
if(variant==='bad-index') work.holdLoss.sample.indexed.groups[0][2][0][10]+=1.25;
const testOnlyHTML=built.replace(get(built,'payload'), JSON.stringify(work).replaceAll('<','\\u003c'));
const harness=fs.readFileSync(harnessFile,'utf8');
a.equal(hash(harness),'370db08cd7252fac8ed7a8aa9f5f383af0421cb8bf639421379f1a6f6f988027');
const stop=harness.indexOf('\n(async()=>{');a.ok(stop>0);
const source=harness.slice(0,stop).replace("fs.readFileSync(process.argv[2],'utf8')","testOnlyHTML")
  .replace("fs.readFileSync(process.argv[3],'utf8')","fs.readFileSync(indexFile,'utf8')");
const test=String.raw`
(async()=>{
 if(variant!=='no-digest')Object.assign(context,{crypto:crypto0.webcrypto,TextEncoder});
 vm.runInContext(source.slice(start),context,{filename:'actual-local-opt-in-patch.js'});
 const button=elem('inspect-hold-loss'), exit=elem('exit-hold-loss');
 assert.equal(button.disabled,true);
 button.click(true);assert.equal(elem('view').dataset.sample,undefined);
 select('yf32');await inspect('yf32');button.click(true);
 assert.equal(elem('view').dataset.sample,'yf32');
 const hold=fullId('yf34');
 select('yf34');await inspect('yf34');
 const v=elem('view');let still=JSON.stringify(v.dataset);
 elem('next').click(true);traceUnchanged(still);
 elem('sample').change(p.id,true);traceUnchanged(still);
 // Try the only opening on +34 and ensure bad data cannot change it even if the disabled control is forced.
 for(let j=0;variant==='valid' && button.disabled&&j<100;j++)await delay(10);
 if(variant!=='valid'){
  await delay(30);assert.equal(button.disabled,true);button.click(true);traceUnchanged(still);
  assert.notEqual(v.dataset.fault,'hold-loss-latched');
 }else{
  assert.equal(button.disabled,false);
  // Pop under the already open shaft/latch must be no-op even when forced.
  elem('inspect-shaft-fault').click();button.click(true);
  assert.equal(v.dataset.sample,'ax0');elem('exit-shaft-fault').click();await inspect('yf34');
  elem('inspect-fault').click();await inspect('yf40p25');button.click(true);
  assert.equal(v.dataset.sample,'yf40p25');elem('acknowledge-fault').click();await inspect('yf34');
  button.click();assert.equal(v.dataset.sample,p.id);
  for(let j=0;j<100;j++){
   if(v.dataset.ready==='true'&&v.dataset.root===p.root&&v.dataset.poseSha256===p.poseSha256&&v.dataset.drawnTriangles==='86016')break;
   if(j===99)assert.fail(JSON.stringify(v.dataset));await delay(10);
  }
  const tie=seq=>seq.map(p=>p.join('/')).sort();
  const rows=p.placementBlock.split('\n').filter(x=>x.startsWith('1 ')).map(x=>x.split(' ').slice(2,5).map(Number));
  assert.deepEqual(tie(rows),tie(snapshot.positions));
  assert.equal(snapshot.positions.length,50);
  assert.match(elem('status-badge').textContent,/HOLD/);
  still=JSON.stringify(v.dataset);
  for(const id of ['prev','next','inspect-fault','inspect-shaft-fault','shaft-next','acknowledge-fault','inspect-hold-loss'])elem(id).click(true);
  elem('sample').change('yf0',true);traceUnchanged(still);
  assert.equal(elem('download').disabled,true);
  download=null;elem('download').click(true);assert.equal(download,null);
  exit.click();await inspect('yf34');
  assert.equal(v.dataset.fault,'clear');
  // Immediate exit while async drawing cannot late-install a red frame.
  button.click();exit.click();await inspect('yf34');await delay(30);
  assert.equal(v.dataset.sample,'yf34');assert.equal(v.dataset.root,hold.root);
 }
 assert.equal(networkAttempts,0);
 console.log(JSON.stringify({variant,normalGateSourceUnchanged:true,normalAndExistingShaftPayloadsUnchanged:true,
  holdOnlyExplicitAndHashBound:variant==='valid',invalidNeverAdmitted:variant!=='valid',browserOrHardwareVerified:false,networkAttempts}));
})().catch(e=>{console.error(e);process.exitCode=1;});
`;
vm.runInThisContext('(function(require,testOnlyHTML,indexFile,variant,p,crypto0){'+source+'\n'+test+'\n})',
 {filename:'actual-outboard-hold-loss-patch-test.cjs'})(require,testOnlyHTML,indexFile,variant,p,crypto0);
