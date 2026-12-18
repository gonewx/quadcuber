/* Local four-arm references, no new mechanical interpolation, solver, or IO. */
const observe11478=(()=>{
 'use strict';
 const need=(ok,reason)=>{if(!ok)throw Error(reason);};
 const known=['oem-11478-close.ldr','oem-11478-open8.ldr','oem-11478-open8-roll45-reject.ldr',
  'oem-11478-open8-axial10-park.ldr','oem-11478-open12p5-park.ldr'];
 const choose=(data,k)=>{
  if(!known.includes(k)||data.frames.map(f=>f.key).join('|')!==known.join('|'))return null;
  const f=data.frames.find(f=>f.key===k);
  return f&&Object.keys(f.roots).length===10 ? f:null;
 };
 function cube(THREE,translucent=false){
  const group=new THREE.Group(),edge=56,half=edge/2,p=edge/3,gap=.64;
  const body=new THREE.MeshLambertMaterial({color:0x1a1d22,
    transparent:translucent,opacity:translucent?.17:1,depthWrite:!translucent});
  const inks=[0xefa021,0xbf3440,0xf4d82f,0xf2ebdf,0x235bba,0x1ca56b].map(color=>new THREE.MeshLambertMaterial(
    {color, side:THREE.DoubleSide,transparent:translucent,opacity:translucent?.42:1,depthWrite:!translucent}));
  const front=new THREE.Vector3(0,0,1);
  let cubies=0,stickers=0;
  for(const a of [-1,0,1])for(const b of [-1,0,1])for(const c of [-1,0,1]){
   const q=[a,b,c];if(q.every(x=>x===0))continue;
   const lo=q.map(x=>x*p-p/2+(x===-1?.06:gap/2));
   const hi=q.map(x=>x*p+p/2-(x===1?.06:gap/2));
   const span=hi.map((v,i)=>v-lo[i]),mid=hi.map((v,i)=>(v+lo[i])/2);
   const piece=new THREE.Mesh(new THREE.BoxGeometry(...span),body);
   piece.position.fromArray(mid);
   piece.name='cubie:'+[a,b,c].join(',');
   group.add(piece);cubies++;
   for(let i=0;i<3;i++){
    if(!q[i])continue;
    // UV directions need to follow the constructed plane, not a guessed color band.
    const widths=i===0?[span[2],span[1]]:i===1?[span[0],span[2]]:[span[0],span[1]];
    const real=new THREE.Mesh(new THREE.PlaneGeometry(widths[0]-1.8,widths[1]-1.8),inks[2*i+(q[i]>0?1:0)]);
    const pos=mid.slice();pos[i]=q[i]*half;
    const target=[0,0,0];target[i]=q[i];
    real.position.fromArray(pos);
    real.quaternion.setFromUnitVectors(front,new THREE.Vector3(...target));
    real.name='sticker:'+q.join(',')+':'+i;
    group.add(real);stickers++;
   }
  }
  need(cubies===26&&stickers===54,'3×3外形个数不符');
  const box=new THREE.Box3().setFromObject(group);
  need(box.getSize(new THREE.Vector3()).toArray().every(x=>Math.abs(x-56)<1e-7),'56 mm精准指标不符');
  group.userData={previewOnly:true,cubies,stickers,edgeMm:edge};
  return group;
 }
 function stocked(THREE,data){
  const gc=new Map(),mc=new Map();
  const buf=s=>Uint8Array.from(atob(s),v=>v.charCodeAt(0)).buffer;
  const geom=i=>{
   if(!gc.has(i)){
    const [pos,index,n]=data.geometry[i],g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(buf(pos)),3));
    g.setIndex(new THREE.BufferAttribute(n===4?new Uint32Array(buf(index)):new Uint16Array(buf(index)),1));
    g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();gc.set(i,g);
   }return gc.get(i);
  };
  const tint=id=>{
   if(!mc.has(id)){
    const raw=id.startsWith('0x2')?id.slice(3):(data.palette[id]??'92a0ac');
    mc.set(id,new THREE.MeshLambertMaterial({color:'#'+raw,side:THREE.DoubleSide}));
   }return mc.get(id);
  };
  const transform=r=>new THREE.Matrix4().set(r[0],r[1],r[2],r[9],r[3],r[4],r[5],r[10],r[6],r[7],r[8],r[11],0,0,0,1);
  function native(groups,expected){
   const body=new THREE.Group();body.scale.setScalar(.4);body.rotation.x=Math.PI; // native LDraw → same RH y-up render
   let count=0;
   for(const [g,color,slots] of groups){
    const m=new THREE.InstancedMesh(geom(g),tint(color),slots.length);
    slots.forEach((slot,i)=>m.setMatrixAt(i,transform(slot)));
    m.instanceMatrix.needsUpdate=true;m.computeBoundingBox();m.computeBoundingSphere();
    count+=slots.length;body.add(m);
   }
   need(count>=expected&&count>0,'缺少可核的真几何槽');
   return body;
  }
  return {native};
 }
 return Object.freeze({choose,cube,stocked});
})();
if(typeof module!=='undefined')module.exports=observe11478;
else(()=>{
 'use strict';
 const $=id=>document.getElementById(id),payload=JSON.parse($('payload').textContent);
 const {choose,cube,stocked}=observe11478;
 const native=stocked(THREE,payload);
 const select=$('jaw-pose'), which=$('ref-kind'), leftView=$('jaw-view'),rightView=$('ref-view');
 const localState=$('jaw-state'),refState=$('ref-state');
 const opts=[select,which,$('jaw-reset'),$('ref-reset'),$('jaw-cube')];
 const ready=(x,m)=>{if(!x)throw Error(m);};
 let left,right,last=select.value,rightName=which.value,inactive=false;
 const rows=new Map(),references=new Map();
 const stageCaps=['cube','baseline'];
 function halt(e){
  inactive=true;for(const o of opts)o.disabled=true;
  localState.textContent='HOLD｜'+(e?.message??String(e))+'。没有提交新的姿态，需重新打开本机页面。';
  leftView.dataset.ready='false';rightView.dataset.ready='false';
  if(left)left.canvas.style.visibility='hidden';if(right)right.canvas.style.visibility='hidden';
 }
 function panel(node){
  const renderer=new THREE.WebGLRenderer({alpha:false,antialias:true});
  renderer.setPixelRatio(Math.min(1.55,window.devicePixelRatio||1));
  const canvas=renderer.domElement;node.append(canvas);canvas.setAttribute('aria-label',node.getAttribute('aria-label'));
  const scene=new THREE.Scene();scene.background=new THREE.Color('#e8eff3');
  const sun=new THREE.DirectionalLight(0xffffff,1.45);sun.position.set(1,1.4,1.3);
  scene.add(new THREE.HemisphereLight(0xffffff,0x7d8892,2.25),sun);
  const camera=new THREE.PerspectiveCamera(36,1,.08,18000);
  const controls=new OrbitControls(camera,canvas);controls.enableDamping=false;
  let current,bound,scheduled=false;
  function paint(){
   ready(!inactive&&!renderer.getContext().isContextLost(),'WebGL 已丢失');
   renderer.render(scene,camera);
   ready(renderer.info.render.triangles>0,'该视窗没有可核的绘制三角面');
   node.dataset.triangles=String(renderer.info.render.triangles);
   node.dataset.camera=JSON.stringify(camera.position.toArray());
  }
  function request(){
   if(scheduled||inactive||!current)return;
   scheduled=true;requestAnimationFrame(()=>{
    scheduled=false;if(inactive)return;
    try{paint();}catch(e){halt(e);}
   });
  }
  function size(){
   if(inactive)return;const rect=node.getBoundingClientRect();
   if(rect.width<2||rect.height<2)return;
   renderer.setSize(rect.width,rect.height,false);
   camera.aspect=rect.width/rect.height;camera.updateProjectionMatrix();request();
  }
  function fit(){
   const half=Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect,1)),d=bound.radius/Math.sin(half)*1.17;
   controls.target.copy(bound.center);
   camera.position.copy(bound.center).addScaledVector(new THREE.Vector3(1,.8,1.4).normalize(),d);
   controls.minDistance=bound.radius*.13;controls.maxDistance=d*8;controls.update();
  }
  function attach(group,reset){
   const was=current;size();
   try{
    if(was)scene.remove(was);
    current=group;scene.add(current);current.updateMatrixWorld(true);
    if(reset){
     const box=new THREE.Box3().setFromObject(current);
     ready(!box.isEmpty(),'未取得真实几何范围');bound=box.getBoundingSphere(new THREE.Sphere());fit();
    }
    paint();
   }catch(e){
    scene.remove(group);if(was){current=was;scene.add(was);}throw e;
   }
  }
  controls.addEventListener('change',request);
  new ResizeObserver(size).observe(node);
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();halt(Error('WebGL 已丢失'));});
  return {canvas,attach,fit,request,paint,position:()=>camera.position.toArray()};
 }
 function redMarker(){
  const m=new THREE.Mesh(new THREE.SphereGeometry(.68,12,8),new THREE.MeshBasicMaterial({color:0xf32436}));
  const [x,y,z]=payload.witness.sourcePointMm;
  m.position.set(x,-y,-z);m.name='analytic witness only';
  return m;
 }
 function module(frame){
  if(!rows.has(frame.key)){
   const g=new THREE.Group();
   const model=native.native(frame.groups,10),c=cube(THREE,true);
   g.add(model,c);c.visible=$('jaw-cube').checked;
   if(frame.status==='REJECT'){g.add(redMarker());}
   rows.set(frame.key,{g,c});
  }
  return rows.get(frame.key);
 }
 function chooseLeft(k){
  if(inactive)return;
  const f=choose(payload,k);
  if(!f){
   select.value=last;
   localState.textContent='HOLD · 该来源没有同版姿态，不切换。';
   return;
  }
  try{
   const entry=module(f);entry.c.visible=$('jaw-cube').checked;
   left.attach(entry.g,!leftView.dataset.pose);
   last=k;leftView.dataset.pose=k;leftView.dataset.flag=f.status;
   localState.textContent=(f.status==='REJECT'?'拒绝｜':'HOLD｜')+f.note+'。不驱动，不播放经过该点。';
   localState.classList.toggle('reject',f.status==='REJECT');
  }catch(e){select.value=last;halt(e);}
 }
 function chooseRight(k){
  if(inactive)return;
  if(!stageCaps.includes(k)){which.value=rightName;return;}
  try{
   if(!references.has(k))references.set(k,k==='cube'?cube(THREE):native.native(payload.baseline.groups,886));
   right.attach(references.get(k),true);
   rightName=k;rightView.dataset.reference=k;
   refState.textContent=k==='cube'?'56 mm 是尺寸准确的26块／54贴纸数字模型，不是实物扫描；仅独立转相机。':
     '旧四臂 899 搭建基线中的886个原厂网格；明确不画4近似舵机、8名义胎和1个许可未闭依赖件。不装左边新夹头。';
  }catch(e){which.value=rightName;halt(e);}
 }
 try{
  ready(payload.cubeEdgeMm===56&&payload.baseline.instances===886&&payload.frames.length===5,'源试件或参考不匹配');
  left=panel(leftView);right=panel(rightView);
  chooseLeft(last);chooseRight(rightName);
  if(inactive)return;
  for(const o of opts)o.disabled=false;
  leftView.dataset.ready='true';rightView.dataset.ready='true';
  select.addEventListener('change',()=>chooseLeft(select.value));
  which.addEventListener('change',()=>chooseRight(which.value));
  $('jaw-reset').addEventListener('click',()=>{left.fit();left.request();});
  $('ref-reset').addEventListener('click',()=>{right.fit();right.request();});
  $('jaw-cube').addEventListener('change',()=>{rows.get(last).c.visible=$('jaw-cube').checked;left.request();});
  for(const [p,c] of payload.credits){
   const li=document.createElement('li');li.textContent=p+' · '+c.join(' · ');$('credits').append(li);
  }
 }catch(e){halt(e);}
})();
