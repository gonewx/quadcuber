/* Review only. This file intentionally has no solver, control, serial, or network code. */
(() => {
 'use strict';
 const $=(id)=>document.getElementById(id);
 const data=JSON.parse($('payload').textContent);
 const stage=$('view'); const familyBox=$('families');
 const V=$('version'), S=$('sample'), D=$('download');
 let i=0, j=0, k=0, ticket=0, renderer, camera, scene, controls, media, current, drawing;
 let maxFit=1, bound, busy=false, frameQueued=false;
 function paint(){ if(!renderer || frameQueued) return; frameQueued=true;
  requestAnimationFrame(()=>{ frameQueued=false; if(!renderer)return;
   controls.update(); renderer.render(scene,camera);
   stage.dataset.drawnTriangles=String(renderer.info.render.triangles);
   stage.dataset.camera=camera.position.toArray().map(v=>v.toFixed(4)).join(',');
  });
 }
 function fit(direction) {
  if(!bound)return;
  const size=renderer.domElement.getBoundingClientRect(), aspect=size.width/Math.max(1,size.height);
  const halfY=camera.fov*Math.PI/360;
  const halfX=Math.atan(Math.tan(halfY)*Math.max(aspect,0.05));
  maxFit=bound.radius/Math.sin(Math.min(halfY,halfX))*1.12;
  const v=new THREE.Vector3(...direction).normalize();
  controls.target.copy(bound.center); camera.position.copy(bound.center).addScaledVector(v,maxFit);
  camera.near=Math.max(0.05,bound.radius/500); camera.far=Math.max(camera.near+100,maxFit*16);
  controls.minDistance=bound.radius*.1; controls.maxDistance=maxFit*5;
  camera.updateProjectionMatrix(); controls.update(); paint();
 }
 const views={iso:[1,.72,1.24],front:[0,.10,1],side:[1,.10,0],top:[0,1,.001]};
 function resize(){if(!renderer)return;const rect=stage.getBoundingClientRect(); if(rect.width<1||rect.height<1)return;
  renderer.setSize(rect.width,rect.height,false);camera.aspect=rect.width/rect.height;camera.updateProjectionMatrix();paint();
 }
 function initialize(){
  if(renderer)return;
  renderer=new THREE.WebGLRenderer({alpha:false,antialias:true,powerPreference:'high-performance'});
  const gl=renderer.getContext(),dbg=gl.getExtension('WEBGL_debug_renderer_info');
  const soft=dbg&&/SwiftShader|llvmpipe|Software/i.test(String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)));
  renderer.setPixelRatio(Math.min(soft?1:1.6,window.devicePixelRatio||1));
  renderer.domElement.setAttribute('aria-label','原厂零件三维渲染画布');
  stage.append(renderer.domElement);
  scene=new THREE.Scene(); scene.background=new THREE.Color('#e8eff3');
  scene.add(new THREE.HemisphereLight('#ffffff','#8594a0',2.1));
  const key=new THREE.DirectionalLight(0xffffff,1.65);key.position.set(0.8,1.7,0.9);scene.add(key);
  const fill=new THREE.DirectionalLight(0xcde4ff,.55);fill.position.set(-1,.6,-1);scene.add(fill);
  camera=new THREE.PerspectiveCamera(34,1,.28,20000);
  controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;
  controls.enablePan=true;controls.rotateSpeed=.85;controls.zoomSpeed=.9;controls.addEventListener('change',paint);
  new ResizeObserver(resize).observe(stage);
  renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();announce('设备未能继续绘制 3D。请尝试重开页面，或导出原厂 MPD。',true);});
  resize();
 }
 function announce(msg,failed=false){const el=$('render-status');el.textContent=msg;el.classList.toggle('error',failed);}
 function assembly(f){return f.parts.map(index=>data.mpdBlocks[index]).join('');}
 function currentState(){const group=data.families[i];const version=group.variants[j];return {group,version,sample:version.samples[k]};}
 function destroyGroup(g){
  if(!g)return;
  scene.remove(g);g.traverse(n=>{if(n.isInstancedMesh)n.dispose?.()});
 }
 const geometryCache=new Map(), materialCache=new Map();
 function bytes(b){const s=atob(b);const a=new Uint8Array(s.length);for(let n=0;n<s.length;n++)a[n]=s.charCodeAt(n);return a.buffer;}
 function geometry(i){
  if(geometryCache.has(i))return geometryCache.get(i);
  const [pos,index,length]=data.nativeGeometry[i],g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(bytes(pos)),3));
  g.setIndex(new THREE.BufferAttribute(length===4?new Uint32Array(bytes(index)):new Uint16Array(bytes(index)),1));
  g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();geometryCache.set(i,g);return g;
 }
 function material(code){
  if(materialCache.has(code))return materialCache.get(code);
  const color=code.startsWith('0x2')?'#'+code.slice(3):'#'+(data.palette[code]??'91a0af');
  const m=new THREE.MeshLambertMaterial({color,side:THREE.DoubleSide});
  materialCache.set(code,m);return m;
 }
 const auditMaterial=new THREE.MeshBasicMaterial({color:0x477d9b,opacity:.23,transparent:true,side:THREE.DoubleSide,depthWrite:false});
 function makeIndexed(f){
  const g=new THREE.Group(),mat=new THREE.Matrix4();
  for(const [id,col,rows] of f.indexed.groups){
   const m=new THREE.InstancedMesh(geometry(id),material(col),rows.length);
   rows.forEach((p,i)=>{mat.set(p[0],p[1],p[2],p[9],p[3],p[4],p[5],p[10],p[6],p[7],p[8],p[11],0,0,0,1);m.setMatrixAt(i,mat);});
   m.instanceMatrix.needsUpdate=true;m.computeBoundingBox();m.computeBoundingSphere();g.add(m);
  }
  for(const [id] of f.indexed.audit??[]){
   const m=new THREE.Mesh(geometry(id),auditMaterial);m.name='56 mm CAD reference surface (not a physical part)';m.renderOrder=2;g.add(m);
  }
  return g;
 }
 async function draw(){
  const here=currentState(), f=here.sample, serial=++ticket;busy=true;D.disabled=false;
  announce('正在载入本地原厂网格…');
  stage.dataset.ready='false';stage.dataset.drawnTriangles='0';
  try{
   initialize();
   const previousView=current && bound ? {dir:camera.position.clone().sub(controls.target).normalize().toArray(), zoom:camera.position.distanceTo(controls.target)/maxFit} : null;
   // The former parsed model cannot masquerade as the next one during a slow change.
   if(current)destroyGroup(current);current=null;
   paint();await new Promise(resolve=>requestAnimationFrame(()=>setTimeout(resolve,0)));
   if(serial!==ticket)return;
   const g=makeIndexed(f);
   if(ticket!==serial){destroyGroup(g);return;}
   g.rotation.x=Math.PI; g.updateMatrixWorld(true);
   let vertices=0;g.traverse(n=>{if(n.isMesh&&n.geometry?.attributes?.position)vertices+=n.geometry.attributes.position.count*(n.count??1);});
   if(vertices===0 || !g.children.length){destroyGroup(g);throw Error('未取得原厂实体三角面');}
   if(f.indexed.instances!==f.leaves){destroyGroup(g);throw Error('原生几何实例计数与 MPD 不符');}
   const bb=new THREE.Box3().setFromObject(g);if(bb.isEmpty()){destroyGroup(g);throw Error('模型包络为空');}
   bound=bb.getBoundingSphere(new THREE.Sphere());bound.radius=Math.max(bound.radius,1);
   current=g;scene.add(g);fit(previousView?.dir??views.iso);
   if(previousView){const v=camera.position.clone().sub(controls.target).multiplyScalar(Math.max(.15,Math.min(4,previousView.zoom)));camera.position.copy(controls.target).add(v);controls.update();}
   stage.dataset.ready='true';stage.dataset.auditTriangles=String(f.indexed.auditTriangles??0);stage.dataset.vertices=String(vertices);stage.dataset.root=f.root;
   announce('本地模型已载入 · 拖动旋转，滚轮 / 双指缩放');
   paint();
  }catch(err){
   if(ticket===serial)announce('3D 未能载入：'+(err?.message??String(err))+'。可导出 MPD 检查。',true);
  }finally{if(serial===ticket)busy=false;}
 }
 function options(box, seq){box.replaceChildren(...seq.map((n,idx)=>new Option(n,String(idx))));}
 function ui(refill){
  const m=currentState(),f=m.sample,v=m.version;
  for(let n=0;n<familyBox.children.length;n++) familyBox.children[n].setAttribute('aria-pressed',String(n===i));
  if(refill)options(V,m.group.variants.map(a=>a.label));
  options(S,v.samples.map(a=>a.label));V.value=j;S.value=k;
  $('model-title').textContent=m.group.label+' · '+v.label;
  $('pose-line').textContent=f.label+(v.samples.length===1?' · 单一冻结姿态':' · 原生样点');
  $('version-note').textContent=v.note;$('version-note').classList.toggle('reject',Boolean(v.rejected));
  $('sample-note').classList.toggle('rejected-detail',Boolean(f.rejected));
  const badge=$('status-badge');badge.textContent=f.rejected?'CAD 拒绝 · HOLD':v.rotationRejected?'全转已拒 · HOLD':v.rejected?'历史负例':'HOLD 未放行';
  badge.classList.toggle('reject',Boolean(f.rejected||v.rotationRejected||v.rejected));
  $('pose-counter').textContent=(k+1)+' / '+v.samples.length;$('prev').disabled=k===0;$('next').disabled=k===v.samples.length-1;
  $('sample-note').textContent=f.note;
  const omission=$('omission-note');
  omission.hidden=!f.licenseOmissions?.length;
  omission.textContent=omission.hidden?'':'此位置未分发｜'+f.licenseOmissions.map(o=>o.side+' ('+o.nativeLDU.join(', ')+')').join('、')+' LDU。无代用件。';
  $('model-stats').textContent=f.roots+' 个 MPD 顶级几何根 · '+(f.nominalParts?(f.leaves-f.nominalParts)+' 个原厂零件模型＋'+f.nominalParts+' 个50945名义胎：非原厂原网格':f.leaves+' 个原生零件实例')+(v.account?' · '+v.account:'')+(f.auditTriangles?' · 半透明理想方／层片不计入零件':'');
  $('source-note').textContent=f.origin;$('source-hash').textContent='原输入文本 SHA-256：'+f.rawsha+(f.repairs?.length?' · 容器补记 '+f.repairs.join('、'):'');
  stage.dataset.family=m.group.id;stage.dataset.version=v.id;stage.dataset.sample=f.id;
  draw();
 }
 (data.families||[]).forEach((f,n)=>{const b=document.createElement('button');b.type='button';b.textContent=f.label;
  b.addEventListener('click',()=>{if(i!==n){i=n;j=0;k=0;ui(true);}});familyBox.append(b);});
 V.addEventListener('change',()=>{j=Number(V.value);k=0;ui(false);});
 S.addEventListener('change',()=>{k=Number(S.value);ui(false);});
 $('prev').onclick=()=>{if(k>0){k--;ui(false);}};
 $('next').onclick=()=>{if(k<currentState().version.samples.length-1){k++;ui(false);}};
 for(const el of document.querySelectorAll('[data-camera]'))el.addEventListener('click',()=>fit(views[el.dataset.camera]));
 function zoom(factor){if(!current||busy)return;
  const v=camera.position.clone().sub(controls.target);const z=THREE.MathUtils.clamp(v.length()*factor,controls.minDistance,controls.maxDistance);
  camera.position.copy(controls.target).add(v.setLength(z));controls.update();paint();
 }
 $('zoom-out').onclick=()=>zoom(1.25);$('zoom-in').onclick=()=>zoom(.8);$('reset').onclick=()=>fit(views.iso);
 $('full').onclick=async()=>{try{
  if(document.fullscreenElement)await document.exitFullscreen();else if(stage.parentElement.requestFullscreen)await stage.parentElement.requestFullscreen();
  else announce('当前浏览器不支持全屏；仍可拖动和缩放。');
  resize();
 }catch{announce('当前浏览器不支持全屏；仍可拖动和缩放。');}};
 stage.addEventListener('keydown',e=>{if(e.key==='+'||e.key==='='){e.preventDefault();zoom(.8);}if(e.key==='-'){e.preventDefault();zoom(1.25);}if(e.key.toLowerCase()==='r'){e.preventDefault();fit(views.iso);}});
 D.onclick=()=>{
  const f=currentState().sample, target=document.createElement('a'),url=URL.createObjectURL(new Blob([assembly(f)],{type:'application/x-ldraw'}));
  target.href=url;target.download='QuadCuber-'+currentState().version.id+'-'+f.id+'.mpd';
  target.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
 };
 ui(true);
})();

/* Evidence inspection only. There is no actuator, timer, interpolation or layer motion. */
(()=>{
 "use strict";
 const $=x=>document.getElementById(x), view=$('view'), text=$('cassette-status');
 const data=JSON.parse($('payload').textContent);
 const f=data.families[0], route=f.variants[0], refs=f.variants[1], end=route.samples.length-1;
 if(f.id!=='palm-cassette'||route.id!=='approach14'||refs.id!=='independent-hold'||end!==13)
    throw Error('Unexpected native source topology');
 let index=0, current=route.samples[0], mode='route';
 function selected(){
  const d=view.dataset;
  return d.ready==='true'&&d.family===f.id&&d.sample===current.id&&d.root===current.root;
 }
 function display(){
  $('cassette-next').disabled=mode!=='route'||index===end;
  $('cassette-pause').disabled=mode!=='route'||index===end;
  $('cassette-resume').disabled=mode!=='paused';
  const msg=mode==='paused'?'数字暂停；保持当前原生姿态，未推进。':
    mode==='fault'?'故障反例：缺四枚盒销时可退出 +8 mm。红证不是正常下一步，推进锁定。':
    mode==='reference'?'独立静态闭合对照，不是由落座自动插销，不恢复推进。':
    index===end?'到达 0 mm · 四枚盒销尚未装。硬停：无同版装销／U层闭合轨迹。':
    '原生装入站 '+(index+1)+' / 14。只单步查看原采样，尚无四枚盒销。';
  text.textContent=msg;
  text.dataset.mode=mode;
  text.classList.toggle('blocked',mode==='fault'||(mode==='route'&&index===end));
 }
 function choose(variant,k){
  const i=variant===route?0:1;
  current=variant.samples[k];
  $('version').value=String(i);$('version').dispatchEvent(new Event('change'));
  $('sample').value=String(k);$('sample').dispatchEvent(new Event('change'));
  if(view.dataset.sample!==current.id||view.dataset.version!==variant.id){
    mode='fault';display();text.textContent='未能定位同源姿态，停止；不替代其他图。';
  } else display();
 }
 $('cassette-next').addEventListener('click',()=>{
  if(mode!=='route'||index===end)return;
  if(!selected()){text.textContent='尚未载入当前原生网格，拒绝推进；不伪报动作。';return;}
  choose(route,++index);
 });
 $('cassette-pause').addEventListener('click',()=>{if(mode==='route'&&index<end){mode='paused';display();}});
 $('cassette-resume').addEventListener('click',()=>{if(mode==='paused'){mode='route';display();}});
 $('cassette-start').addEventListener('click',()=>{mode='route';index=0;choose(route,0);});
 $('cassette-fault').addEventListener('click',()=>{mode='fault';choose(refs,1);});
 $('cassette-reference').addEventListener('click',()=>{mode='reference';choose(refs,0);});
 $('cassette-unmatched').addEventListener('change',e=>{
  const val=$('cassette-unmatched').value;
  $('cassette-missing').textContent=val?'无匹配已验证原生姿态：'+val+'。保持画面不变。':'';
 });
 display();
})();
