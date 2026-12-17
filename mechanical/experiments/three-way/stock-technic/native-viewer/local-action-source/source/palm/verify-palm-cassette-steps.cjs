/* Runs exact delivered viewer JS with real Three CPU geometry and a stub renderer/DOM. NOT browser WebGL or touch QA. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),path=require('node:path');
const here=__dirname,file=process.argv[2]||path.join(here,'PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html');
const text=fs.readFileSync(file,'utf8'),catalog=JSON.parse(text.match(/<script\b[^>]*\bid="payload"[^>]*>([\s\S]*?)<\/script>/i)[1]);
const scripts=[...text.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/gi)];
const src=scripts.find(m=>m[1].includes('const {OrbitControls}'))[1], split=src.indexOf('const {OrbitControls}');
assert.ok(split>0);
const begin=src.indexOf('/* Review only.',split);
assert.ok(begin>split);
assert.equal(text.match(/connect-src 'none'/g)?.length,1);
assert.ok(!/<(?:script|link)\b[^>]*(?:src|href)=/i.test(text));
class E {
 constructor(tag='') {this.tag=tag;this.children=[];this.textContent='';this.value='';this.dataset={};this.events={};this.attrs={};this.disabled=false;this.parents=[];this.classes=new Set();this.classList={toggle:(s,v)=>v?this.classes.add(s):this.classes.delete(s)}}
 append(...e){this.children.push(...e);}
 replaceChildren(...e){this.children=e;}
 addEventListener(t,f){this.events[t]=f;}
 setAttribute(k,v){this.attrs[k]=v;}
 getBoundingClientRect(){return {width:930,height:690}}
 click(){if(this.tag==='a'){ output={filename:this.download,blob:objects.get(this.href)};return; } if(this.disabled)return; (this.onclick||this.events.click)?.({});}
 change(v){this.value=String(v);this.events.change?.({});}
 dispatchEvent(e){this.events[e.type]?.(e);}
}
let output=null,networkAttempts=0,sceneMetrics=null;
const elements=new Map(),elem=id=>{if(!elements.has(id))elements.set(id,new E);return elements.get(id);};
const objects=new Map();const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
elem('payload').textContent=JSON.stringify(catalog);
class FakeRenderer {
 constructor(){this.domElement=new E('canvas');this.info={render:{triangles:0}};}
 getContext(){return {getExtension:()=>null};} setSize(){} setPixelRatio(){}
 render(scene,camera){
  const grouped={},meshes=[];
  let triangles=0;
  scene.traverse(m=>{if(!m.isMesh)return;const k=m.material.color.getHexString(), n=m.count??1;
   const tri=m.geometry.index.count/3*n;triangles+=tri;grouped[k]=(grouped[k]||0)+n;
   if(m.material.transparent)meshes.push({triangles:tri,opacity:m.material.opacity,name:m.name});
  });
  sceneMetrics={triangles,grouped,transparent:meshes,camera:camera.position.toArray()};
  this.info.render.triangles=triangles;
 }
}
const ctx=vm.createContext({console,Blob,FakeRenderer,E,atob,window:{devicePixelRatio:1},
 document:{getElementById:elem,createElement:t=>new E(t),querySelectorAll:()=>[]},
 Event:class{constructor(type){this.type=type}},
 Option:class{constructor(label,value){this.label=label;this.value=value}},
 URL:{createObjectURL:b=>{const u='blob:local/'+objects.size;objects.set(u,b);return u;},revokeObjectURL:u=>objects.delete(u)},
 ResizeObserver:class{observe(){}},requestAnimationFrame:f=>setImmediate(f),setTimeout:(f,t=0)=>setTimeout(f,Math.min(t,30)),
 fetch:()=>{networkAttempts++;throw Error('A network fetch was attempted')},
 XMLHttpRequest:class{constructor(){networkAttempts++;throw Error('XHR was attempted')}},
 WebSocket:class{constructor(){networkAttempts++;throw Error('WebSocket was attempted')}}
});
const real=src.slice(0,split).replace('const THREE =','const RealTHREE =');
assert.notEqual(real,src.slice(0,split));
vm.runInContext(real+`\nconst THREE={...RealTHREE,WebGLRenderer:FakeRenderer};
class OrbitControls { constructor(c,el){this.target=new THREE.Vector3()} addEventListener(){} update(){} }`+src.slice(begin),ctx,{filename:'actual-viewer.js'});



const delay=ms=>new Promise(ok=>setTimeout(ok,ms));
const proof=JSON.parse(fs.readFileSync(path.join(here,'native/fourteen-source-binding.json'),'utf8'));
const cat=catalog.families[0],route=cat.variants[0],refs=cat.variants[1],cho=elem('view'),s=elem('cassette-status');
const next=elem('cassette-next'),pause=elem('cassette-pause'),resume=elem('cassette-resume');
const out=[];
async function ready(f){
 for(let n=0;n<100;n++){const d=cho.dataset;
  if(d.ready==='true'&&d.sample===f.id&&d.root===f.root&&Number(d.drawnTriangles)>10)return;
  await delay(10);
 }
 assert.fail(JSON.stringify(cho.dataset));
}
async function checked(f){
 await ready(f);
 assert.equal(f.indexed.instances,f.leaves);
 const badge=elem('status-badge');assert.match(badge.textContent,/HOLD/);
 assert.equal(badge.classes.has('reject'),Boolean(f.rejected));
 elem('download').click();
 const p=await output.blob.text();
 assert.equal(p,f.parts.map(x=>catalog.mpdBlocks[x]).join(''));
 return {id:f.id,root:f.root,instances:f.leaves,mpdExportSHA256:hash(p),rawType1:p.split('\n0 FILE ')[0].split('\n').filter(x=>x.startsWith('1 '))};
}
(async()=>{
 let old;
 assert.equal(cat.id,'palm-cassette');assert.equal(route.id,'approach14');assert.equal(route.samples.length,14);
 for(const [i,f] of route.samples.entries()){
  if(i)next.click();
  if(i===1){
   // Fast duplicate before the real native renderer finishes must not skip.
   next.click();
   assert.equal(cho.dataset.sample,f.id);
   assert.match(s.textContent,/尚未载入/);
  }
  const t=await checked(f);
  assert.equal(t.root,proof.stations[i].root.toLowerCase());assert.equal(t.instances,35);
  if(i===7)old=t.rawType1;
  delete t.rawType1;out.push(t);
  if(i===1){
   pause.click();assert.equal(next.disabled,true);
   next.click();assert.equal(cho.dataset.sample,f.id);
   assert.match(s.textContent,/暂停/);
   resume.click();assert.equal(next.disabled,false);assert.equal(cho.dataset.sample,f.id);
  }
 }
 assert.equal(s.dataset.mode,'route');
 assert.equal(next.disabled,true);
 assert.match(s.textContent,/0 mm.*尚未装.*硬停/);
 next.click();assert.equal(cho.dataset.sample,route.samples[13].id);
 elem('cassette-unmatched').change('侧向装入四枚盒销');
 assert.match(elem('cassette-missing').textContent,/无匹配.*画面不变/);
 assert.equal(cho.dataset.sample,route.samples[13].id);
 // Positive offset is the very same part geometry; the missing-pin run context changes the verdict.
 elem('cassette-fault').click();
 const neg=await checked(refs.samples[1]);
 assert.deepEqual(old,neg.rawType1);
 delete neg.rawType1;
 assert.match(s.textContent,/故障反例/);assert.equal(s.dataset.mode,'fault');assert.equal(next.disabled,true);
 next.click();assert.equal(cho.dataset.sample,refs.samples[1].id);
 elem('cassette-unmatched').change('U层转动');
 assert.match(elem('cassette-missing').textContent,/U层转动.*画面不变/);
 assert.equal(cho.dataset.sample,refs.samples[1].id);
 // Closed geometry is a reference only, still no accepted progression or state commit.
 elem('cassette-reference').click();
 const closed=await checked(refs.samples[0]);delete closed.rawType1;
 assert.equal(next.disabled,true);assert.equal(s.dataset.mode,'reference');assert.equal(closed.instances,39);
 next.click();assert.equal(cho.dataset.sample,refs.samples[0].id);
 elem('cassette-start').click();await ready(route.samples[0]);
 assert.equal(s.dataset.mode,'route');assert.equal(next.disabled,false);
 assert.equal(networkAttempts,0);
 console.log(JSON.stringify({artifactSHA256:hash(text),checkedNativeSteps:out,independentFault:neg,
  independentClosedReference:closed,normalPlus8andFaultPlus8ExactSameType1Rows:true,closedWasNeverAutoreached:true,
  missingKeptNativePose:true,earlyDoubleClickRejected:true,pauseAndRestart:true,
  finalUnpinnedStop:true,webglVerified:false,robot:false,solver:false,physicalAcceptance:false,networkAttempts},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
