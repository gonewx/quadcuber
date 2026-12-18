'use strict';
// Exercise the actual generated instancing/pose and step source using Three CPU only.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [input,log,inlineOut]=process.argv.slice(2);
const html=fs.readFileSync(input,'utf8'),report=JSON.parse(fs.readFileSync(log,'utf8'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
assert.equal(sha(html),report.htmlSHA256);
const [raw,j]=[...html.matchAll(/<script(?: [^>]*)?>([\s\S]+?)<\/script>/g)].map(m=>m[1]);
assert.ok(raw&&j&&html.includes("connect-src 'none'")&&!/<script[^>]+\bsrc=/.test(html));
for(const s of ['id="tooth-prev" disabled','id="tooth-next" disabled','id="bench-case" disabled',
 'id="unverified-actions" disabled','名义 CAD 分面冲突，实物间隙未知']){
 assert.ok(html.includes(s),s);
}
for(const s of ['left=panel(leftView);right=panel(rightView)','const camera=new THREE.PerspectiveCamera','new OrbitControls(camera,canvas)'])assert.ok(j.includes(s));
const v=j.slice(0,j.indexOf('const {OrbitControls}'));
assert.equal(sha(v),'36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986');
const T=new Function(v+'\nreturn THREE;')();assert.equal(T.REVISION,'170');
const a=j.slice(j.indexOf('const nativePalmDrive='),j.indexOf("if(typeof module!=='undefined')module.exports=nativePalmDrive"));
const api=new Function(a+'\nreturn nativePalmDrive;')();
const data=JSON.parse(raw);
const gearIds=['A16','B16','C24','rack'];
assert.deepEqual(Object.keys(data.models),[...gearIds,'B-shaft','front-eye','rear-eye']);
assert.equal(data.credits.length,101);
assert.ok(data.credits.every(([k,details])=>!/servo|geek|32270|32269/.test(k)&&details.length===2));
function approx(a,b,err=1e-7){return Math.abs(a-b)<err;}
const close=(a,b,err)=>a.length===b.length&&a.every((x,i)=>approx(x,b[i],err));
const digits=x=>x.map(n=>Math.abs(n)<1e-8?0:+n.toFixed(6));
const model=api.platform(T,data);
const real=model.rig(api.sample(data,0));
const op=j.slice(j.indexOf(' function tooth(delta){'),j.indexOf(' function compare(k){'));
assert.ok(op.length>150);
let draws=0;const actor={nativePalmDrive:api,data,rig:real,cur:0,delta:0,dead:false,
 left:{draw(){draws++;real.frame.updateMatrixWorld(true);}},stateL:{},label:()=>{},hold:e=>{throw e;}};
const fire=delta=>{actor.delta=delta;vm.runInContext(op+'\ntooth(delta);',context);};
const context=vm.createContext(actor);
const noMove=(add,x)=>{
 const d=draws;fire(add);assert.equal(actor.cur,x);assert.equal(d,draws);
};
noMove(-1,0);noMove('A',0);noMove(2,0);noMove(0.25,0);
assert.equal(api.sample(data,193),null);
assert.equal(api.reference(data,'ordinary3708'),null);
function matrix(g,i=0){
 const mesh=g.children[0].children[i],local=new T.Matrix4(),world=new T.Matrix4();mesh.getMatrixAt(0,local);
 return world.multiplyMatrices(mesh.matrixWorld,local).elements;
}
function worldBBox(g){
 const b=new T.Box3().setFromObject(g);
 return digits([b.min.z,b.max.z]);
}
const signed=(mat)=>Math.atan2(mat[1],mat[0]);
const angleClose=(u,v)=>Math.abs(Math.atan2(Math.sin(u-v),Math.cos(u-v)))<1e-7;
let count=0,actors=0;
const phases=[],points=[];
function expectCoords(i,record=false){
 const st=api.sample(data,i);assert.ok(st);
 const mm=i/4,gearRad=(24-mm)*2*Math.PI/(24*3.2);
 assert.equal(st.qMicrometres,250*i);
 assert.deepEqual([...real.parts.keys()],gearIds);
 for(const [k,g] of real.parts){
  const M=matrix(g), expect=k==='A16'?[0,0,4]:k==='B16'?[0,16,4]:k==='C24'?[0,16,24]:[mm-24,1.6,24];
  assert.ok(close([M[12],M[13],M[14]],expect,1e-7),k+' true mesh center');
  const theta=k==='A16'?9.75*Math.PI/180+gearRad:k==='rack'?0:-gearRad;
  assert.ok(angleClose(signed(M),theta),k+' signed world clock');
  assert.ok(close([M[2],M[6],M[8],M[9],M[10]],[0,0,0,0,-.4],1e-8),k+' audited native axis reflection before right-handed motion');
  count+=g.children[0].children.length;
 }
 assert.equal(actor.cur,i);actors++;
 if(record)points.push({index:i,travelMicrometres:st.qMicrometres,sourcePoseSHA256:st.placementSHA256});
 if(record&&[0,1,96,192].includes(i))phases.push({index:i,phaseAdegrees:9.75+gearRad*180/Math.PI,phaseBorCdegrees:-gearRad*180/Math.PI,rackUmm:mm-24});
}
for(let i=0;i<=192;i++){if(i)fire(1);expectCoords(i,true);}
noMove(1,192);
for(let i=191;i>=0;i--){fire(-1);expectCoords(i);}
noMove(-1,0);
const openRefs={};
for(const k of ['bench-q24','bearing-reject-q025']){
 const w=api.reference(data,k);assert.ok(w);
 const r=model.rig(w.stage);
 const bands={};for(const [p,g] of r.parts)bands[p]=worldBBox(g);
 assert.deepEqual(bands['A16'],[0,8]);assert.deepEqual(bands['B16'],[0,8]);assert.deepEqual(bands['C24'],[20.15,27.85]);
 assert.deepEqual(bands.rack,[20,28]);assert.deepEqual(bands['B-shaft'],[-12,44]);
 assert.deepEqual(bands['front-eye'],[32,40]);assert.deepEqual(bands['rear-eye'],[-8,0]);
 const W=matrix(r.parts.get('B-shaft')),clock=k==='bench-q24'?0:-111.328125*Math.PI/180;
 // The original stock long axis is local X, transformed by the authored Q.
 assert.ok(close([W[0],W[1],W[2]],[0,0,.4],1e-9));
 assert.ok(close([W[4],W[5],W[6]],[.4*Math.sin(clock),-.4*Math.cos(clock),0],1e-8));
 assert.equal(Object.keys(w.witnesses).length,k==='bench-q24'?0:2);
 openRefs[k]={actualNativeWbands:bands,sourcePoseSHA256:w.stage.placementSHA256,witnesses:w.witnesses};
}
fs.writeFileSync(inlineOut,j);
console.log(JSON.stringify({
  setting:'HOLD_CPU_OEM_16_16_PLUS_24_NOT_WHOLE_PALM',THREE:T.REVISION,htmlSHA256:report.htmlSHA256,
  independentlyReadStockPoints:actors,actualCPUPartMatrixChecks:count,frames:points,
  checkpoints:phases,bearingReferences:openRefs,
  wrongModeAndSkipBlocked:true,measuredServoGeometryPresent:false,integratedPalmPresent:false,
  browserExecuted:false,hardwareExecuted:false},null,2));
