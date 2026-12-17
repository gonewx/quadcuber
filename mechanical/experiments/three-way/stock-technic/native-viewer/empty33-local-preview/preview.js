/* Independent empty 33 source viewer only; intentionally no solver, transport, or hardware. */
(()=>{
 'use strict';
 const $=x=>document.getElementById(x), stage=$('view'), status=$('render-status');
 const button=document.querySelector('button[data-qc-empty33-next]');
 const out=$('pose-counter'), badge=$('status-badge');
 const {meta,groups,slots,nextMoving,geometry,palette,fixedIDs}=JSON.parse($('payload').textContent);
 const CASE='99550c01-case',ROTOR='99617c01-rotor';
 const tap=createEmpty33RenderTap(THREE);
 let scene,camera,renderer,fixture,controls,bounds,cap,liveSlots,moving;
 let queued=false,ready=false,unusable=false,busy=false;
 let state={scope:meta.scope,trialKey:meta.trialKey,routeSHA256:meta.route,poseSHA256:meta.poses[0],
  stationIndex:0,requestSerial:0,commitSerial:0,lastOutcome:'none',lastReason:null,fixedRowsSHA256:meta.fixedRows};
 const held=['cameraWorld','cameraProjection','viewport','fixtureRootWorld','statorWorld','fixedRowsSHA256','drawnTriangles'];
 const need=(ok,why)=>{if(!ok)throw Error(why);};
 const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
 const near=(x,y)=>x.every((n,i)=>Number.isFinite(n)&&Math.abs(n-y[i])<1e-6);
 const convert=m=>{const v=m.elements;return [v[0],v[4],v[8],v[12],v[1],v[5],v[9],v[13],v[2],v[6],v[10],v[14],v[3],v[7],v[11],v[15]];};
 const matrix=p=>new THREE.Matrix4().set(p[0],p[1],p[2],p[9],p[3],p[4],p[5],p[10],p[6],p[7],p[8],p[11],0,0,0,1);
 const hint=(s,error=false)=>{status.textContent=s;status.classList.toggle('error',error);};
 const committed=()=>{
  const degree=state.stationIndex===0?'0°':'+22.5°';
  if(ready){out.textContent=degree;$('pose-line').textContent=degree+' · 已绘制的局部数字姿态';}
  stage.dataset.station=String(state.stationIndex);
  stage.dataset.poseSha256=state.poseSHA256;
  button.disabled=!ready||unusable||busy||state.stationIndex!==0;
 };
 const rendered=st=>{
  const f=tap.render({renderer,scene,camera,fixture,slots:liveSlots,state:st,unitMm:.4});
  const s=new THREE.Matrix4().set(...f.statorWorld), r=new THREE.Matrix4().set(...f.rotorWorld), t=new THREE.Matrix4().set(...f.fixtureRootWorld);
  need(near(convert(t.clone().invert().multiply(s)),meta.fixedCase),'定子原生安装矩阵不符');
  need(near(convert(s.invert().multiply(r)),meta.relative[st.stationIndex]),'实际绘制的签向不符');
  stage.dataset.drawnTriangles=String(f.drawnTriangles);
  return f;
 };
 Object.defineProperty(window,'qcEmpty33Witness',{value:()=>ready&&!unusable&&!busy?tap.readFrame():null});
 function hold(error,mask=true){
  ready=false;unusable=true;tap.invalidate();stage.dataset.drawnTriangles='0';
  if(mask&&renderer)renderer.domElement.style.visibility='hidden';
  hint('HOLD｜'+(error?.message??String(error))+'。不提交新角位；重开本地页才能复验。',true);
  committed();
 }
 function drawSoon(){
  if(!renderer||unusable||busy||queued)return;
  queued=true;
  requestAnimationFrame(()=>{
   queued=false;
   if(unusable||busy)return;
   try{rendered(state);ready=true;committed();}
   catch(e){hold(e);}
  });
 }
 function writeMoving(to){
  const touched=new Set();
  for(const s of moving){s.mesh.setMatrixAt(s.index,to?s.end:s.start);touched.add(s.mesh);}
  for(const m of touched){m.instanceMatrix.needsUpdate=true;m.computeBoundingBox();m.computeBoundingSphere();}
 }
 function click(){
  if(!ready||busy||unusable||state.stationIndex!==0)return;
  const old=state,before=tap.readFrame(), next={...old,requestSerial:old.requestSerial+1};
  let entered=false;
  busy=true;
  try{
   need(before&&before.poseSHA256===old.poseSHA256,'无对应旧帧可供比对');
   const requested=button.dataset;
   const reason=requested.trialKey!==meta.trialKey?'foreign-trial':
    requested.routeSha256!==meta.route?'wrong-route':
    requested.fromSha256!==old.poseSHA256||requested.targetSha256!==meta.poses[1]?'wrong-next':null;
   if(reason){
    const refused={...next,lastOutcome:'rejected',lastReason:reason};
    const after=rendered(refused);
    need(held.concat('rotorWorld').every(k=>same(before[k],after[k])),'拒绝时实绘状态变化');
    state=refused;
    hint('HOLD｜未匹配同版的下一点，保持 0°。',true);
   }else{
    const candidate={...next,commitSerial:old.commitSerial+1,stationIndex:1,poseSHA256:meta.poses[1],lastOutcome:'accepted',lastReason:null};
    entered=true;writeMoving(true);
    // Same object slots and camera; do not call old generic draw/fit/controls.update on a step.
    const after=rendered(candidate);
    need(held.every(k=>same(before[k],after[k])),'点击期间相机、定子或试件根变化');
    need(!same(before.rotorWorld,after.rotorWorld),'实际转子没动');
    state=candidate;
    hint('已到同版 +22.5° 空载数字点。没有下一动作，也不是 D 层。');
   }
  }catch(e){
   state=old;
   if(entered){
    try{writeMoving(false);rendered(old);}
    catch(_){/* discard all evidence and mask potentially stale pixels below */}
   }
   hold(e);
  }finally{busy=false;committed();}
 }
 const views={iso:[1,.72,1.24],front:[0,.1,1],side:[1,.08,0],top:[.001,1,.05]};
 function fit(name){
  if(unusable||!bounds)return;
  const half=Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(1,camera.aspect));
  const dist=bounds.radius/Math.sin(half)*1.18;
  controls.target.copy(bounds.center);
  camera.position.copy(bounds.center).addScaledVector(new THREE.Vector3(...views[name]).normalize(),dist);
  camera.near=Math.max(.05,bounds.radius/700);camera.far=Math.max(camera.near+100,dist*16);
  camera.updateProjectionMatrix();cap=dist*5;
  controls.minDistance=bounds.radius*.13;controls.maxDistance=cap;
  controls.update();drawSoon();
 }
 function resize(){
  if(unusable||!renderer)return;
  const r=stage.getBoundingClientRect();
  if(r.width<=0||r.height<=0)return;
  renderer.setSize(r.width,r.height,false);
  camera.aspect=r.width/r.height;camera.updateProjectionMatrix();
  drawSoon();
 }
 function create(){
  $ ('families').hidden=true;$('omission-note').hidden=true;
  $('model-title').textContent='95658 原生电机、底盘及空杯';
  badge.textContent='HOLD · 独立空盘';
  scene=new THREE.Scene();scene.background=new THREE.Color('#e8eff3');
  scene.add(new THREE.HemisphereLight('#ffffff','#8594a0',2.1));
  const key=new THREE.DirectionalLight(0xffffff,1.65);key.position.set(.8,1.7,.9);scene.add(key);
  const fill=new THREE.DirectionalLight(0xcde4ff,.55);fill.position.set(-1,.6,-1);scene.add(fill);
  fixture=new THREE.Group();fixture.rotation.x=Math.PI;scene.add(fixture);
  camera=new THREE.PerspectiveCamera(34,1,.28,20000);
  renderer=new THREE.WebGLRenderer({alpha:false,antialias:true});
  renderer.setPixelRatio(Math.min(1.6,window.devicePixelRatio||1));
  renderer.domElement.setAttribute('aria-label','95658空盘的原厂零件三维渲染画布');
  stage.append(renderer.domElement);
  renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();hold(Error('WebGL上下文中断'));});
  renderer.domElement.addEventListener('webglcontextrestored',()=>{tap.invalidate();}); // fail closed; no automatic state replay
  const gc=new Map(),mc=new Map();
  const bytes=b=>Uint8Array.from(atob(b),x=>x.charCodeAt(0)).buffer;
  const geom=i=>{
   if(!gc.has(i)){
    const [p,c,n]=geometry[i],g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(bytes(p)),3));
    g.setIndex(new THREE.BufferAttribute(n===4?new Uint32Array(bytes(c)):new Uint16Array(bytes(c)),1));
    g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();gc.set(i,g);
   }
   return gc.get(i);
  };
  const material=c=>{
   if(!mc.has(c))mc.set(c,new THREE.MeshLambertMaterial({color:c.startsWith('0x2')?'#'+c.slice(3):'#'+(palette[c]??'91a0af'),side:THREE.DoubleSide}));
   return mc.get(c);
  };
  const meshes=groups.map(([g,c,rows])=>{
   const m=new THREE.InstancedMesh(geom(g),material(c),rows.length);
   rows.forEach((row,i)=>m.setMatrixAt(i,matrix(row))); // actual drawn instanced slots, serving all source roots
   m.instanceMatrix.needsUpdate=true;m.computeBoundingBox();m.computeBoundingSphere();
   fixture.add(m);
   return m;
  });
  const address=([group,index])=>{
   const mesh=meshes[group];
   need(mesh&&Number.isInteger(index)&&index>=0&&index<mesh.count,'无法绑定原件的真实实例槽');
   return {mesh,index};
  };
  liveSlots={[CASE]:slots[CASE].map(address),[ROTOR]:slots[ROTOR].map(address)};
  const frozenSlots=new Set(fixedIDs.flatMap(id=>slots[id].map(x=>x.join(':'))));
  const movingSlots=new Set(Object.entries(slots).filter(([id])=>!fixedIDs.includes(id)).flatMap(([,ss])=>ss.map(x=>x.join(':'))));
  const affected=new Set();
  moving=nextMoving.map(([g,i,row])=>{
   const id=[g,i].join(':');
   need(!frozenSlots.has(id)&&movingSlots.has(id)&&!affected.has(id),'提交组试图篡改固定或重复槽位');
   affected.add(id);
   const actual=address([g,i]); const start=new THREE.Matrix4();
   actual.mesh.getMatrixAt(i,start);
   return {...actual,start,end:matrix(row)};
  });
  need(affected.size===movingSlots.size,'提交组未覆盖全部实际移动槽');
  fixture.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(fixture);
  need(!box.isEmpty(),'未取得真实原厂网格');
  bounds=box.getBoundingSphere(new THREE.Sphere());
  controls=new OrbitControls(camera,renderer.domElement);
  controls.enableDamping=false;controls.enablePan=true;
  controls.addEventListener('change',drawSoon);
  button.addEventListener('click',click);
  for(const btn of document.querySelectorAll('button[data-camera]'))btn.addEventListener('click',()=>fit(btn.dataset.camera));
  const zoom=n=>{
   if(!ready||unusable||busy)return;
   const v=camera.position.clone().sub(controls.target);
   v.setLength(Math.max(controls.minDistance,Math.min(cap,v.length()*n)));
   camera.position.copy(controls.target).add(v);controls.update();drawSoon();
  };
  $('zoom-in').addEventListener('click',()=>zoom(.82));$('zoom-out').addEventListener('click',()=>zoom(1.22));
  $('reset').textContent='重置视角';
  $('reset').addEventListener('click',()=>fit('iso'));
  $('full').addEventListener('click',()=>stage.requestFullscreen?.().catch(()=>hint('本机未启用全屏；模型姿态不变。')));
  new ResizeObserver(resize).observe(stage);
  resize();fit('iso');hint('仅显示原厂空载试件。拖动看视角，或待初始帧后选择下一点。');
 }
 try{create();}catch(e){hold(e);}
})();
