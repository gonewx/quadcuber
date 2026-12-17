/* Exact 58-root inspection, never moves an original piece or invokes a hardware driver. */
(()=>{
 'use strict';
 const $=id=>document.getElementById(id), stage=$('view'), status=$('render-status'), report=$('bed-result');
 const data=JSON.parse($('payload').textContent);
 const boxes=[...document.querySelectorAll('[data-bed-cut]')], pathList=$('bed-route-parts'), select=$('bed-route');
 const low=['bedCross:-8','bedCross:8'], endpoint=['-1:MHardFace','1:MHardFace'];
 const CAM={iso:[.88,.7,1.42],front:[0,.18,1],side:[1,.14,0],top:[.001,1,.055]};
 const color={'bedCross:-8':0x007b88,'bedCross:8':0xcf550f,dual:0xdec766,focus:0xffcf27,endpoint:0xc99eea};
 const mats=new Map(), geo=new Map(), ids=new Map();
 let test,renderer,scene,fixture,camera,controls,bound,selected=null,step=0,result=null,dead=false,ready=false,queued=false,cap;
 const note=(s,error=false)=>{status.textContent=s;status.classList.toggle('error',error);};
 const need=(ok,why)=>{if(!ok)throw Error(why);};
 const rgba=x=>new Uint8Array(Array.from(atob(x),c=>c.charCodeAt(0))).buffer;
 function meshgeo(key){
  if(!geo.has(key)){
   const [p,index,n]=data.geometry[key],g=new THREE.BufferGeometry();
   g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(rgba(p)),3));
   g.setIndex(new THREE.BufferAttribute(n===4?new Uint32Array(rgba(index)):new Uint16Array(rgba(index)),1));
   g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();geo.set(key,g);
  }return geo.get(key);
 }
 function material(key,tone){
  const id=[key,tone??'base'].join('/');
  if(!mats.has(id)){
   const base=key.startsWith('0x2')?'#'+key.slice(3):'#'+(data.palette[key]??'a3b0bc');
   mats.set(id,new THREE.MeshLambertMaterial({color:tone===undefined?base:color[tone],side:THREE.DoubleSide}));
  }return mats.get(id);
 }
 const mat=p=>new THREE.Matrix4().set(p[0],p[1],p[2],p[9],p[3],p[4],p[5],p[10],p[6],p[7],p[8],p[11],0,0,0,1);
 function hold(e){
  dead=true;ready=false;stage.dataset.ready='false';stage.dataset.drawnTriangles='0';
  if(renderer)renderer.domElement.style.visibility='hidden';
  for(const c of boxes)c.disabled=true;
  select.disabled=true;$('bed-prev').disabled=true;$('bed-next').disabled=true;
  report.textContent='HOLD · 未能显示实际原厂几何，不据此报告连通验收。';
  note('HOLD｜'+(e?.message??String(e))+'。可在有本地 WebGL 的环境另验。',true);
 }
 function paint(){
  if(!renderer||dead||queued)return;
  queued=true;requestAnimationFrame(()=>{
   queued=false;
   if(dead)return;
   try{
    need(!renderer.getContext().isContextLost(),'WebGL 上下文丢失');
    renderer.render(scene,camera);
    const tris=renderer.info.render.triangles;
    need(tris>0,'没有实际几何进入画布');
    stage.dataset.camera=camera.position.toArray().map(x=>x.toFixed(6)).join(',');
    stage.dataset.drawnTriangles=String(tris);stage.dataset.ready='true';
    if(!ready){ready=true;for(const c of boxes)c.disabled=false;present(false);note('已准备原厂几何。可拖动视角；图删低横不会移动零件。');}
   }catch(e){hold(e);}
  });
 }
 function fit(name){
  if(dead||!bound)return;
  const half=Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(1,camera.aspect));
  const dist=bound.radius/Math.sin(half)*1.15;
  controls.target.copy(bound.center);
  camera.position.copy(bound.center).addScaledVector(new THREE.Vector3(...CAM[name]).normalize(),dist);
  camera.near=Math.max(.05,bound.radius/720);camera.far=Math.max(camera.near+100,dist*16);
  camera.updateProjectionMatrix();cap=dist*5;controls.minDistance=bound.radius*.13;controls.maxDistance=cap;
  controls.update();paint();
 }
 function resize(){
  if(!renderer||dead)return;
  const r=stage.getBoundingClientRect();
  if(r.width<2||r.height<2)return;
  renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();paint();
 }
 const mm=k=>k===low[0]?'Z−8 mm':'Z+8 mm';
 function present(rebuild){
  if(dead||!result)return;
  if(rebuild){
   select.replaceChildren(...result.routes.map(r=>new Option('经过 '+mm(r.cross),r.cross)));
   if(!result.routes.some(r=>r.cross===selected))selected=result.routes[0]?.cross??null;
   if(selected)select.value=selected;
  }
  select.disabled=!ready||result.routes.length===0;
  const route=result.routes.find(r=>r.cross===selected)?.path??[], active=route[step];
  const covered=result.routes.map(r=>new Set(r.path));
  const presentIDs=new Set(result.visible);
  for(const [key,x] of ids){
   x.group.visible=presentIDs.has(key);
   const routes=result.routes.filter((_,i)=>covered[i].has(key));
   const tone=key===active?'focus':endpoint.includes(key)?'endpoint':routes.length===2?'dual':routes[0]?.cross;
   for(const slot of x.meshes)slot.mesh.material=material(slot.color,tone);
  }
  if(result.connected){
   const n=result.routes.length;
   report.textContent=(n===2?'图连通 · 两根低横各有真路径':'图连通 · 仅余 '+mm(result.routes[0].cross)+' 的路径')
    +'。当前显示 '+result.visible.length+' 个原位零件。';
  }else{
   report.textContent='图断开 · 两根低横均排除，左右夹在不同连接分区。仅按图论判断，不是失效载荷。';
  }
  stage.dataset.cuts=result.cuts.join(',');stage.dataset.graphConnected=String(result.connected);
  stage.dataset.visibleNativeParts=String(result.visible.length);
  stage.dataset.activePart=active??'';
  $('bed-prev').disabled=!ready||step<=0||!route.length;
  $('bed-next').disabled=!ready||!route.length||step>=route.length-1;
  $('bed-step').textContent=active?('第 '+(step+1)+' / '+route.length+' 件：'+active+' · 原厂 '+data.roots[active].part):'无完整销孔路径。';
  pathList.replaceChildren(...route.map((id,i)=>{
   const li=document.createElement('li');li.textContent=id+' · '+data.roots[id].part;
   if(i===step)li.setAttribute('aria-current','true');
   return li;
  }));
  paint();
 }
 function switches(){
  if(!ready||dead)return;
  try{
   const changed=test.view(boxes.filter(x=>x.checked).map(x=>x.dataset.bedCut));
   result=changed;step=0;present(true);
  }catch(e){hold(e);}
 }
 function create(){
  test=createBedGraph(data);
  result=test.view([]);selected=low[0];
  $('families').hidden=true;$('omission-note').hidden=true;
  $('model-title').textContent='左上夹、两根低横、右上夹';
  $('status-badge').textContent='HOLD · 58件局部';
  stage.dataset.fixtureSourceSha256=data.bedSHA256;
  for(const [name,v] of data.credits){
   const item=document.createElement('li');item.textContent=name+' · '+v.join(' · ');$('bed-credits').append(item);
  }
  renderer=new THREE.WebGLRenderer({alpha:false,antialias:true});
  renderer.setPixelRatio(Math.min(1.6,window.devicePixelRatio||1));
  renderer.domElement.setAttribute('aria-label','58件原厂双侧共床网格');
  stage.append(renderer.domElement);
  renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();hold(Error('WebGL 上下文丢失'));});
  scene=new THREE.Scene();scene.background=new THREE.Color('#e8eff3');
  scene.add(new THREE.HemisphereLight(0xffffff,0x8797a2,2.3));
  const lum=new THREE.DirectionalLight(0xffffff,1.4);lum.position.set(.8,1.3,1.2);scene.add(lum);
  fixture=new THREE.Group();fixture.scale.setScalar(.4);scene.add(fixture); // X/Y/Z stayed the frozen engineering frame; Y is up.
  for(const [k,v] of Object.entries(data.roots)){
   const group=new THREE.Group(),meshes=[];
   for(const [gid,c,rows] of v.draw){
    const mesh=new THREE.InstancedMesh(meshgeo(gid),material(c),rows.length);
    rows.forEach((r,i)=>mesh.setMatrixAt(i,mat(r)));
    mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingBox();mesh.computeBoundingSphere();
    group.add(mesh);meshes.push({mesh,color:c});
   }
   need(meshes.length>0,'原厂几何缺件 '+k);
   group.name=k;fixture.add(group);ids.set(k,{group,meshes});
  }
  fixture.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(fixture);
  need(!box.isEmpty(),'真实网格空');
  bound=box.getBoundingSphere(new THREE.Sphere());
  camera=new THREE.PerspectiveCamera(34,1,.28,20000);
  controls=new OrbitControls(camera,renderer.domElement);
  controls.enableDamping=false;controls.addEventListener('change',paint);
  for(const btn of document.querySelectorAll('button[data-camera]'))btn.addEventListener('click',()=>fit(btn.dataset.camera));
  const zoom=n=>{
   if(!ready||dead)return;
   const v=camera.position.clone().sub(controls.target);v.setLength(Math.max(controls.minDistance,Math.min(cap,v.length()*n)));
   camera.position.copy(controls.target).add(v);controls.update();paint();
  };
  $('zoom-in').addEventListener('click',()=>zoom(.82));$('zoom-out').addEventListener('click',()=>zoom(1.22));
  $('reset').textContent='复位视角';
  $('reset').addEventListener('click',()=>fit('iso'));
  $('full').addEventListener('click',()=>stage.requestFullscreen?.().catch(()=>note('本机未启用全屏。')));
  for(const c of boxes)c.addEventListener('change',switches);
  select.addEventListener('change',()=>{
   if(!ready||dead||!result.routes.some(r=>r.cross===select.value))return;
   selected=select.value;step=0;present(false);
  });
  $('bed-next').addEventListener('click',()=>{
   const n=result.routes.find(r=>r.cross===selected)?.path.length??0;
   if(ready&&step+1<n){step++;present(false);}
  });
  $('bed-prev').addEventListener('click',()=>{if(ready&&step>0){step--;present(false);}});
  new ResizeObserver(resize).observe(stage);
  present(true);resize();fit('iso');
 }
 try{create();}catch(e){hold(e);}
})();
