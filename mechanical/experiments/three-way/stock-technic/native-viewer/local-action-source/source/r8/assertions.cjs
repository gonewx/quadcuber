const proof=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const family=catalog.families[0],variant=family.variants[0],view=elem('view');
const delay=ms=>new Promise(ok=>setTimeout(ok,ms));
const ctrl=rows=>rows.split('\n0 FILE ')[0].split('\n').filter(x=>x.startsWith('1 '));
const proofs=[];
async function inspect(f){
 for(let z=0;z<150;z++){
  const d=view.dataset;
  if(d.ready==='true'&&d.root===f.root&&d.sample===f.id&&Number(d.drawnTriangles)>1000)break;
  if(z===149)assert.fail(JSON.stringify(d));await delay(15);
 }
 assert.equal(f.leaves,455);
 assert.equal(f.indexed.instances,455);
 assert.equal(f.root,'axial-core.ldr');
 assert.ok(sceneMetrics.triangles>1000);
 assert.equal(sceneMetrics.grouped.a013b4,1);
 elem('download').click();const mpd=await output.blob.text();
 assert.equal(mpd,f.parts.map(i=>catalog.mpdBlocks[i]).join(''));
 assert.ok(!/geekservo|88738/i.test(mpd));
 assert.match(elem('status-badge').textContent,/HOLD/);
 return {cpuTriangles:sceneMetrics.triangles,rows:ctrl(mpd),exportSha:hash(mpd)};
}
(async()=>{
 const offsets=[72,40,39.5,35.5,11.5,0];
 assert.equal(family.id,'r8-r-install');assert.equal(variant.samples.length,6);
 assert.equal(proof.auditSampleCount,145);
 assert.equal(proof.instanceCountPerFrame,455);
 const k=proof.rootAxisType1RowIndex;
 let initial;
 for(const [i,f] of variant.samples.entries()){
  if(i)elem('next').click();
  if(i===1){
   elem('next').click();
   assert.equal(view.dataset.sample,f.id);
   assert.match(elem('route-stop').textContent,/原生网格未载入/);
  }
  const {cpuTriangles,rows,exportSha}=await inspect(f);
  const native=proof.stationKeys[i];
  assert.equal(rows.length,455);
  assert.equal(f.rawsha,native.rawNativeMPDSHA256);assert.equal(native.distanceFromSeatPositiveY_mm,offsets[i]);
  if(i===0)initial=rows;
  assert.deepEqual(rows.filter((_,j)=>j!==k),initial.filter((_,j)=>j!==k));
  const x=rows[k].split(' '),orig=initial[k].split(' ');
  assert.equal(Number(x[3])-Number(orig[3]),(offsets[i]-72)/.4);
  x[3]=orig[3];assert.deepEqual(x,orig);assert.equal(x[14],'3706.dat');
  proofs.push({pose:f.id,nativeSHA256:f.rawsha,mpdWithOEMClosureSHA256:exportSha,remainingPositiveYmm:offsets[i],cpuTriangles,unchangedOtherParts:454});
 }
 assert.equal(elem('next').disabled,true);
 assert.match(elem('sample-note').textContent,/未装Y58/);
 elem('request-collar').click();
 assert.equal(view.dataset.sample,variant.samples[5].id);
 assert.match(elem('route-stop').textContent,/无同版 Y58/);
 assert.equal(networkAttempts,0);
 console.log(JSON.stringify({artifactSHA256:hash(text),original145Samples:true,checkedPoses:proofs,hardStopAfterSeating:true,
  containsNoHardwareActions:true,actualBrowser:false,networkAttempts},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
