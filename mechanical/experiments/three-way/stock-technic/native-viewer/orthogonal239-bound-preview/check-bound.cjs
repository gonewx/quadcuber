'use strict';
// Actual native meshes and exact original scene/step functions, run with Three CPU matrices.
// No renderer, browser, composed pixels, pointer interaction, or hardware is simulated.
const fs=require('node:fs'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const [pageFile,bridgeFile]=process.argv.slice(2);
const page=fs.readFileSync(pageFile,'utf8');
const raw=fs.readFileSync(bridgeFile);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
assert.equal(sha(raw),'b5cf453c20cf729498657ed8f330890df645c8097047bf103c6a2b3a14962a22');
const bridge=JSON.parse(raw);
const [payload,js]=[...page.matchAll(/<script(?: [^>]*)?>([\s\S]+?)<\/script>/g)].map(m=>m[1]);
assert.ok(page.includes('HOLD · 239件局部，未放行'));
assert.ok(page.includes('id="unverified-actions" disabled')&&page.includes('id="orth-next" disabled')&&page.includes('id="orth-prev" disabled'));
assert.ok(!/<script[^>]+\bsrc=/i.test(page)&&page.includes("connect-src 'none'"));
assert.ok(!/unverified-actions|A 同步|整机复原/.test(js),'blocked HTML controls must have no handler');
const data=JSON.parse(payload);
const vid=js.indexOf('const {OrbitControls}');
assert.ok(vid>0);
const vendor=js.slice(0,vid),threeCpuSHA=sha(vendor);
assert.equal(threeCpuSHA,'36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986');
const THREE=(new Function(vendor+'\nreturn THREE;'))();
assert.equal(THREE.REVISION,'170');
function exactSpan(a,b){
 assert.equal(js.split(a).length,2,'unrecognized stock renderer start');
 assert.equal(js.split(b).length,2,'unrecognized stock renderer end');
 assert.ok(js.indexOf(a)<js.indexOf(b));
 return js.slice(js.indexOf(a),js.indexOf(b));
}
const stages=bridge.separateLiftSamples.concat(bridge.openRetreatSamples.slice(1));
assert.equal(stages.length,73);
assert.deepEqual(bridge.separateLiftSamples.at(-1),bridge.openRetreatSamples[0]);
const moving=bridge.movingRootOrder, roots=Object.keys(bridge.roots);
assert.equal(roots.length,240);
assert.equal(bridge.physicalPieces,239);
assert.equal(data.credits.length,176);
assert.deepEqual(Object.keys(data.roots),roots);
const source=Object.fromEntries(roots.map(k=>[k,{part:bridge.roots[k].partId,mode:bridge.roots[k].motion,
  xyz:bridge.roots[k].xyzMm, matrix:bridge.roots[k].rotationMatrix.flat()}]));
const counts={};
for(const r of Object.values(source))counts[r.mode]=(counts[r.mode]??0)+1;
const pins=roots.filter(k=>source[k].mode==='lift');
assert.deepEqual(pins,['-1:fixed:56','-1:fixed:88','1:fixed:56','1:fixed:88']);
assert.equal(roots.filter(k=>source[k].part==='55013').length,8);
assert.ok(pins.every(k=>source[k].part==='2780'));
assert.ok(['B:fixedShell','B:movingHub'].every(k=>source[k].mode==='fixed'));
for(const k of roots){
 const r=source[k];assert.equal(data.roots[k].part,r.part);assert.deepEqual(data.roots[k].xyzMm,r.xyz);
 if(k.includes(':ZC:'))assert.equal(r.mode,'X');
 if(k.endsWith(':ORTH:stageZ'))assert.equal(r.mode,'XZ');
 if(k.includes(':ORTH:axleX:'))assert.equal(r.mode,'fixed');
 if(k.includes(':ORTH:axleZ:'))assert.equal(r.mode,'X');
}
const wantColors={x:0x197c99,xz:0xa54518,lift:0x7455bd};
assert.match(js,/color=\{x:0x197c99,xz:0xa54518,lift:0x7455bd\}/);
const cameraConfig=exactSpan(' const CAM=',' const color=');
const functions=[
 exactSpan(' const rgba=', ' function label('),
 exactSpan(' function fit(',' function resize('),
 // Extract real per-ID InstancedMesh construction, not a substituted model/mesh.
 exactSpan('  fixture=new THREE.Group();','  camera=new THREE.PerspectiveCamera('),
 exactSpan(' function apply(i){',' function create(){'),
];
const factory=new Function('THREE','data','color',[
 cameraConfig, 'const ids=new Map(),mats=new Map(),geo=new Map(),scene=new THREE.Scene();',
 'let dead=false,ready=true,busy=false,point=0,fixture,bound,cap,holds=[],draws=0;',
 'const need=(v,msg)=>{if(!v)throw Error(msg);},equal=(x,y)=>x.length===y.length&&x.every((v,i)=>v===y[i]);',
 'const label=()=>{},paint=()=>{},report={}; const hold=e=>{dead=true;holds.push(e.message);};',
 'const camera=new THREE.PerspectiveCamera(34,1120/820,.28,20000);',
 'const controls={target:new THREE.Vector3(),update(){camera.lookAt(this.target);camera.updateMatrixWorld(true);}};',
 // Draw boundary in this harness only updates real Three matrices; no WebGL claims.
 'function draw(){draws++;scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);}',
 ...functions,
 exactSpan('  for(const [k,axis] of Object.entries(data.profile)){','  prev.addEventListener('),
 'fit("iso");scene.updateMatrixWorld(true);',
 'return {ids,camera,fit,step,state:()=>({point,holds,draws,dead}),meshWorld(k,i){const child=ids.get(k).meshes[i].mesh,m=new THREE.Matrix4();child.getMatrixAt(0,m);return new THREE.Matrix4().multiplyMatrices(child.matrixWorld,m);}};'
].join('\n'));
const view=factory(THREE,data,wantColors);
const round=a=>a.map(x=>Math.abs(x)<1e-7?0:+x.toFixed(6));
const matrixAt=(v,k,i)=>{const m=v.meshWorld(k,i).elements;
 return [m[0]/.4,m[4]/.4,m[8]/.4,m[1]/.4,m[5]/.4,m[9]/.4,m[2]/.4,m[6]/.4,m[10]/.4,m[12],m[13],m[14]];};
const same=(x,y,tol=2e-5)=>x.length===y.length&&x.every((v,i)=>Math.abs(v-y[i])<=tol);
const pivotCam=()=>Array.from(view.camera.matrixWorld.elements).join(',');
const view0=pivotCam();
let slotsChecked=0, trajectoryChecks=0;
function track(i){
 const frame=data.stages[i],s=stages[i];assert.equal(view.state().point,i);
 assert.equal(frame.lift,s.manualLiftUm);assert.equal(frame.retreat,s.nominalEqualRetreatUm);
 assert.equal(frame.index,i);
 const expected=Object.fromEntries(moving.map((k,kpos)=>[k,s.movingPositionsMm[kpos]]));
 assert.deepEqual(frame.xyzMm,expected);assert.equal(pivotCam(),view0);
 for(const k of roots){
  const pos=expected[k]??source[k].xyz, shape=source[k],
        expX=shape.xyz[0]+((shape.mode==='X'||shape.mode==='XZ')?Number(k.split(':')[0])*s.nominalEqualRetreatUm/1000:0),
        expY=shape.xyz[1]+(shape.mode==='lift'?s.manualLiftUm/1000:0),
        expZ=shape.xyz[2]+(shape.mode==='XZ'?Number(k.split(':')[0])*s.nominalEqualRetreatUm/1000:0);
  assert.ok(same(pos,[expX,expY,expZ],1e-8),'wrong independent signed mode for '+k+' at '+i);
  const chosen=shape.mode==='lift'?wantColors.lift:shape.mode==='XZ'?wantColors.xz:shape.mode==='X'?wantColors.x:null;
  assert.ok(view.ids.get(k).meshes.length>0);
  view.ids.get(k).meshes.forEach((slot,j)=>{
   assert.ok(same(matrixAt(view,k,j),[...shape.matrix,...pos]),'wrong actual Three matrix '+k+' slot '+j+' stage '+i);
   if(chosen!==null)assert.equal(slot.mesh.material.color.getHex(),chosen,'wrong actual pose group highlight');
   slotsChecked++;
  });
 }
 trajectoryChecks++;
}
function noMove(v,delta,point){
 const n=v.state().draws;v.step(delta);assert.equal(v.state().point,point);assert.equal(v.state().draws,n);
}
noMove(view,-1,0);noMove(view,2,0);noMove(view,'A',0);
const outputs=[], pinRois={};
function roi(k,i){
 const actual=view.ids.get(k),cam=view.camera, pts=[];
 // Measured geometry-origin ROI in this fixed CPU camera (1120 by 820). No framebuffer.
 for(let j=0;j<actual.meshes.length;j++){
  const g=actual.meshes[j].mesh.geometry.getAttribute('position'), world=view.meshWorld(k,j);
  for(let k0=0;k0<g.count;k0++){
   const v=new THREE.Vector3().fromBufferAttribute(g,k0).applyMatrix4(world).project(cam);
   assert.ok(Number.isFinite(v.x)&&Number.isFinite(v.y)&&v.z>-1&&v.z<1,'native pin beyond CPU camera range');
   pts.push([(1+v.x)*560,(1-v.y)*410]);
  }
 }
 const xs=pts.map(v=>v[0]),ys=pts.map(v=>v[1]);
 const box=round([Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)]);
 assert.ok(box[0]>0&&box[1]>0&&box[2]<1120&&box[3]<820&&box[2]-box[0]>3&&box[3]-box[1]>3,'native pin CPU ROI missing');
 return {part:'2780',root:k,stage:i,xyzMm:round(matrixAt(view,k,0).slice(9)),nativeVerticesProjected:pts.length,mathOnlyProjectedBoundsPx:box};
}
for(let i=0;i<73;i++){
 if(i)view.step(1);
 track(i);
 const stage=data.stages[i];outputs.push({zeroBased:i,liftUm:stage.lift,retreatPerAxisUm:stage.retreat,poseSHA256:stage.nativeSignedMoveSHA256});
 if([0,32,72].includes(i))pinRois[i]=pins.map(k=>roi(k,i));
}
noMove(view,1,72);
for(let i=71;i>=0;i--){view.step(-1);track(i);}
noMove(view,-1,0);
assert.equal(view.state().holds.length,0);
for(const k of pins){
 const a=pinRois[0].find(q=>q.root===k), b=pinRois[32].find(q=>q.root===k),c=pinRois[72].find(q=>q.root===k);
 assert.ok(same([b.xyzMm[0]-a.xyzMm[0],b.xyzMm[1]-a.xyzMm[1],b.xyzMm[2]-a.xyzMm[2]],[0,8,0]));
 assert.deepEqual(b.xyzMm,c.xyzMm); assert.deepEqual(b.mathOnlyProjectedBoundsPx,c.mathOnlyProjectedBoundsPx);
 assert.ok(Math.abs(b.mathOnlyProjectedBoundsPx[1]-a.mathOnlyProjectedBoundsPx[1])>3);
}
// Negative in exact old handler: corrupt one real instance matrix, not the source arrays.
const faulty=factory(THREE,data,wantColors), node=faulty.ids.get('1:fixed:56').meshes[0].mesh, p=new THREE.Matrix4();
node.getMatrixAt(0,p);p.elements[14]+=1;node.setMatrixAt(0,p);
faulty.step(1);
assert.equal(faulty.state().point,0);assert.ok(faulty.state().dead);
assert.match(faulty.state().holds[0],/实际槽位与源位置不同：1:fixed:56/);
const result={scope:'SOURCE_AND_ACTUAL_THREE_CPU_NOT_BROWSER',bridgeSHA256:sha(raw),htmlSHA256:sha(page),
 threeCPU:{revision:THREE.REVISION,sha256:threeCpuSHA},authored:outputs,physicalPieces:239,renderRoots:roots.length,motionCounts:counts,continuityChecks:trajectoryChecks,
 trueMatrixSlotComparisons:slotsChecked,projection:{mode:'original iso fit',dimensions:[1120,820],
 onlyMathematicalProjectionNotPixelVisibility:true,lockPinROI:pinRois},
 negative:{unsignedOrSkippedAndOutOfRangeRejected:true,corruptNativeCPUInstanceMatrixRecorded:faulty.state().holds[0],
 laterSampleCommittedOnFault:false},guardedActionsDisabled:true,noBrowser:true,noHardware:true,completeSolution:false};
console.log(JSON.stringify(result,null,2));
