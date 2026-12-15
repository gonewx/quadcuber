(() => {
'use strict';
const registry=new Map();
window.QUADCUBER_3D=Object.freeze({register(s){if(!s?.id||registry.has(s.id))throw Error('Invalid scene');registry.set(s.id,s);}});
document.addEventListener('DOMContentLoaded',()=>{
const $=id=>document.getElementById(id),stage=$('stage'),err=$('stage-error'),T=window.THREE;
const message=str=>{err.textContent=str;err.hidden=!str;};
if(!T){message('缺少本地 3D 资源，请先构建离线文件。');return}
let renderer;try{renderer=new T.WebGLRenderer({antialias:true,alpha:false});}catch(e){message('浏览器未启用 WebGL。');return}
renderer.setClearColor(0x0b1423); renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));stage.appendChild(renderer.domElement);
const world=new T.Scene(), camera=new T.PerspectiveCamera(42,1,1,5000);
const key=new T.DirectionalLight(0xffffff,1.95),fill=new T.DirectionalLight(0x8dbfff,1.1);
key.position.set(-150,270,160);fill.position.set(140,115,-185);world.add(new T.HemisphereLight(0xdaf3ff,0x455269,1.72),key,fill);
const assembly=new T.Group(),grid=new T.GridHelper(800,40,0x476783,0x253447);grid.position.y=-.4;world.add(assembly,grid);
const twinWorld=new T.Scene(),twinAssembly=new T.Group();
twinWorld.add(twinAssembly,grid.clone(),key.clone(),fill.clone(),new T.HemisphereLight(0xdaf3ff,0x455269,1.72));
let scene=null,action=null,frames=[],rig=null,externalRun=false,comparisonBase=null,twin=null;
let time=0,previousTick=0,playback=0,playing=false;
let target=new T.Vector3(),radius=240,defaultRadius=240,yaw=.65,pitch=.40;
const axis={x:new T.Vector3(1,0,0),y:new T.Vector3(0,1,0),z:new T.Vector3(0,0,1)};
const deg=Math.PI/180,isVec3=a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite);
const vec=(a,fallback=[0,0,0])=>new T.Vector3(...(isVec3(a)?a:fallback));
const quat=a=>new T.Quaternion(...(Array.isArray(a)&&a.length===4&&a.every(Number.isFinite)?a:[0,0,0,1])).normalize();
let renderFrame=0, viewWidth=1, viewHeight=1;
function render(){camera.position.set(target.x+radius*Math.cos(pitch)*Math.sin(yaw),target.y+radius*Math.sin(pitch),target.z+radius*Math.cos(pitch)*Math.cos(yaw));camera.lookAt(target);stage.dataset.camera=JSON.stringify(camera.position.toArray());if(!renderFrame)renderFrame=requestAnimationFrame(()=>{
 renderFrame=0;
 const w=viewWidth,h=viewHeight, stacked=w<600;
 $('compare-legend').hidden=!twin;$('compare-legend').dataset.stacked=String(stacked);
 if(!twin){
  renderer.setScissorTest(false);renderer.setViewport(0,0,w,h);
  camera.aspect=w/h;camera.updateProjectionMatrix();renderer.render(world,camera);return;
 }
 renderer.setScissorTest(true);
 const panels=stacked?[[0,h/2,w,h/2,twinWorld],[0,0,w,h/2,world]]:[[0,0,w/2,h,twinWorld],[w/2,0,w/2,h,world]];
 for(const [x,y,a,b,model] of panels){renderer.setScissor(x,y,a,b);renderer.setViewport(x,y,a,b);
  camera.aspect=a/b;camera.updateProjectionMatrix();renderer.render(model,camera);}
 renderer.setScissorTest(false);
 });}
function resize(){const {width,height}=stage.getBoundingClientRect();if(!width||!height)return;viewWidth=width;viewHeight=height;renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();render();}
function fit(){if(comparisonBase){focusComparison();return;}if(rig)for(const a of rig.batches)a.instances.boundingBox=null;const box=new T.Box3().setFromObject(assembly);target=box.isEmpty()?new T.Vector3(0,28,0):box.getCenter(new T.Vector3());const s=box.isEmpty()?100:box.getSize(new T.Vector3()).length();defaultRadius=Math.max(80,s*.82/Math.min(1,camera.aspect));radius=defaultRadius;yaw=.65;pitch=.4;render();}
function zoom(factor){radius=Math.max(defaultRadius*.20,Math.min(defaultRadius*4,radius*factor));render();}
const geometryCache=new WeakMap(),materials=new Map();
const proxy=new T.MeshStandardMaterial({color:0xff9e59,transparent:true,opacity:.32,roughness:.8,depthWrite:false});
const cubeBody=new T.MeshStandardMaterial({color:0x141922,roughness:.78});
const palette={0:0x181e24,1:0x1673c8,2:0x238248,4:0xc93131,7:0xa2a4a1,8:0x646973,14:0xf7ce42,15:0xf5f3ed,16:0xa9b4c6,19:0xe7bf86,25:0xff8b35,71:0xacb4bb,72:0x5e6268};
function material(color){const c=typeof color==='string'&&/^#[\da-f]{6}$/i.test(color)?color:palette[color]??0xa9b4c6;if(!materials.has(c))materials.set(c,new T.MeshStandardMaterial({color:c,roughness:.74,metalness:.04,side:T.DoubleSide}));return materials.get(c);}
function assetFor(node){const name=String(node.meshId??node.partId??'').toLowerCase();if(!name)return null;const k=name.replace(/\.dat$/,'');for(const dict of [scene.meshes,window.QUADCUBER_MESHES]){const a=dict&&(dict[k]||dict[name]||dict[k+'.dat']);if(a?.positions?.length>=9&&a.positions.length%9===0)return a;}return null;}
function geom(a){if(geometryCache.has(a))return geometryCache.get(a);const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(a.positions),3));if(a.normals?.length===a.positions.length)g.setAttribute('normal',new T.BufferAttribute(new Float32Array(a.normals),3));else g.computeVertexNormals();g.computeBoundingBox();geometryCache.set(a,g);return g;}
const stickerAxes={
  U:[[1,0,0],[0,0,-1]],R:[[0,0,-1],[0,1,0]],F:[[1,0,0],[0,1,0]],
  D:[[1,0,0],[0,0,1]],L:[[0,0,1],[0,1,0]],B:[[-1,0,0],[0,1,0]]
};
const faceOrder='URFDLB';
const stickerColors={U:'#f3f5f3',R:'#e03735',F:'#2db060',D:'#ffe154',L:'#ff9a39',B:'#327ce0'};
const faceForAxis={x:['L','R'],y:['D','U'],z:['B','F']};
function faceletIndex(face,p){const [right,up]=stickerAxes[face],dot=a=>p.x*a[0]+p.y*a[1]+p.z*a[2];return faceOrder.indexOf(face)*9+(1-dot(up))*3+1+dot(right);}
const movesMap={R:['x',1],L:['x',-1],U:['y',1],D:['y',-1],F:['z',1],B:['z',-1]};
function makeCube(size,disposable){
 const holder=new T.Group(),bits=[],spacing=size/3,body=new T.BoxGeometry(spacing*.975,spacing*.975,spacing*.975),st=new T.PlaneGeometry(spacing*.84,spacing*.84);
 disposable.push(body,st);
 const surface=[['x',1,'#e03735'],['x',-1,'#ff9a39'],['y',1,'#f3f5f3'],['y',-1,'#ffe154'],['z',1,'#2db060'],['z',-1,'#327ce0']];
 for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){if(!x&&!y&&!z)continue;const group=new T.Group(),home=new T.Vector3(x,y,z);const stickers=[];group.add(new T.Mesh(body,cubeBody));for(const [name,side,color] of surface)if(home[name]===side){const mesh=new T.Mesh(st,material(color)),normal=axis[name].clone().multiplyScalar(side);mesh.position.copy(normal).multiplyScalar(spacing*.492);mesh.quaternion.setFromUnitVectors(axis.z,normal);group.add(mesh);const face=faceForAxis[name][side>0?1:0];stickers.push({mesh,face,index:faceletIndex(face,home)});}holder.add(group);bits.push({group,home,stickers,p:new T.Vector3(),q:new T.Quaternion()});}
 return {holder,bits,spacing};
}
function updateCube(a,b,p,model=scene,drawing=rig){
 const spec=v=>v?.cube&&typeof v.cube==='object'?v.cube:{};
 const before=spec(a),after=spec(b),now=p===1?after:before,fallback=model.cubeCenter??[0,28,0];
 const {holder,bits,spacing}=drawing.cube;
 holder.position.copy(vec(before.position,fallback).lerp(vec(after.position,fallback),p));holder.quaternion.copy(quat(before.quaternion).slerp(quat(after.quaternion),p));
 const A=before.turn,B=after.turn,moves=Array.isArray(now.moves)?now.moves:[];
 let active=now.turn;
 if(p<1&&JSON.stringify(before.moves??[])===JSON.stringify(after.moves??[])&&(!A||!B||(A.axis===B.axis&&A.side===B.side))&&(A||B))active={...(A??B),degrees:(Number(A?.degrees)||0)*(1-p)+(Number(B?.degrees)||0)*p};
 const prior=before.moves??[],later=after.moves??[];
 if(p<1&&A&&!B&&later.length===prior.length+1&&prior.every((m,i)=>m===later[i])){
  const tok=String(later.at(-1)).match(/^([RLUDFB])([2']?)$/);
  if(tok){const [name,side]=movesMap[tok[1]];let end=-side*(tok[2]==='2'?180:tok[2]==="'"?-90:90);
   if(name===A.axis&&side===A.side){while(end-A.degrees>180)end-=360;while(end-A.degrees < -180)end+=360;active={...A,degrees:A.degrees*(1-p)+end*p};}
  }
 }
 for(const bit of bits){
   bit.p.copy(bit.home);bit.q.identity();
   for(const {mesh,face,index} of bit.stickers) mesh.material=material(stickerColors[now.facelets?.[index]]??stickerColors[face]);
 }
 const apply=(name,side,angle,snap)=>{if(!axis[name]||![-1,1].includes(side)||!Number.isFinite(angle))return;const q=new T.Quaternion().setFromAxisAngle(axis[name],angle*deg);for(const bit of bits)if(Math.abs(bit.p[name]-side)<1e-5){bit.p.applyQuaternion(q);if(snap)bit.p.round();bit.q.premultiply(q);}};
 for(const m of moves){const token=typeof m==='string'&&m.match(/^([RLUDFB])([2']?)$/);if(!token)continue;const [name,side]=movesMap[token[1]];apply(name,side,-side*(token[2]==='2'?180:token[2]==="'"?-90:90),true);}
 if(active)apply(active.axis,active.side,active.degrees,false);
 for(const bit of bits){bit.group.position.copy(bit.p).multiplyScalar(spacing);bit.group.quaternion.copy(bit.q);}
}
function teardown(){
 assembly.clear();if(rig){for(const g of rig.disposable)g.dispose();for(const a of rig.batches)a.instances.dispose();}rig=null;
 twinAssembly.clear();if(twin){for(const g of twin.rig.disposable)g.dispose();for(const a of twin.rig.batches)a.instances.dispose();}twin=null;
}
function syncInstances(drawing){
 if(!drawing)return;
 drawing.dest.updateMatrixWorld(true);
 for(const {instances,members} of drawing.batches){
  for(let i=0;i<members.length;i++)instances.setMatrixAt(i,members[i].matrixWorld);
  instances.instanceMatrix.needsUpdate=true;
 }
}
function assemble(dest=assembly){
 const byId=new Map(),groups=new Map(),missing=new Set(),verified=new Set(),approx=new Set(),disposable=[],batched=new Map();
 for(const n of scene.nodes??[]){if(!n.id||byId.has(n.id))throw Error('零件/枢轴 ID 重复或缺失');byId.set(n.id,n);groups.set(n.id,new T.Group());}
 for(const n of byId.values()){const trail=new Set([n.id]);let p=n.parent;while(p!=null){if(trail.has(p)||!byId.has(p))throw Error('无效的父节点：'+n.id);trail.add(p);p=byId.get(p).parent;}}
 for(const [id,n] of byId){const g=groups.get(id);g.position.copy(vec(n.position));g.quaternion.copy(quat(n.quaternion));(groups.get(n.parent)??dest).add(g);const a=assetFor(n),name=String(n.partId??n.meshId??id);
  if(a){
   const estimate=a.approximate===true||n.approximate===true||/^geekservo(?:\.dat)?$/i.test(name);
   const geometry=geom(a),mat=estimate?proxy:material(n.color);
   if(estimate)g.add(new T.Mesh(geometry,mat));
   else {
    const key=geometry.id+':'+mat.id;
    if(!batched.has(key))batched.set(key,{geometry,mat,members:[]});
    batched.get(key).members.push(g);
   }
   (estimate?approx:verified).add(name);
  }
  else if(isVec3(n.proxySize)&&n.proxySize.every(x=>x>0)){const g2=new T.BoxGeometry(...n.proxySize);disposable.push(g2);g.add(new T.Mesh(g2,proxy));approx.add(name);}
  else if(n.meshId||n.partId)missing.add(name);}
 const joints=(scene.joints??[]).map(j=>{if(!groups.has(j.nodeId)||!isVec3(j.axis)||!vec(j.axis).lengthSq()||!['prismatic','revolute'].includes(j.type))throw Error('无效关节：'+j.id);return {...j,direction:vec(j.axis).normalize()};});
 const batches=[];
 for(const {geometry,mat,members} of batched.values()){
   const instances=new T.InstancedMesh(geometry,mat,members.length);
   instances.instanceMatrix.setUsage(T.DynamicDrawUsage);
   instances.frustumCulled=false;dest.add(instances);batches.push({instances,members});
 }
 const cube=makeCube(56,disposable);dest.add(cube.holder);
 const drawing={byId,groups,joints,cube,disposable,missing,verified,approx,dest,batches};
 syncInstances(drawing);
 return drawing;
}
const show=(id,value)=>{const el=$(id),s=String(value??'');if(el.textContent!==s)el.textContent=s;};
const printable=v=>Array.isArray(v)?v.map(printable).join('、'):typeof v==='object'&&v!==null?(v.label??v.title??v.id??''):String(v??'');
const supported=[['four-arm','优化四臂'],['in-hand','悬空单手'],['turntable','单臂＋转台']];
function modeLabel(value){const m=scene.modes;return printable((Array.isArray(m)?m.find(v=>v?.id===value):m?.[value])??value);}
function applyDrawing(model,drawing,keys,time){
 let i=0;while(i+1<keys.length&&keys[i+1].tMs<=time)i++;
 const a=keys[i]??{tMs:0,pose:{}},b=keys[i+1]??a,p=a===b?0:Math.min(1,(time-a.tMs)/(b.tMs-a.tMs));
 for(const [id,n] of drawing.byId){const g=drawing.groups.get(id);g.position.copy(vec(n.position));g.quaternion.copy(quat(n.quaternion));}
 const actual={};
 for(const j of drawing.joints){const lo=Number(a.pose?.[j.id]??j.initial??0),hi=Number(b.pose?.[j.id]??j.initial??0),value=lo+(hi-lo)*p,g=drawing.groups.get(j.nodeId);
   if(j.type==='revolute')g.rotateOnAxis(j.direction,value*deg);else g.translateOnAxis(j.direction,value);
   actual[j.id]={position:g.position.toArray(),quaternion:g.quaternion.toArray()};}
 updateCube(a,b,p,model,drawing);syncInstances(drawing);return {i,a,actual};
}
function setTime(v){
 if(!rig)return;
 const end=frames.at(-1)?.tMs??0;time=Math.max(0,Math.min(end,Number(v)||0));
 const {i,a,actual}=applyDrawing(scene,rig,frames,time);
 stage.dataset.compareTime=comparisonBase?String(time):'';
 if(twin){
  const secondary=applyDrawing(twin.scene,twin.rig,twin.frames,time);
  show('compare-caption-old','旧版｜'+printable(secondary.a.contact));
  show('compare-caption-new','新版｜'+printable(a.contact));
 }
 stage.dataset.jointPose=JSON.stringify(actual);stage.dataset.cubePose=JSON.stringify({position:rig.cube.holder.position.toArray(),quaternion:rig.cube.holder.quaternion.toArray(),cubies:rig.cube.bits.map(bit=>bit.p.toArray())});
 $('timeline').value=String(Math.round(time));show('step',(`${frames.length?i+1:0} / ${frames.length}`));
 show('mode','模式：'+(modeLabel(a.mode??action?.mode)||'未声明'));
 show('contact','支撑 / 接触：'+(printable(a.contact??action?.contact)||'未声明'));
 const warnings=[scene.warning,action?.warning,a.warning].map(printable).filter(Boolean);
 if(rig.approx.size)warnings.push('橙色半透明几何为近似件。');if(rig.missing.size)warnings.push('缺网格：'+[...rig.missing].join('、')+'。');
 show('warning',warnings.join(' '));$('previous').disabled=externalRun||time<=0;$('next').disabled=externalRun||time>=end;render();
}
function stop(){if(playback)cancelAnimationFrame(playback);playback=0;previousTick=0;playing=false;show('play','播放');}
function run(now){if(!playing)return;if(previousTick)setTime(time+Math.min(120,now-previousTick));previousTick=now;if(time>=(frames.at(-1)?.tMs??0))stop();else playback=requestAnimationFrame(run);}
function selectAction(id){stop();action=scene.actions?.find(a=>a.id===id)??null;const keys=action?.frames??[];const ok=keys.every((k,i)=>Number.isFinite(k?.tMs)&&(i?k.tMs>keys[i-1].tMs:k.tMs===0));frames=ok?keys:[];message(ok?'':'动作时间应从 0 开始并严格递增。');$('timeline').max=String(frames.at(-1)?.tMs??0);$('play').disabled=$('timeline').disabled=frames.length<2;setTime(0);}
function selectScene(id){
 externalRun=false;comparisonBase=null;stop();teardown();scene=registry.get(id)??null;stage.dataset.compareVersion="";action=null;frames=[];stage.dataset.scheme=id;stage.dataset.jointPose='{}';
 for(const b of $('schemes').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.scheme===id));
 $('action').replaceChildren();show('scene-title',scene?.label??supported.find(k=>k[0]===id)?.[1]??id);updateComparisonControls();
 show('scene-status',scene?printable(scene.status)||'数字样机 · 尚未实物验收':'场景未载入');show('scene-note',scene?.description??'');$('scene-note').hidden=!scene?.description;
 const off=()=>{for(const k of ['action','play','next','previous','timeline'])$(k).disabled=true;};
 if(!scene){message('未找到这个方案的本地数据；请核对离线包是否完整。');off();render();return;}
 try{rig=assemble();}catch(e){message(e.message);off();render();return;}
 for(const a of scene.actions??[])$('action').appendChild(new Option(a.label??a.id,a.id));
 $('action').disabled=!(scene.actions?.length);show('assets',`网格类型：${rig.verified.size} 个零件 ID · 近似件 ${rig.approx.size} · 缺网格 ${rig.missing.size}`);
 selectAction($('action').value);fit();
 window.dispatchEvent(new CustomEvent('qc-scheme-change',{detail:{id}}));
}
for(const [id,label] of supported){const b=document.createElement('button');b.type='button';b.dataset.scheme=id;b.textContent=label;b.addEventListener('click',()=>{if(location.hash.slice(1)!==id)location.hash=id;else selectScene(id);});$('schemes').appendChild(b);}
const fromURL=()=>{const id=location.hash.slice(1);selectScene(supported.some(k=>k[0]===id)?id:'four-arm');};
window.addEventListener('hashchange',fromURL);
$('action').addEventListener('change',()=>{if(scene)selectAction($('action').value);});
$('timeline').addEventListener('input',()=>{stop();setTime($('timeline').value);});
$('next').addEventListener('click',()=>{stop();const n=frames.find(k=>k.tMs>time);if(n)setTime(n.tMs);});
$('previous').addEventListener('click',()=>{stop();const n=frames.filter(k=>k.tMs<time).at(-1);if(n)setTime(n.tMs);});
$('play').addEventListener('click',()=>{if(playing){stop();return;}if(frames.length<2)return;if(time>=frames.at(-1).tMs)setTime(0);playing=true;show('play','暂停');playback=requestAnimationFrame(run);});
$('reset-view').addEventListener('click',fit);$('zoom-in').addEventListener('click',()=>zoom(.82));$('zoom-out').addEventListener('click',()=>zoom(1/.82));
stage.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(Math.max(-200,Math.min(200,e.deltaY))*.0023));},{passive:false});
const pointers=new Map(),dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const orbit=(dx,dy)=>{yaw-=dx;pitch=Math.min(1.47,Math.max(-1.47,pitch+dy));render();};
stage.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'&&e.button!==0)return;pointers.set(e.pointerId,[e.clientX,e.clientY]);stage.setPointerCapture(e.pointerId);});
stage.addEventListener('pointermove',e=>{if(!pointers.has(e.pointerId))return;const before=pointers.get(e.pointerId),after=[e.clientX,e.clientY];pointers.set(e.pointerId,after);if(pointers.size===1){const dx=after[0]-before[0],dy=after[1]-before[1];if(e.shiftKey){const s=radius*.0018;target.add(new T.Vector3(Math.cos(yaw)*-dx*s,dy*s,-Math.sin(yaw)*-dx*s));render();}else orbit(dx*.008,dy*.008);}else{const other=[...pointers].find(([id])=>id!==e.pointerId)[1],d=dist(after,other);if(d>1)zoom(dist(before,other)/d);}});
for(const event of ['pointerup','pointercancel','lostpointercapture'])stage.addEventListener(event,e=>pointers.delete(e.pointerId));
stage.addEventListener('keydown',e=>{const keys={ArrowLeft:()=>orbit(-.1,0),ArrowRight:()=>orbit(.1,0),ArrowUp:()=>orbit(0,-.1),ArrowDown:()=>orbit(0,.1),'+':()=>zoom(.82),'=':()=>zoom(.82),'-':()=>zoom(1/.82),'0':fit};if(Object.hasOwn(keys,e.key)){e.preventDefault();keys[e.key]();}});
function updateComparisonControls(){
 const compare=(comparisonBase??scene)?.comparison;
 $('compare-panel').hidden=!compare;
 $('compare-exit').disabled=!comparisonBase||externalRun;
 for(const version of ['old','new','pair']){
  const b=$('compare-'+version);b.disabled=!compare||externalRun;
  b.setAttribute('aria-pressed',String(stage.dataset.compareVersion===version));
 }
 if(!compare){show('compare-evidence','');return;}
 const version=stage.dataset.compareVersion;
 const item=compare.evidence;
 let copy=typeof item==='string'?item:typeof item?.summary==='string'?item.summary:'';
 if(!copy&&typeof item?.description==='string')copy=item.description;
 const specific=version==='old'?item?.oldText:version==='new'?item?.newText:null;
 show('compare-evidence',[copy,specific].filter(Boolean).join(' ')||'同一路径数字对照；不得作为实物碰撞或净空验收。');
}
function focusComparison(){
 const cmp=comparisonBase?.comparison;
 target=vec(cmp?.anchor,[0,94,0]).add(new T.Vector3(43,-8,0));
 const pair=!!twin, stacked=viewWidth<600;
 const aspect=pair?(stacked?2*viewWidth/viewHeight:viewWidth/(2*viewHeight)):viewWidth/viewHeight;
 defaultRadius=radius=197*Math.max(1,.78/aspect);
 yaw=.77;pitch=.16;render();
}
function compareSwitch(version){
 const base=comparisonBase??scene, comp=base?.comparison;
 if(!base||!comp||externalRun)return;
 const source=version==='old'?comp.old:comp.fresh;
 if(!source||(version==='pair'&&!comp.old))return;
 const alreadyComparing=!!comparisonBase, oldTime=alreadyComparing?time:0, oldView=[target.clone(),radius,defaultRadius,yaw,pitch];
 const variant=(v,version)=>{
   const highlighted=new Set((version==='old'?comp.oldHighlight:v.highlight)??[]);
   return {...base,...v,nodes:(v.nodes??base.nodes).map(n=>(n.meshId||n.partId)?{...n,
    color:highlighted.has(n.id)?(version==='old'?'#f47861':'#65e7c5'):'#909fb3'}:n)};
 };
 comparisonBase=base;stop();teardown();
 if(version==='pair'){
   const old=variant(comp.old,'old');
   scene=old;
   const oldAction=old.actions?.find(a=>a.id===(old.actionId??comp.actionId))??old.actions?.[0];
   try{twin={scene:old,rig:assemble(twinAssembly),frames:oldAction?.frames??[]};}
   catch(e){message(e.message);return;}
 }
 scene=variant(source,version);
 try{rig=assemble();}catch(e){message(e.message);return;}
 $('action').replaceChildren();
 for(const a of scene.actions??[]) $('action').appendChild(new Option(a.label??a.id,a.id));
 const key=source.actionId??comp.actionId??scene.actions?.[0]?.id;
 const selected=scene.actions?.find(a=>a.id===key)?.id??scene.actions?.[0]?.id;
 $('action').value=selected??'';$('action').disabled=true;
 stage.dataset.compareVersion=version;
 show('scene-title',version==='pair'?'四臂：旧版 / 新版':source.label??base.label);updateComparisonControls();
 selectAction(selected);setTime(oldTime);
 if(alreadyComparing){[target,radius,defaultRadius,yaw,pitch]=oldView;render();}else focusComparison();
}
$('compare-pair').addEventListener('click',()=>compareSwitch('pair'));
$('compare-old').addEventListener('click',()=>compareSwitch('old'));
$('compare-new').addEventListener('click',()=>compareSwitch('new'));
$('compare-exit').addEventListener('click',()=>{if(comparisonBase)selectScene(comparisonBase.id);});
const endFrames=()=>frames.at(-1);
window.QC_VIEWPORT=Object.freeze({
 current:()=>({id:scene?.id,engine:scene?.engine??null,comparison:scene?.comparison??null}),
 useRunFrames(keys,facelets){
   if(!scene||!rig) return 0;
   if(!Array.isArray(keys)||!keys.length) return 0;
   const same=(Number(keys[0]?.tMs)===0) && keys.every((f,i)=>Number.isFinite(f?.tMs)&&(!i||f.tMs>keys[i-1].tMs));
   if(!same)throw new Error('机构帧必须从 0 开始，且时间严格递增。');
   stop();externalRun=true; action=null;updateComparisonControls();
   frames=keys.map(frame=>({...frame,cube:{...frame.cube,moves:[],facelets}}));
   $('action').disabled=$('play').disabled=$('timeline').disabled=true;
   $('timeline').max=String(endFrames().tMs);setTime(0);
   return endFrames().tMs;
 },
 at(ms){if(externalRun)setTime(ms);},
 stamp(facelets,terminal=true){
   if(!rig)return;
   const last=terminal?endFrames():frames[0];
   this.useRunFrames([{...(last??{}),tMs:0,cube:{...last?.cube,turn:undefined}}],facelets);
 },
 resumeDemo(){
   externalRun=false;
   if(comparisonBase){selectScene(comparisonBase.id);return;}
   updateComparisonControls();
   if(!scene||!rig)return;
   $('action').disabled=!(scene.actions?.length);
   selectAction($('action').value);
 }
});
new ResizeObserver(resize).observe(stage);resize();fromURL();});
})();
