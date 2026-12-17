/* Runs exact delivered viewer JS with real Three CPU geometry and a stub renderer/DOM. NOT browser WebGL or touch QA. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),path=require('node:path');
const here=__dirname,file=process.argv[2]||path.join(here,'R8-NATIVE-KEYFRAMES-HOLD.html');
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
const proof=JSON.parse(fs.readFileSync(path.join(here,'stations/r8-stations.json'),'utf8'));
const checks=[];
(async()=>{
 assert.equal(catalog.families.length,1);
 const row=catalog.families[0].variants[0];
 assert.equal(row.id,'r8-stations');
 for(const [n,f] of row.samples.entries()){
  if(n)elem('next').click();
  for(let z=0;z<100;z++){
    const d=elem('view').dataset;
    if(d.ready==='true'&&d.root===f.root&&d.sample===f.id&&Number(d.drawnTriangles)>1000)break;
    if(z===99)assert.fail(JSON.stringify(d));await delay(15);
  }
  assert.equal(f.rawsha,proof.stations[n].rawMPDSHA256);assert.equal(f.roots,912);
  assert.equal(f.indexed.instances,912);
  const raw=fs.readFileSync(path.join(here,'stations',('twin-8184-r8-four-physical-mounts-four-'+proof.stations[n].dropMM+'.mpd')));
  assert.equal(hash(raw),f.rawsha);
  elem('download').click();
  const mpd=await output.blob.text();
  assert.equal(mpd,f.parts.map(k=>catalog.mpdBlocks[k]).join(''));
  assert.match(mpd,/^0 FILE axial-core.ldr/);
  assert.match(elem('status-badge').textContent,/HOLD/);
  checks.push({id:f.id,inputSHA256:f.rawsha,mpdExportSHA256:hash(mpd),trianglesCPU:sceneMetrics.triangles});
 }
 assert.equal(elem('next').disabled,true);
 elem('prev').click();
 assert.equal(elem('view').dataset.sample,row.samples.at(-2).id);
 assert.equal(networkAttempts,0);
 console.log(JSON.stringify({artifactSHA256:hash(text),sourceEvaluatedStations:checks,webglVerified:false,continuousAcceptance:false,hardwareVerified:false,networkAttempts},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
