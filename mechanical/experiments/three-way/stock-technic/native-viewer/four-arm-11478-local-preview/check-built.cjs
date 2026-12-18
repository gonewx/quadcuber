'use strict';
// Read the exact generated page. Execute its own Three CPU geometry/selection code, never a browser.
const fs=require('node:fs'), crypto=require('node:crypto'), assert=require('node:assert/strict');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const [f,r]=process.argv.slice(2),html=fs.readFileSync(f,'utf8'),report=JSON.parse(fs.readFileSync(r,'utf8'));
assert.equal(sha(html),report.htmlSHA256);
const [payload,inline]=[...html.matchAll(/<script(?: [^>]*)?>([\s\S]+?)<\/script>/g)].map(m=>m[1]);
assert.ok(payload&&inline&&!/<script[^>]+\bsrc=/.test(html)&&html.includes("connect-src 'none'"));
assert.ok(html.includes('<span id="status-badge" class="hold">HOLD · 薄夹局部，未装整机</span>'));
for(const key of ['id="jaw-pose" disabled','id="ref-kind" disabled','id="unverified-actions" disabled','id="jaw-cube" type="checkbox" checked disabled']){
 assert.ok(html.includes(key),'static gate missing '+key);
}
for(const f of ['left=panel(leftView);right=panel(rightView)','const controls=new OrbitControls(camera,canvas)',
 'if(!f){','select.value=last;']){
 assert.ok(inline.includes(f),'missing independent-camera/selection setup '+f);
}
const early=inline.indexOf('const {OrbitControls}'),apiStart=inline.indexOf('const observe11478='),apiEnd=inline.indexOf("if(typeof module!=='undefined')module.exports=observe11478");
assert.ok(early>0&&apiStart>early&&apiEnd>apiStart);
const vendor=inline.slice(0,early);
assert.equal(sha(vendor),'36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986');
const THREE=new Function(vendor+'\nreturn THREE;')();
assert.equal(THREE.REVISION,'170');
const api=new Function(inline.slice(apiStart,apiEnd)+'\nreturn observe11478;')(), data=JSON.parse(payload);
const model=api.stocked(THREE,data);
const cubeA=api.cube(THREE),cubeB=api.cube(THREE,true);
const boxA=new THREE.Box3().setFromObject(cubeA), boxB=new THREE.Box3().setFromObject(cubeB);
for(const z of [boxA,boxB]){
 assert.ok(z.min.toArray().every(x=>Math.abs(x+28)<1e-7));
 assert.ok(z.max.toArray().every(x=>Math.abs(x-28)<1e-7));
}
for(const q of [cubeA,cubeB]){
 const faces=q.children.filter(n=>n.name.startsWith('sticker:')), bodies=q.children.filter(n=>n.name.startsWith('cubie:'));
 assert.equal(faces.length,54);assert.equal(bodies.length,26);
 assert.equal(new Set(bodies.map(x=>x.name)).size,26);
 const counts={};for(const x of faces){const n=x.material.color.getHexString();counts[n]=(counts[n]??0)+1;}
 assert.deepEqual(Object.values(counts),[9,9,9,9,9,9]);
 const band=[['efa021','bf3440'],['f4d82f','f2ebdf'],['235bba','1ca56b']];
 for(const w of faces){const axis=Number(w.name.split(':').at(-1));
  assert.equal(w.material.color.getHexString(),band[axis][w.position.getComponent(axis)>0?1:0]);}
}
const noMeshOf=new Set(Object.keys(data.excluded));
assert.deepEqual(data.excluded,{'62462.dat':1,'geekservo.dat':4,'50945_nominal.dat':8});
assert.ok(data.credits.every(([k])=>!noMeshOf.has(k)));
assert.equal(data.credits.length,283);
const baseline=model.native(data.baseline.groups,886);baseline.updateMatrixWorld(true);
assert.equal(baseline.children.reduce((a,n)=>a+n.count,0)>=886,true);
const exactPush=(a,b,tol=1e-6)=>a.every((x,i)=>Math.abs(x-b[i])<=tol);
let n=0,float32RoundingCapMm=0;const frames=[];
for(const f of data.frames){
 assert.equal(api.choose(data,f.key),f);
 const g=model.native(f.groups,10);g.updateMatrixWorld(true);
 const slots=[];
 g.children.forEach(m=>{
  for(let i=0;i<m.count;i++){
   const local=new THREE.Matrix4(),world=new THREE.Matrix4();
   m.getMatrixAt(i,local);world.multiplyMatrices(m.matrixWorld,local);
   const e=world.elements;
   slots.push({t:[e[12],e[13],e[14]],row:[e[0],e[4],e[8],e[1],e[5],e[9],e[2],e[6],e[10]].map(x=>x/.4)});
  }
 });
 const names=[];
 for(const [key,j] of Object.entries(f.roots)){
  const signs=[1,-1,-1];
  const xyz=j.posLdu.map((x,i)=>Math.fround(x)*.4*signs[i]),rot=j.rotationRowMajor.map((x,i)=>Math.fround(x)*signs[Math.floor(i/3)]);
  float32RoundingCapMm=Math.max(float32RoundingCapMm,...j.posLdu.map(x=>Math.abs(Math.fround(x)-x)*.4));
  const match=slots.findIndex(q=>exactPush(q.t,xyz)&&exactPush(q.row,rot));
  assert.ok(match>=0,'actual named native jaw slot cannot reproduce original source '+f.key+':'+key+' '+JSON.stringify({xyz,rot,slots}));
  n++;names.push(key);
 }
 frames.push({key:f.key,status:f.status,roots:names.length,actualNativeSlots:slots.length,posProofSHA256:sha(JSON.stringify(f.roots))});
}
for(const q of ['R','R8','oem-11478-open8-roll46.ldr','whole-solve']){
 assert.equal(api.choose(data,q),null);
}
assert.equal(data.frames.filter(f=>f.status==='REJECT').length,1);
assert.equal(data.witness.sourceTriangle,465);
assert.ok(Math.abs(data.witness.interiorDepthLowerMm-2.327668065156214)<1e-8);
const result={threeCPUVersion:THREE.REVISION,htmlSHA256:report.htmlSHA256,actual56MmAxisLengths:boxA.getSize(new THREE.Vector3()).toArray(),
 cubies:26,stickers:54,knownPoseInstanceChecks:n,float32RoundingCapMm,frames,knownCrossSceneAliasRejected:true,nativeBaselineDrawSlots:baseline.children.reduce((a,n)=>a+n.count,0),
 fiveSourcePositionsOnly:true,unverifiedControlsDisabled:true,actualWebGL:false,manualCameraBrowser:false,physicalCubeScanned:false};
console.log(JSON.stringify(result,null,2));
