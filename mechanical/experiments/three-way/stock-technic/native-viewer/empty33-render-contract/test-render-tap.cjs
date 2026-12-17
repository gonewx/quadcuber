'use strict';
// Existing tracked code supplies actual Three CPU classes. No DOM, browser, shader or geometry asset is loaded.
const assert=require('node:assert/strict'),vm=require('node:vm'),crypto=require('node:crypto'),test=require('node:test');
const makeTap=require('./render-tap.js');
// Read the exact emitted CPU classes from the existing tracked source, not a page.
const {spawnSync}=require('node:child_process');
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const repo=process.env.QC33_GIT_REPO;
assert.ok(repo,'supply the authorized local Quadcuber Git checkout via verify.sh');
const obj=spawnSync('git',['-C',repo,'cat-file','blob','9ec0a92e8c4c2cb4ba015833b5bf118ddffd7a79'],
  {env:{...process.env,GIT_NO_LAZY_FETCH:'1',GIT_ALLOW_PROTOCOL:'',GIT_TERMINAL_PROMPT:'0',GIT_OPTIONAL_LOCKS:'0',GIT_NO_REPLACE_OBJECTS:'1'},
    maxBuffer:4*1024*1024,timeout:12000});
assert.ok(obj.status===0,'missing exact same-repo CPU library object; no download or fallback');
assert.equal(sha(obj.stdout),'3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b');
const {library}=JSON.parse(obj.stdout);
const end=library.indexOf('const {OrbitControls}');
assert.ok(end>0,'pinned CPU library boundary not present');
const frozen=library.slice(0,end);
assert.equal(sha(frozen),'36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986');
const vendor=frozen.replace('const THREE =','const ActualThree =');
const THREE=vm.runInNewContext(vendor+'\nActualThree',{console});
const CASE='99550c01-case', ROTOR='99617c01-rotor';
const id=new THREE.Matrix4();
function sceneFixture(){
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(32,1.5,.2,5000),fixture=new THREE.Group();
 fixture.position.set(10,15,-20);scene.add(fixture);camera.position.set(0,50,100);scene.add(camera);
 const nested=new THREE.Group();nested.position.set(3,0,0);fixture.add(nested);
 // generic three points solely for this CPU observation-path fixture; not a mechanism shape.
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute([0,0,0,1,0,0,0,1,0],3));g.setIndex([0,1,2]);
 const mesh=new THREE.InstancedMesh(g,new THREE.MeshBasicMaterial(),2),secondary=new THREE.InstancedMesh(g,new THREE.MeshBasicMaterial(),1);
 const translated=new THREE.Matrix4().makeTranslation(2,3,4);mesh.setMatrixAt(0,id);mesh.setMatrixAt(1,translated);
 secondary.setMatrixAt(0,translated);nested.add(mesh);nested.add(secondary);
 for(const m of [mesh,secondary])m.instanceMatrix.needsUpdate=true;
 let skip=null, close=true, upload=true;const seen=new WeakMap(),gl={isContextLost(){return false;}};
 const fake={getDrawingBufferSize(v){return v.set(1000,700);},getPixelRatio(){return 1;},info:{render:{triangles:0}},getContext(){return gl;},
  render(sc,cam){sc.updateMatrixWorld(true);cam.updateMatrixWorld(true);cam.updateProjectionMatrix();this.info.render.triangles=0;
   sc.traverse(o=>{if(!o.isInstancedMesh||o===skip)return;const a=o.instanceMatrix;if(upload&&seen.get(a)!==a.version){a.onUploadCallback();seen.set(a,a.version);}o.onBeforeRender(this,sc,cam,o.geometry,o.material,null);this.info.render.triangles+=o.count;if(close)o.onAfterRender(this,sc,cam,o.geometry,o.material,null);});}};
 const slots={[CASE]:[{mesh,index:0}],[ROTOR]:[{mesh,index:1},{mesh:secondary,index:0}]};
 const state={scope:'unpowered-empty-local-coupon',trialKey:'cpu-fixture-only',routeSHA256:'route',poseSHA256:'pose',stationIndex:0,
    requestSerial:0,commitSerial:0,lastOutcome:'none',lastReason:null,fixedRowsSHA256:'meta',
    rotorWorld:new Array(16).fill(999),statorWorld:new Array(16).fill(777),cameraWorld:new Array(16).fill(222)};
 const args={renderer:fake,scene,camera,fixture,slots,state,unitMm:.4};
 return {args,mesh,secondary,camera,skipOne(){skip=secondary;},noAfter(){close=false;},noUpload(){upload=false;}};
}
test('CPU Three captures installed parent-times-instance buffers, not poisoned target arrays',()=>{
 const {args,mesh,secondary}=sceneFixture(),tap=makeTap(THREE);
 assert.equal(tap.readFrame(),null);const a=tap.render(args);assert.equal(a.drawnTriangles,3);
 assert.deepEqual([a.statorWorld[3],a.statorWorld[7],a.statorWorld[11]],[5.2,6,-8]);
 assert.ok(Math.abs(a.rotorWorld[3]-6)<1e-8 && Math.abs(a.rotorWorld[7]-7.2)<1e-8 && a.rotorWorld[11]===-6.4);
 assert.notDeepEqual(a.rotorWorld,args.state.rotorWorld);assert.notDeepEqual(a.statorWorld,args.state.statorWorld);
 assert.equal(a.cameraWorld[11],40);assert.deepEqual(a.viewport,[1000,700,1]);
 const actual=new THREE.Matrix4().makeRotationY(Math.PI/8).setPosition(2,3,4);
 for(const [m,i] of [[mesh,1],[secondary,0]]){m.setMatrixAt(i,actual);m.instanceMatrix.needsUpdate=true;}
 const b=tap.render({...args,state:{...args.state,requestSerial:1,commitSerial:1,stationIndex:1}});
 assert.equal(b.frameSerial,a.frameSerial+1);assert.deepEqual(b.cameraWorld,a.cameraWorld);assert.deepEqual(b.statorWorld,a.statorWorld);
 assert.notDeepEqual(b.rotorWorld,a.rotorWorld);assert.ok(Math.abs(b.rotorWorld[2]-Math.sin(Math.PI/8))<1e-6);
 const copy=tap.readFrame();copy.rotorWorld[0]=123;assert.notEqual(tap.readFrame().rotorWorld[0],123);
});
test('missing draw, wrong slot and disagreeing buckets all suppress current observation',()=>{
 let f=sceneFixture(),tap=makeTap(THREE);tap.render(f.args);f.skipOne();
 assert.throws(()=>tap.render(f.args),/not drawn/);assert.equal(tap.readFrame(),null);
 f=sceneFixture();f.noAfter();assert.throws(()=>tap.render(f.args),/not drawn/);
 f=sceneFixture();f.args.slots[ROTOR][0].index=0;assert.throws(()=>tap.render(f.args),/assigned twice/);
 f=sceneFixture();f.secondary.setMatrixAt(0,new THREE.Matrix4().makeTranslation(12,3,4));f.secondary.instanceMatrix.needsUpdate=true;
 assert.throws(()=>tap.render(f.args),/color slots disagree/);
 f=sceneFixture();f.args.slots[ROTOR]=[];assert.throws(()=>tap.render(f.args),/missing live slots/);
});

test('dirty CPU matrices without a draw-context upload cannot masquerade as consumed buffer',()=>{
 let f=sceneFixture(),tap=makeTap(THREE);tap.render(f.args);
 f.mesh.setMatrixAt(1,new THREE.Matrix4().makeTranslation(99,3,4)); // no needsUpdate => same GPU version, stale draw
 assert.throws(()=>tap.render(f.args),/CPU array not the uploaded instance buffer/);
 assert.equal(tap.readFrame(),null);
 f=sceneFixture();f.noUpload();assert.throws(()=>tap.render(f.args),/missing matching instance upload/);
 f=sceneFixture();f.mesh.instanceMatrix.addUpdateRange(0,16);assert.throws(()=>tap.render(f.args),/partial or unverifiable upload/);
});
