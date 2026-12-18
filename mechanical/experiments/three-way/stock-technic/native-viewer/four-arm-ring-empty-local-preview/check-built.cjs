'use strict';
// Standard Three r170 instantiated from the generated page; no browser/WebGL substitutes.
const fs=require('node:fs');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const [page,report]=process.argv.slice(2);
const html=fs.readFileSync(page,'utf8'),audit=JSON.parse(fs.readFileSync(report,'utf8'));
assert.equal(sha(html),audit.htmlSHA256);
assert.match(html,/HOLD · 不带方、不执行整机/);
assert.match(html,/<fieldset id="unverified-actions" disabled>/);
assert.match(html,/<select id="state" disabled>/);
assert.ok(html.includes("connect-src 'none'")&&!/<script[^>]+\bsrc=/.test(html));
const [payload,inline]=[...html.matchAll(/<script(?: [^>]*)?>([\s\S]+?)<\/script>/g)].map(m=>m[1]);
const pos=inline.indexOf('const {OrbitControls}'), start=inline.indexOf('const ringEmpty =');
const stop=inline.indexOf("if(typeof module!=='undefined')module.exports=ringEmpty");
assert.ok(pos>0&&start>pos&&stop>start);
assert.equal(sha(inline.slice(0,pos)),'36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986');
const THREE=new Function(inline.slice(0,pos)+'\nreturn THREE;')();
const api=new Function(inline.slice(start,stop)+'\nreturn ringEmpty;')();
const data=JSON.parse(payload),a=api.construct(THREE,data);
assert.equal(THREE.REVISION,'170');
assert.deepEqual(data.omitted,{'62462.dat':48});
assert.ok(data.noCube&&data.allFourRotorsZero&&data.noMechanismCommand);
assert.equal(data.credits.length,161);
assert.ok(data.credits.every(([part])=>!['62462.dat','2-4ring6.dat','1-4ring6.dat'].includes(part)));
assert.ok(data.credits.some(([part,license])=>part==='11478.dat'&&license[1].includes('CCAL version 2.0')));
assert.equal(a.mount.children.length,12);
assert.equal(Object.values(data.native).reduce((sum,n)=>sum+n.instances,0)*4,940);
const armMatrix={
 R:[[1,0,0],[0,1,0],[0,0,1]], L:[[-1,0,0],[0,1,0],[0,0,-1]],
 F:[[0,0,-1],[0,1,0],[1,0,0]], B:[[0,0,1],[0,1,0],[-1,0,0]],
};
const axes=[1,-1,-1], roles={stationary:73,lower:87,upper:87};
const changes=[[],['R:lower'],['R:upper'],['R:lower','R:upper'],
 ['R:lower','R:upper','L:lower','L:upper'],['R:lower','R:upper','L:lower','L:upper']];
const amount=[0,13.25,13.25,13.25,13.25,6.625], total=[0,87,87,174,348,348];
const local=new THREE.Matrix4(), world=new THREE.Matrix4();
let comparisons=0,maxError=0;
function validate(observed,known,id){
 assert.equal(observed.length,known.length);
 for(let j=0;j<known.length;j++){
   const e=Math.abs(observed[j]-known[j]);
   maxError=Math.max(e,maxError);assert.ok(e<0.00001,id+' coordinate '+j+' residual '+e);
 }
}
function poseAt(i){
 const f=a.bind(api.keys[i]);
 assert.ok(f);
 assert.equal(f.movingCount,total[i]);
 assert.equal(f.openingEachHalfMm,amount[i]);
 assert.equal(f.poseSHA256,audit.perPose[i].poseSHA256);
 const drawn=[];
 for(const [id,{node,meshes}] of a.nodes){
   const [arm,role]=id.split(':');
   const q=changes[i].includes(id);
   const exactShift=q?(role==='upper'?-amount[i]:amount[i]):0;
   const cells=armMatrix[arm], t=[0,exactShift,0];
   for(const [num, {mesh,color}] of meshes.entries()){
     const spec=data.native[role].groups[num];
     assert.equal(mesh.count,spec[2].length);
     assert.ok(mesh.isInstancedMesh);
     assert.equal(mesh.material.color.getHexString(),(data.palette[color==='9999'?(q?'14':'71'):color]??'92a0ac').toLowerCase());
     for(const [slot,r] of spec[2].entries()){
       mesh.getMatrixAt(slot,local);
       world.multiplyMatrices(mesh.matrixWorld,local);
       const w=world.elements;
       const sourceR=r.slice(0,9), sourceT=r.slice(9);
       const expectR=cells.flatMap((row,x)=>[0,1,2].map(z=>.4*axes[x]*row.reduce((s,y,j)=>s+y*sourceR[3*j+z],0)));
       const expectT=cells.map((row,x)=>axes[x]*(t[x]+.4*row.reduce((s,y,j)=>s+y*sourceT[j],0)));
       validate([w[0],w[4],w[8],w[1],w[5],w[9],w[2],w[6],w[10],w[12],w[13],w[14]],expectR.concat(expectT),id);
       comparisons++;
     }
   }
   assert.equal(node.children.length,meshes.length);
   if(q)drawn.push(id);
 }
 return {key:f.key,sourcePoseSHA256:f.poseSHA256,movingIds:drawn,sourceChangedParts:drawn.reduce((n,id)=>n+roles[id.split(':')[1]],0)};
}
const poses=api.keys.map((_,i)=>poseAt(i));
const matrices=()=>[...a.nodes].map(([id,{node}])=>[id,node.matrixWorld.elements.slice()]);
const e0=matrices(),last=a.key();
for(const bad of ['oem-11478-open8.ldr','R8','239','half-way','play','solve',null]){
 assert.equal(a.bind(bad),null);
 assert.equal(a.key(),last);
 assert.deepEqual(matrices(),e0);
}
assert.equal(api.select({...data,source:'11478-flat-jaw'},api.keys[0]),null);
assert.equal(api.select({...data,frames:data.frames.slice().reverse()},api.keys[0]),null);
poseAt(0);
console.log(JSON.stringify({status:'HOLD_REAL_THREE_CPU_ONLY',three:THREE.REVISION,htmlSHA256:audit.htmlSHA256,
 sourcePartCount:988,renderedPartCount:940,hiddenDisplayOnly:48,attributedDependencyBlocks:161,
 actualCpuInstanceMatrices:comparisons,maxAbsoluteCoordinateResidualMm:maxError,
 foreignKeysRejectedWithoutWorldMatrixChange:true,poses,
 trueBrowser:false,physical:false,loadedRotation:false},null,2));
