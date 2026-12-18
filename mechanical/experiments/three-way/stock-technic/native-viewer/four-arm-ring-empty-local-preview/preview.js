/* Readonly ring OEM snapshot gallery; six explicit states, no interpolated or physical commands. */
const ringEmpty = (() => {
 'use strict';
 const prefix='new-ring-empty-v-stage-';
 const keys=['zero-all-closed','r-lower-only','r-upper-only','r-both-halves','both-r-and-l','both-r-and-l-mid'].map(x=>prefix+x+'.ldr');
 const arms=['R','L','F','B'], roles=['stationary','lower','upper'];
 const wingIds=arms.flatMap(a=>roles.map(g=>a+':'+g));
 const show={stationary:61,lower:87,upper:87};
 const steps=new Map(keys.map((k,i)=>[k,i]));
 const need=(ok,why)=>{if(!ok)throw Error(why);};
 const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
 function select(data,k){
   if(!steps.has(k)||data.source!=='original-zero-ring-empty'||!data.noCube||!data.noMechanismCommand||
      !(data.allFourRotorsZero===true)||!equal(data.frames.map(x=>x.key),keys))return null;
   const pose=data.frames[steps.get(k)];
   if(pose.sourceRoots!==988||pose.visibleRoots!==940||!equal(pose.groups.map(x=>x.id),wingIds))return null;
   return pose;
 }
 const matrix=(THREE,r,t)=>new THREE.Matrix4().set(
   r[0],r[1],r[2],t[0],r[3],r[4],r[5],t[1],r[6],r[7],r[8],t[2],0,0,0,1
 );
 function construct(THREE,data){
   const geometryCache=new Map(), materials=new Map(), nodes=new Map();
   const mount=new THREE.Group();mount.name='four-wing-native-empty';
   mount.scale.setScalar(.4);mount.rotation.x=Math.PI;
   const buf=v=>Uint8Array.from(atob(v),c=>c.charCodeAt(0)).buffer;
   const shape=i=>{
     if(!geometryCache.has(i)){
       const [b,c,n]=data.geometry[i], g=new THREE.BufferGeometry();
       g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(buf(b)),3));
       g.setIndex(new THREE.BufferAttribute(n===4?new Uint32Array(buf(c)):new Uint16Array(buf(c)),1));
       g.computeVertexNormals();
       geometryCache.set(i,g);
     }
     return geometryCache.get(i);
   };
   const material=c=>{
     if(!materials.has(c)){
       const ink=c.startsWith('0x2')?c.slice(3):(data.palette[c]??'92a0ac');
       materials.set(c,new THREE.MeshLambertMaterial({color:'#'+ink,side:THREE.DoubleSide}));
     }
     return materials.get(c);
   };
   for(const id of wingIds){
     const role=id.split(':')[1], node=new THREE.Group(), model=data.native[role];
     need(model.instances===show[role],id+': 可显示原厂件数不匹配');
     node.matrixAutoUpdate=false;node.name=id;mount.add(node);
     const meshes=[];
     for(const [i,color,rows] of model.groups){
       const mesh=new THREE.InstancedMesh(shape(i),material(color==='9999'?'71':color),rows.length);
       for(const [slot,r] of rows.entries())mesh.setMatrixAt(slot,matrix(THREE,r.slice(0,9),r.slice(9)));
       mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.computeBoundingBox();
       node.add(mesh);meshes.push({mesh,color});
     }
     need(meshes.length>0,id+': 无可验证三角形');
     nodes.set(id,{node,meshes});
   }
   let key=null;
   function bind(value){
     const pose=select(data,value);
     if(!pose)return null;
     for(const entry of pose.groups){
       const {node,meshes}=nodes.get(entry.id);
       node.matrix.copy(matrix(THREE,entry.rowMajor,entry.tLdu));node.matrixWorldNeedsUpdate=true;
       for(const {mesh,color} of meshes)if(color==='9999')mesh.material=material(entry.color);
     }
     mount.updateMatrixWorld(true);key=pose.key;
     return pose;
   }
   return Object.freeze({mount,nodes,bind,key:()=>key});
 }
 return Object.freeze({keys,select,construct});
})();
if(typeof module!=='undefined')module.exports=ringEmpty;
else(()=>{
 'use strict';
 const dom=id=>document.getElementById(id);
 const host=dom('view'), which=dom('state'), prev=dom('prev'), next=dom('next'), reset=dom('reset-view');
 const out=dom('render-status'),data=JSON.parse(dom('payload').textContent);
 let renderer,camera,scene,controls,assembly,drawQueued=false,dead=false,ready=false,index=0;
 function hold(e){
   dead=true;ready=false;host.dataset.ready='false';
   for(const x of [which,prev,next,reset])x.disabled=true;
   if(renderer)renderer.domElement.style.visibility='hidden';
   out.textContent='HOLD｜'+(e?.message??String(e))+'。未交付后续数字样点。';
 }
 function draw(){
   if(dead||renderer.getContext().isContextLost())throw Error('本机 WebGL 不可用');
   renderer.render(scene,camera);
   if(renderer.info.render.triangles<1)throw Error('没有原厂可画三角面');
   host.dataset.camera=JSON.stringify(camera.position.toArray());
   host.dataset.triangles=String(renderer.info.render.triangles);
 }
 function paint(){
   if(dead||drawQueued)return;drawQueued=true;
   requestAnimationFrame(()=>{drawQueued=false;if(!dead)try{draw();}catch(e){hold(e);}});
 }
 function size(){
   const box=host.getBoundingClientRect();if(box.width<2||box.height<2||dead)return;
   renderer.setSize(box.width,box.height,false);
   camera.aspect=box.width/box.height;camera.updateProjectionMatrix();paint();
 }
 function fit(){
   const b=new THREE.Box3().setFromObject(assembly.mount).getBoundingSphere(new THREE.Sphere());
   if(b.radius<=0)throw Error('原厂架外包络缺失');
   const slope=Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect,1));
   const d=b.radius/Math.sin(slope)*1.13;
   controls.target.copy(b.center);
   camera.position.copy(b.center).addScaledVector(new THREE.Vector3(1,.82,1.25).normalize(),d);
   controls.minDistance=b.radius*.15;controls.maxDistance=b.radius*9;
   controls.update();paint();
 }
 function choose(k){
   if(dead)return;
   if(!ringEmpty.select(data,k)){
     which.value=ringEmpty.keys[index];out.textContent='HOLD · 不匹配该原始六态，不切换。';return;
   }
   const previous=ringEmpty.keys[index];
   try{
     const pose=assembly.bind(k);draw();index=ringEmpty.keys.indexOf(k);
     host.dataset.pose=k;host.dataset.poseSHA256=pose.poseSHA256;
     dom('pose-line').textContent=pose.movingCount===0?'名义全闭 · '+pose.visibleRoots+'／'+pose.sourceRoots:
       '每个选中半组 '+pose.openingEachHalfMm+' mm · '+pose.movingCount+'件在此站离开零位';
     dom('pose-counter').textContent=(index+1)+' / 6';
     which.value=k;prev.disabled=!ready||index===0;next.disabled=!ready||index===5;
     out.textContent='HOLD · 原生数字位置，不驱动、没有魔方、不做验收放行。';
   }catch(e){try{assembly.bind(previous);}catch(_){}which.value=previous;hold(e);}
 }
 try{
   renderer=new THREE.WebGLRenderer({alpha:false,antialias:true});
   renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.5));
   host.append(renderer.domElement);renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();hold(Error('WebGL 丢失'));});
   scene=new THREE.Scene();scene.background=new THREE.Color('#e7edf1');
   const keyLight=new THREE.DirectionalLight(0xffffff,1.45);keyLight.position.set(1,1.3,1);
   scene.add(keyLight,new THREE.HemisphereLight(0xffffff,0x777f88,2.1));
   camera=new THREE.PerspectiveCamera(37,1,.2,15000);
   controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;
   assembly=ringEmpty.construct(THREE,data);scene.add(assembly.mount);
   if(!assembly.bind(ringEmpty.keys[0]))throw Error('找不到原生全闭起点');
   size();fit();choose(ringEmpty.keys[0]);
   if(dead)return;
   ready=true;which.disabled=reset.disabled=next.disabled=false;host.dataset.ready='true';
   controls.addEventListener('change',paint);
   new ResizeObserver(size).observe(host);
   which.addEventListener('change',()=>choose(which.value));
   prev.addEventListener('click',()=>{if(!prev.disabled)choose(ringEmpty.keys[index-1]);});
   next.addEventListener('click',()=>{if(!next.disabled)choose(ringEmpty.keys[index+1]);});
   reset.addEventListener('click',()=>{if(!dead)fit();});
   for(const [n,license] of data.credits){
     const li=document.createElement('li');li.textContent=n+' · '+license.join(' · ');dom('credits').append(li);
   }
 }catch(e){hold(e);}
})();
