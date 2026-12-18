'use strict';
// Actual native drawing matrices in Three r170 CPU; not browser, GPU, or physical proof.
const fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [path,auditPath]=process.argv.slice(2);
const html=fs.readFileSync(path,'utf8'), report=JSON.parse(fs.readFileSync(auditPath,'utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(sha(html),report.htmlSHA256);
assert.match(html,/<fieldset id="unverified-actions" disabled>/);
assert.match(html,/<select id="foot-state" disabled>/);
assert.match(html,/HOLD · 不接重、不转方/);
assert.ok(html.includes("connect-src 'none'")&&!/<script[^>]+\bsrc=/.test(html));
const [raw,bundle]=[...html.matchAll(/<script(?: [^>]*)?>([\s\S]+?)<\/script>/g)].map(x=>x[1]);
const v=bundle.indexOf('const {OrbitControls}'),s=bundle.indexOf('const commonFoot'),e=bundle.indexOf("if(typeof module!=='undefined')module.exports=commonFoot");
assert.ok(v>0&&s>v&&e>s);
assert.equal(sha(bundle.slice(0,v)),'36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986');
const THREE=new Function(bundle.slice(0,v)+'\nreturn THREE;')();
const api=new Function(bundle.slice(s,e)+'\nreturn commonFoot;')();
const model=JSON.parse(raw),view=api.setup(THREE,model);
assert.equal(THREE.REVISION,'170');
assert.equal(model.credits.length,182);
assert.ok(model.credits.every(([p])=>!['geekservo.dat','88738_raw.dat','2-4ring6.dat','62462.dat'].includes(p)));
assert.equal(report.oldCompatibility.allowedMatchingPoseCount,0);
assert.deepEqual(report.oldCompatibility.oldCases.map(z=>z.sameIdCount),Array(6).fill(980));
assert.deepEqual(model.states.map(f=>f.poseSHA256),report.steps.map(f=>f.poseSHA256));
const local=new THREE.Matrix4(), world=new THREE.Matrix4();
const asArray=m=>m.elements.slice();
function allMatrices(){
 return view.slots.flatMap(({role,mesh})=>Array.from({length:mesh.count},(_,i)=>{
   mesh.getMatrixAt(i,local);world.multiplyMatrices(mesh.matrixWorld,local);
   return {role,data:asArray(world)};
 }));
}
const near=(x,y)=>Math.abs(x-y)<1e-8;
view.apply(api.keys[0]);
const ref=allMatrices();
const dim=new THREE.Box3().setFromObject(view.ideal).getSize(new THREE.Vector3()).toArray();
assert.ok(dim.every(n=>near(n,56)),JSON.stringify(dim));
assert.equal(view.ideal.material.transparent,true);
const counts=[];
let n=0;
for(const [i,k] of api.keys.entries()){
 const val=view.apply(k);
 assert.equal(view.ideal.visible,i===1);
 assert.equal(view.key(),k);
 const mats=allMatrices();
 let displaced=0;
 for(const [j,actual] of mats.entries()){
   const prev=ref[j];assert.equal(prev.role,actual.role);
   for(let c=0;c<16;c++){
     const diff=actual.role==='foot'&&i===2&&c===13?-16:0;
     assert.ok(near(actual.data[c],prev.data[c]+diff),'wrong source group translation');
   }
   if(actual.role==='foot'&&i===2)displaced++;
   n++;
 }
 counts.push({key:k,logicalIdealOnly:val.idealCube,displacedVisibleFootSlots:displaced});
}
const known=view.key(),before=allMatrices();
for(const foreign of ['new-ring-empty-v-stage-both-r-and-l.ldr','R8','full-machine-run','transfer-cube','drop-cube','auto','']){
 assert.equal(view.apply(foreign),null);assert.equal(view.key(),known);assert.deepEqual(allMatrices(),before);
}
assert.equal(api.known({...model,source:'7144040'},api.keys[0]),null);
assert.equal(counts[2].displacedVisibleFootSlots,14);
console.log(JSON.stringify({status:'HOLD_REAL_CPU_ONLY_NO_WEBGL',three:THREE.REVISION,htmlSHA256:report.htmlSHA256,actualMatricesCompared:n,
   wingPartsRendered:model.models.wings.instances,footPartsRendered:model.models.foot.instances,idealAxisLengthsMm:dim,
   states:counts,rejectedForeignSceneOrOperation:true,realBrowserVerified:false,physicalAccepted:false,loadTransferAuthorized:false},null,2));
