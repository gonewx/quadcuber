/* Actual delivered HTML, real bundled Three CPU, stubbed DOM, renderer & orbit only. No browser claim. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const html=fs.readFileSync(process.argv[2],'utf8'),sha=s=>crypto.createHash('sha256').update(s).digest('hex');
const script=id=>html.match(new RegExp('<script id="'+id+'"[^>]*>([\\s\\S]*?)</script>'))?.[1];
assert.ok(script('pose-review-gate'),'existing renderer has no binding for the external50 evidence gate');
const payload=JSON.parse(script('payload')), expected=JSON.parse(fs.readFileSync(process.argv[3],'utf8')).entries.filter(x=>x.case==='table');
const review=payload.reviewEntries, fields=['case','revision','pose','root','poseSHA256','role'];
for(const [i,row] of expected.entries())assert.deepEqual(review[i],Object.fromEntries(fields.map(f=>[f,row[f]])));
assert.equal(new Set(review.map(x=>x.root)).size,4);
assert.equal(payload.families[0].variants[0].samples.length,4);
assert.match(html,/connect-src 'none'/);
assert.ok(!/<(?:script|link)\b[^>]*(?:src|href)=/i.test(html));
const source=script('native-renderer'), split=source.indexOf('const {OrbitControls}'),start=source.indexOf('/* Review only.');
assert.ok(split>0&&start>split);
let snapshot,networkAttempts=0,download=null, renders=[];
const elems=new Map(),objects=new Map();
class E {
  constructor(tag=''){this.tag=tag;this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.dataset={};this.events={};this.attrs={};this.classes=new Set();this.classList={toggle:(s,on)=>on?this.classes.add(s):this.classes.delete(s)};}
  append(...rows){this.children.push(...rows);}
  replaceChildren(...rows){this.children=rows;}
  addEventListener(n,f){this.events[n]=f;}
  setAttribute(n,v){this.attrs[n]=v;}
  getBoundingClientRect(){return{width:927,height:690};}
  click(force=false){if(this.tag==='a'){download={name:this.download,blob:objects.get(this.href)};return;}if(!this.disabled||force)(this.onclick||this.events.click)?.({});}
  change(v,force=false){this.value=String(v);if(!this.disabled||force)this.events.change?.({});}
}
const elem=id=>{if(!elems.has(id))elems.set(id,new E);return elems.get(id);};
elem('payload').textContent=script('payload');
const rgba=f=>s=>{networkAttempts++;throw Error('Unexpected network '+f+s);};
class Renderer {
 constructor(){this.info={render:{triangles:0}};this.domElement=new E('canvas');}
 getContext(){return{getExtension:()=>null};} setSize(){} setPixelRatio(){}
 render(scene,camera){
   const pos=[],colorCounts={},p=new RealTHREE.Matrix4();let triangles=0;
   scene.traverse(m=>{if(!m.isInstancedMesh)return;const n=m.count;triangles+=m.geometry.index.count/3*n;
     const col=m.material.color.getHexString();colorCounts[col]=(colorCounts[col]||0)+n;
     for(let i=0;i<n;i++){m.getMatrixAt(i,p);pos.push(p.elements.slice(12,15));}
   });
   this.info.render.triangles=triangles;
   snapshot={positions:pos,triangles,colorCounts,camera:camera.position.toArray()};
   if(triangles)renders.push({pose:elem('view').dataset.sample,triangles,rawDigest:elem('view').dataset.poseSha256});
 }
}
const context=vm.createContext({console,URL:{createObjectURL:b=>{const u='blob:/'+objects.size;objects.set(u,b);return u;},revokeObjectURL:u=>objects.delete(u)},Blob,atob,Renderer,
window:{devicePixelRatio:1},document:{getElementById:elem,createElement:t=>new E(t),querySelectorAll:()=>[]},Option:class{constructor(label,value){this.label=label;this.value=value}},
 ResizeObserver:class{observe(){}},requestAnimationFrame:f=>setImmediate(f),setTimeout:(f,t=0)=>setTimeout(f,Math.min(t,25)),fetch:rgba('fetch'),XMLHttpRequest:rgba('XHR'),WebSocket:rgba('WS')});
const library=source.slice(0,split).replace('const THREE =','const ActualThree =');
vm.runInContext(library+'\nconst THREE={...ActualThree,WebGLRenderer:Renderer};class OrbitControls{constructor(){this.target=new THREE.Vector3();}addEventListener(){}update(){}}',context);
const RealTHREE=vm.runInContext('ActualThree',context);
vm.runInContext(script('pose-review-gate'),context,{filename:'actual-pose-review-gate.js'});
const pure=vm.runInContext('External50PoseGate.create',context), probe=pure(review), fullId=k=>review.find(x=>x.pose===k);
const delay=ms=>new Promise(r=>setTimeout(r,ms));
function select(id){elem('sample').change(id);}
function status(expect){assert.equal(elem('view').dataset.sample,expect);}
function traceUnchanged(before){assert.equal(JSON.stringify(elem('view').dataset),before);}
const proof=[];
async function inspect(id){
 const v=elem('view'), key=fullId(id);
 for(let i=0;i<150;i++){
   if(v.dataset.ready==='true'&&v.dataset.root===key.root&&v.dataset.poseSha256===key.poseSHA256&&Number(v.dataset.drawnTriangles)>0)break;
   if(i===149)assert.fail(JSON.stringify({dataset:v.dataset,error:elem('render-status').textContent}));await delay(10);
 }
 status(id);
 const f=payload.families[0].variants[0].samples.find(s=>s.id===id);
 assert.equal(f.leaves,50);assert.equal(f.indexed.instances,50);
 assert.equal(snapshot.positions.length,50);
 assert.equal(snapshot.triangles,86016);
 assert.equal(snapshot.colorCounts.de166a??0,id==='yf40p25'?4:0);
 assert.equal(snapshot.colorCounts.e9a021??0,id==='yf40p25'?4:0);
 const expectedPos=f.indexed.groups.flatMap(g=>g[2].map(x=>x.slice(9)));
 assert.equal(JSON.stringify(snapshot.positions),JSON.stringify(expectedPos));
 const roots=f.placementBlock.split('\n').filter(x=>x.startsWith('1 ')).map(x=>x.split(/\s+/).slice(2,5).map(Number));
 const tie=seq=>seq.map(p=>p.join('/')).sort();
 assert.deepEqual(tie(roots),tie(snapshot.positions));
 assert.match(elem('status-badge').textContent,/HOLD/);
 elem('download').click();assert.ok(download);
 const mpd=await download.blob.text();
 assert.equal(sha(mpd),f.exportSha256);
 assert.equal(sha(f.placementBlock),key.poseSHA256);
 assert.match(mpd,new RegExp('^0 FILE '+key.root.replaceAll('.','\\.')+'\\n'));
 assert.equal(mpd.split('\n').filter(x=>/^1 /.test(x)).slice(0,50).length,50);
 assert.ok(!/88738|geekservo/i.test(mpd)); // exact closure only, not the old whole model
 proof.push({pose:id,root:key.root,poseSHA256:key.poseSHA256,exportSha256:sha(mpd),cpuTriangles:snapshot.triangles,instances:50});
}
(async()=>{
 // Strict keys are tested against the actual gate script embedded in the deliverable.
 assert.equal(probe.select({...fullId('yf34'),revision:'0'.repeat(64)}).code,'NO_EXACT_KEY');
 assert.equal(probe.select({...fullId('yf34'),root:fullId('yf32').root}).code,'NO_EXACT_KEY');
 assert.equal(probe.select({...fullId('yf34'),poseSHA256:fullId('yf32').poseSHA256}).code,'NO_EXACT_KEY');
 assert.equal(probe.select({...fullId('yf34'),physical:true}).code,'NO_EXACT_KEY');
 assert.equal(probe.select({...fullId('yf40p25'),role:'snapshot'}).code,'NO_EXACT_KEY');
 assert.equal(probe.select(fullId('yf40p25')).code,'FAULT_REQUIRES_INSPECTION');
 assert.equal(probe.select(fullId('yf40p25'),true).code,'FAULT_EVIDENCE_SHOWN');
 assert.equal(probe.acknowledge(fullId('yf34')).code,'RESET_REJECTED'); // no ordinary visit
 const p2=pure(review);assert.equal(p2.select(fullId('yf0')).code,'STATIC_EVIDENCE_SHOWN');
 assert.equal(p2.select(fullId('yf32')).code,'STATIC_HARD_STOP');
 assert.equal(p2.select(fullId('yf40p25'),true).code,'FAULT_EVIDENCE_SHOWN');
 assert.equal(p2.acknowledge(fullId('yf32')).code,'RESET_REJECTED'); // hard stop not regular fallback
 assert.equal(p2.acknowledge(fullId('yf0')).code,'RESET_TO_PREVIOUS_INSPECTION');
 assert.equal(p2.snapshot().mayMove,false);
 assert.equal(p2.snapshot().maySolve,false);
 vm.runInContext(source.slice(start),context,{filename:'actual-native-viewer.js'});
 assert.equal(elem('download').disabled,true);
 assert.equal(elem('sample').children.some(o=>o.value==='yf40p25'),false);
 // Direct URL-like/DOM text even when valid but red isn't a normal request.
 select('yf40p25');assert.equal(elem('view').dataset.sample,undefined);
 select('yf0');await inspect('yf0');
 elem('next').click();await inspect('yf32');
 assert.match(elem('sample-note').textContent,/零|0 mm/);
 elem('next').click();await inspect('yf34');
 assert.equal(elem('next').disabled,true);
 const before=JSON.stringify(elem('view').dataset);
 select('old-600');traceUnchanged(before);
 elem('missing-b').click();elem('missing-d').click();traceUnchanged(before);
 elem('next').click(true);traceUnchanged(before);
 elem('inspect-fault').click();await inspect('yf40p25');
 assert.equal(elem('view').dataset.fault,'latched');
 assert.match(elem('sample-note').textContent,/4/);
 assert.equal(elem('status-badge').classes.has('reject'),true);
 const red=JSON.stringify(elem('view').dataset);
 elem('sample').change('yf0',true);traceUnchanged(red);
 elem('prev').click(true);elem('next').click(true);traceUnchanged(red);
 elem('acknowledge-fault').click();await inspect('yf34');
 assert.equal(elem('view').dataset.fault,'clear');
 assert.ok(renders.every(row=>fullId(row.pose)?.poseSHA256===row.rawDigest));
 assert.equal(networkAttempts,0);
 console.log(JSON.stringify({sameArtifactSHA256:sha(html),sourcePoseBindingsVerified:4,exactKeyAndFaultNegativesVerified:true,inspections:proof,outline:'original Three mesh compiler and renderer CPU plus exact-key gate; DOM and WebGL boundary via instrumentation',webGLBrowserVerified:false,dragZoomBrowserVerified:false,hardwareVerified:false,networkAttempts},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
