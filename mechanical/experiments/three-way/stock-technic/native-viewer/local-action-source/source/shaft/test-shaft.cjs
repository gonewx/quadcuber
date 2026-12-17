/* Reuse already verified renderer CPU + event harness; exercise new branch in the exact final HTML. */
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const base=path.join(__dirname,'..','qc-outboard50-gated-viewer-local','test-entry.cjs');
let prior=fs.readFileSync(base,'utf8');
prior=prior.replace("const review=payload.reviewEntries", "assert.equal(payload.shaftFault?.samples.length,5,'no exact five-station single-shaft fault branch');\nconst review=payload.reviewEntries");
prior=prior.replace("select('yf0');await inspect('yf0');",`
 elem('inspect-shaft-fault').click();
 assert.equal(elem('view').dataset.sample,'ax0');
 elem('exit-shaft-fault').click();
 assert.equal(elem('view').dataset.sample,undefined);
 assert.equal(elem('download').disabled,true);
 elem('download').click(true);
 assert.equal(download,null);
 select('yf0');await inspect('yf0');`);
prior=prior.replace("assert.ok(renders.every(row=>fullId(row.pose)?.poseSHA256===row.rawDigest));",`
 assert.ok(renders.every(row=>fullId(row.pose)?.poseSHA256===row.rawDigest));
 const sh=payload.shaftFault.samples;
 const y=[0,12.5,64.5,96.5,112];
 const yLDU=dy=>-110-dy/.4;
 assert.equal(elem('shaft-panel').hidden,true);
 const fixed=payload.families[0].variants[0].samples[0].placementBlock;
 const refs=b=>b.split('\\n').filter(x=>x.startsWith('1 '));
 const same49=refs(fixed);
 const axis=payload.shaftFault.originalPlacementIndex;
 const route=[];
 elem('inspect-shaft-fault').click();
 for(const [i,f] of sh.entries()){
   if(i)elem('shaft-next').click();
   if(i===1){
      elem('shaft-next').click(true);
      assert.equal(elem('view').dataset.sample,f.id);
   }
   const v=elem('view');
   for(let j=0;j<150;j++){
     if(v.dataset.ready==='true'&&v.dataset.root===f.root&&v.dataset.poseSha256===f.poseSha256&&v.dataset.drawnTriangles==='86016')break;
     if(j===149)assert.fail(JSON.stringify(v.dataset));await delay(10);
   }
   assert.equal(v.dataset.fault,'shaft-latched');
   assert.equal(f.offsetMM,y[i]);
   assert.equal(snapshot.positions.length,50);
   assert.equal(snapshot.colorCounts.a013b4,1);
   assert.ok(snapshot.positions.some(p=>p[0]===100&&p[1]===yLDU(y[i])&&p[2]===-40));
   assert.equal(sha(f.placementBlock),f.poseSha256);
   const block=refs(f.placementBlock);
   assert.equal(block.length,50);
   assert.deepEqual(block.map((a,j)=>j===axis?'AXLE':a),same49.map((a,j)=>j===axis?'AXLE':a));
   const a=block[axis].split(' '), b=same49[axis].split(' ');
   assert.equal(a[3],String(yLDU(y[i])));a[3]=b[3];assert.deepEqual(a,b);
   elem('download').click();
   const mpd=await download.blob.text();
   assert.equal(sha(mpd),f.exportSha256);
   assert.match(elem('status-badge').textContent,/HOLD/);
   const still=JSON.stringify(v.dataset);
   elem('sample').change('yf0',true);
   elem('next').click(true);
   elem('inspect-fault').click(true);
   assert.equal(JSON.stringify(v.dataset),still);
   route.push({pose:f.id,shaftYPositiveMM:f.offsetMM,cpuTriangles:snapshot.triangles,normalizedMpdExportSha256:sha(mpd),other49OriginalRowsIdentical:true});
 }
 assert.equal(elem('shaft-next').disabled,true);
 elem('shaft-next').click(true);
 assert.equal(elem('view').dataset.sample,sh[4].id);
 elem('exit-shaft-fault').click();
 await inspect('yf34');
 assert.equal(elem('view').dataset.fault,'clear');
 assert.equal(elem('shaft-panel').hidden,true);
 console.log(JSON.stringify({fiveRedShaftStations:route,signedOneAxleAnd49Static:true,neverAutomaticallyWentToNormal:true,explicitExitReturnedSameVersion:true,noWindowOrHardware:true},null,2));
 `);
vm.runInThisContext('(function(require,__dirname){'+prior+'\n})',{filename:'shaft-test-with-actual-html.cjs'})(require,__dirname);
