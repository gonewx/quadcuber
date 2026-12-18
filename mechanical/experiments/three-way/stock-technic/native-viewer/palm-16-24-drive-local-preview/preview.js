/* Same-revision true tooth samples and disconnected bench references. No actuator. */
const nativePalmDrive=(()=>{
 'use strict';
 const ids=['A16','B16','C24','rack'];
 const noteIds=['bench-q24','bearing-reject-q025'];
 function sample(data,i){
  if(!Number.isInteger(i)||i<0||i>192||data.stages.length!==193)return null;
  const t=data.stages[i];
  return t.qMicrometres===250*i&&Object.keys(t.groups).join('|')===ids.join('|')?t:null;
 }
 function reference(data,k){
  if(!noteIds.includes(k))return null;
  return data.references.find(r=>r.key===k)??null;
 }
 function platform(THREE,data){
  const geomCache=new Map(),matCache=new Map();
  const bytes=s=>Uint8Array.from(atob(s),v=>v.charCodeAt(0)).buffer;
  const geometry=i=>{
   if(!geomCache.has(i)){
    const [p,c,n]=data.geometry[i],g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(bytes(p)),3));
    g.setIndex(new THREE.BufferAttribute(n===4?new Uint32Array(bytes(c)):new Uint16Array(bytes(c)),1));
    g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();geomCache.set(i,g);
   }return geomCache.get(i);
  };
  const color=c=>{
   if(!matCache.has(c))matCache.set(c,new THREE.MeshLambertMaterial({color:'#'+(data.palette[c]??'9aaab8'),side:THREE.DoubleSide}));
   return matCache.get(c);
  };
  const setRM=(m,r,t)=>m.set(r[0],r[1],r[2],t[0],r[3],r[4],r[5],t[1],r[6],r[7],r[8],t[2],0,0,0,1);
  const slot=(m,r)=>setRM(m,r.slice(0,9),r.slice(9));
  const base=new THREE.Matrix4();
  function nativeRoot(k){
   const root=new THREE.Group();root.name=k;
   const part=new THREE.Group();part.scale.setScalar(.4);root.add(part);
   for(const [p,c,xforms] of data.models[k].groups){
    const mesh=new THREE.InstancedMesh(geometry(p),color(c),xforms.length);
    xforms.forEach((r,i)=>mesh.setMatrixAt(i,slot(base,r)));
    mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingBox();mesh.computeBoundingSphere();
    part.add(mesh);
   }
   if(!part.children.length)throw Error('原厂实例为空 '+k);
   root.matrixAutoUpdate=false;
   return root;
  }
  function rig(first){
   const frame=new THREE.Group(), parts=new Map();
   const keys=Object.keys(first.groups);
   for(const k of keys){const p=nativeRoot(k);parts.set(k,p);frame.add(p);}
   function apply(next){
    if(Object.keys(next.groups).join('|')!==keys.join('|'))throw Error('两工位不得跨模型换根');
    for(const [k,g] of parts){
     const x=next.groups[k];setRM(g.matrix,x.rotationRowMajor,x.positionMm);
     g.matrixWorldNeedsUpdate=true;
    }
    frame.updateMatrixWorld(true);
   }
   apply(first);return Object.freeze({frame,parts,apply});
  }
  return {rig};
 }
 return {sample,reference,platform};
})();
if(typeof module!=='undefined')module.exports=nativePalmDrive;
else(()=>{
 'use strict';
 const $=id=>document.getElementById(id);
 const data=JSON.parse($('payload').textContent), stock=nativePalmDrive.platform(THREE,data);
 const leftView=$('tooth-view'),rightView=$('bench-view');
 const stateL=$('tooth-note'),stateR=$('bench-note'),select=$('bench-case');
 let left,right,rig,dead=false,cur=0,refID=select.value;
 function hold(error){
  dead=true;
  for(const n of ['tooth-reset','tooth-next','tooth-prev','bench-reset','bench-case'])$(n).disabled=true;
  stateL.textContent='HOLD｜'+(error?.message??String(error))+'；保留上一个已确认的数字站。';
  if(left)left.canvas.style.visibility='hidden';
  if(right)right.canvas.style.visibility='hidden';
 }
 function panel(host){
  const renderer=new THREE.WebGLRenderer({alpha:false,antialias:true});
  renderer.setPixelRatio(Math.min(1.6,window.devicePixelRatio||1));
  const canvas=renderer.domElement;host.append(canvas);canvas.setAttribute('aria-label',host.getAttribute('aria-label'));
  const scene=new THREE.Scene();scene.background=new THREE.Color('#e8eff3');
  const s=new THREE.DirectionalLight(0xffffff,1.55);s.position.set(1,1.4,1.3);
  scene.add(new THREE.HemisphereLight(0xffffff,0x828f99,2.2),s);
  const camera=new THREE.PerspectiveCamera(36,1,.08,15000),controls=new OrbitControls(camera,canvas);
  controls.enableDamping=false;
  let current,bound,queued=false;
  function draw(){
   if(dead||renderer.getContext().isContextLost())throw Error('本地 WebGL 未就绪');
   renderer.render(scene,camera);
   if(renderer.info.render.triangles<1)throw Error('没有绘制原厂几何');
   host.dataset.camera=JSON.stringify(camera.position.toArray());
   host.dataset.triangles=String(renderer.info.render.triangles);
  }
  function schedule(){
   if(dead||queued||!current)return;
   queued=true;requestAnimationFrame(()=>{queued=false;if(!dead)try{draw();}catch(e){hold(e);}});
  }
  function size(){
   if(dead)return;
   const r=host.getBoundingClientRect();if(r.width<=1||r.height<=1)return;
   renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();schedule();
  }
  function fit(){
   if(!bound)return;
   const angle=Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect,1));
   const ref=bound.radius/Math.sin(angle)*1.15;
   controls.target.copy(bound.center);camera.position.copy(bound.center).addScaledVector(new THREE.Vector3(.95,.9,1.35).normalize(),ref);
   controls.minDistance=bound.radius*.14;controls.maxDistance=ref*8;controls.update();
  }
  function install(g,boundGroup){
   const saved=current;size();
   try{
    if(saved)scene.remove(saved);
    current=g;scene.add(g);
    if(boundGroup){
     const box=new THREE.Box3().setFromObject(boundGroup);
     if(box.isEmpty())throw Error('原厂模型边界为空');
     bound=box.getBoundingSphere(new THREE.Sphere());fit();
    }
    draw();
   }catch(e){scene.remove(g);if(saved){current=saved;scene.add(saved);}throw e;}
  }
  controls.addEventListener('change',schedule);new ResizeObserver(size).observe(host);
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();hold(Error('WebGL 上下文丢失'));});
  return {canvas,draw,fit,install,schedule};
 }
 function label(){
  const s=nativePalmDrive.sample(data,cur);
  leftView.dataset.station=String(cur);leftView.dataset.poseSHA256=s.placementSHA256;
  $('tooth-offset').textContent=(s.qMicrometres/1000).toFixed(2)+' mm · '+(cur+1)+'／193';
  $('tooth-prev').disabled=dead||cur<=0;$('tooth-next').disabled=dead||cur>=192;
 }
 function tooth(delta){
  if(dead||![1,-1].includes(delta))return;
  const next=nativePalmDrive.sample(data,cur+delta), prev=nativePalmDrive.sample(data,cur);
  if(!next)return;
  try{
   rig.apply(next);left.draw();
   cur+=delta;label();stateL.textContent='HOLD · 仅比较此站齿面。代理轴／实际舵机／带载均未核。';
  }catch(e){try{rig.apply(prev);left.draw();}catch(_){/* discard drawing */}hold(e);}
 }
 function compare(k){
  if(dead)return;
  const e=nativePalmDrive.reference(data,k);
  if(!e){select.value=refID;return;}
  try{
   const x=stock.rig(e.stage);
   for(const t of Object.values(e.witnesses)){
    const m=new THREE.Mesh(new THREE.SphereGeometry(.38,12,6),new THREE.MeshBasicMaterial({color:0xf3282d}));
    m.position.fromArray(t);m.name='original CAD witness marker only';x.frame.add(m);
   }
   right.install(x.frame,x.frame);refID=k;
   rightView.dataset.sourceKey=k;rightView.dataset.state=e.kind;
   stateR.textContent=(e.kind==='REJECT'?'红例｜':'HOLD｜')+e.note;
   stateR.classList.toggle('reject',e.kind==='REJECT');
  }catch(e){select.value=refID;hold(e);}
 }
 try{
  const home=nativePalmDrive.sample(data,0),end=nativePalmDrive.sample(data,192);
  if(!home||!end||data.references.length!==2)throw Error('该证据未给出193个真实齿面样点');
  left=panel(leftView);right=panel(rightView);
  rig=stock.rig(home);
  const fitGeometry=new THREE.Group();
  fitGeometry.add(stock.rig(home).frame,stock.rig(end).frame); // bounds only, never added to scene
  left.install(rig.frame,fitGeometry);
  compare(refID);if(dead)return;
  stateL.textContent='HOLD · 只有 193 个齿面样点。B轴、轴孔与舵机外壳不在左窗。';
  $('tooth-reset').disabled=$('bench-reset').disabled=select.disabled=false;
  label();
  $('tooth-next').addEventListener('click',()=>tooth(1));$('tooth-prev').addEventListener('click',()=>tooth(-1));
  $('tooth-reset').addEventListener('click',()=>{left.fit();left.schedule();});
  $('bench-reset').addEventListener('click',()=>{right.fit();right.schedule();});
  select.addEventListener('change',()=>compare(select.value));
  for(const [n,l] of data.credits){
   const li=document.createElement('li');li.textContent=n+' · '+l.join(' · ');$('credits').append(li);
  }
 }catch(e){hold(e);}
})();
