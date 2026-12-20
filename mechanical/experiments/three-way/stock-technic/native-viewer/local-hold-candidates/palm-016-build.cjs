
'use strict';
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto'), assert=require('node:assert/strict');
const REV='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f';
const INPUTS=Object.freeze({
 audit:{file:'mechanical/experiments/three-way/in-hand/mesh-audit.cjs',bytes:6545,sha256:'95fa5df2ead6df2fb675c4d05db032f89f8b3eabcea25e64a337a100439a6ffc'},
 scene:{file:'mechanical/experiments/three-way/in-hand/model.js',bytes:14612,sha256:'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86'},
 meshes:{file:'mechanical/experiments/three-way/viewer/meshes.js',bytes:5771011,sha256:'26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063'}
});
const OUT=Object.freeze({'55.9':'e6d15714d88a2e15d6f251879b653300d28d4ff03d808e2252326d25d20d9884','56':'60a15883dac59f73b7e773efcf7692878891de1c6db8f5aad72d14c3e0211e16','56.1':'5229b5325f5f783496fae6e1a9b35892d2f079d71839bbb8a1f0013c271bba6f'});
const usage='Usage: node --expose-gc generator.cjs --inputs /authorized/pinned-tree --gauge 56.0 --check\n       node --expose-gc generator.cjs --audit FILE --scene FILE --meshes FILE --gauge 55.9 --out /scratch/55.9.qcp\n       node generator.cjs --pins';
async function main(){
const args=process.argv.slice(2),a=Object.create(null);
if(args.length===1&&args[0]==='--help'){console.log(usage);process.exit(0);}
if(args.length===1&&args[0]==='--pins'){console.log(JSON.stringify({recordedSourceRevision:REV,inputs:INPUTS,outputs:OUT},null,2));process.exit(0);}
for(let i=0;i<args.length;i++){const k=args[i];if(!['--inputs','--audit','--scene','--meshes','--gauge','--out','--check','--rebuild-cache'].includes(k)||Object.hasOwn(a,k))throw Error('Unrecognized or repeated option '+k+'\n'+usage);
 if(k==='--check'||k==='--rebuild-cache')a[k]=true;else {const v=args[++i];if(!v||v.startsWith('--'))throw Error('Missing value for '+k+'\n'+usage);a[k]=v;}}
if(!a['--gauge']||!['55.9','56','56.0','56.1'].includes(a['--gauge'])||!!a['--out']===!!a['--check'])throw Error('Choose one admitted gauge and exactly one of --check/--out.\n'+usage);
const named=['--audit','--scene','--meshes'];if(a['--inputs']?named.some(k=>a[k]):!named.every(k=>a[k]))throw Error('Use --inputs OR all three named paths.\n'+usage);
if(typeof global.gc!=='function')throw Error('Run Node with --expose-gc.');
if(a['--rebuild-cache']&&!a['--inputs'])throw Error('--rebuild-cache requires an authorized complete --inputs tree');
const GAUGE=Number(a['--gauge']), CHECK_ONLY=!!a['--check'], OUTPUT_PATH=a['--out'], REBUILT=!!a['--rebuild-cache'];

async function buildCache(root){
 const R=fs.realpathSync(root),home=path.join(R,'mechanical/experiments/three-way/viewer'),rel='mechanical/experiments/three-way/';
 const checks={
 [rel+'viewer/build-assets.cjs']:'5044983508d0fe1d6daae6e79c14ce8f878c2b05a461ebdfb5cf3900f0837525',
 'web/native-presentation.json':'3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b',
 'web/candidate-colors.ldr':'30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1'
 };
 function within(f){let q=fs.realpathSync(f),r=path.relative(R,q);if(r==='..'||r.startsWith('..'+path.sep)||path.isAbsolute(r))throw Error('Input escapes the authorized tree');return q;}
 const checked=new Map();for(const [f,h] of Object.entries(checks)){const p=within(path.join(R,f)),b=fs.readFileSync(p);if(crypto.createHash('sha256').update(b).digest('hex')!==h)throw Error('Pinned cache-builder dependency changed: '+f);checked.set(p,b);}
 const gathered=new Map();
 const virtualFs={
  readFileSync(f,enc){const p=within(f),b=checked.get(p)??fs.readFileSync(p);return enc?b.toString(enc):b;},
  existsSync(f){return fs.existsSync(f)&&!!within(f);},
  readdirSync(f){return fs.readdirSync(within(f));},
  writeFileSync(f,b){const q=path.resolve(f),n=path.basename(q);if(path.dirname(q)!==home||!['LDRAW-NOTICES.txt','meshes.js','runtime.js'].includes(n)||gathered.has(n))throw Error('Unexpected mesh-builder output, no disk write allowed');gathered.set(n,Buffer.from(b));}
 };
 const extra=['turntable/correction/turntable-stock-integrated-study.mpd','in-hand/five-x-direct-v4.mpd','in-hand/five-x-heel-short-inspection.mpd','in-hand/five-x-level-shoe-stock-band-x96-inspection.mpd'].map(n=>within(path.join(R,rel,'stock-technic',n)));
 const fakeProcess={argv:['node','build-assets.cjs',...['32269','3706','6536','15100','6558','42610','32140','87083'].map(p=>p+'.dat')],env:{QC_EXTRA_MPD:extra.join(path.delimiter)}};
 const permitted=new Map([['node:fs',virtualFs],['node:path',path],['node:assert/strict',assert]]);
 const logs=[],ctx={require(n){if(!permitted.has(n))throw Error('Unexpected cache-builder module '+n);return permitted.get(n);},__dirname:home,process:fakeProcess,console:{log(v){logs.push(String(v));}},TextDecoder,TextEncoder,setTimeout,clearTimeout,fetch(){throw Error('No external cache-builder dependency allowed');}};
 ctx.global=ctx;
 const script=checked.get(within(path.join(home,'build-assets.cjs'))).toString('utf8'),tail=script.lastIndexOf('main().catch');
 if(tail<0)throw Error('Frozen cache builder entry point missing');
 await require('node:vm').runInNewContext(script.slice(0,tail)+'main();',ctx,{filename:'verified-cache-builder.cjs'});
 const b=gathered.get('meshes.js');if(logs.length!==1||logs[0]!=='54 LDraw part meshes, 0 network requests'||!b||gathered.size!==3)throw Error('Unexpected frozen 54-mesh cache rebuild result.');
 return b;
}
const data=Object.create(null), actualPaths=Object.create(null);
for(const [k,pin] of Object.entries(INPUTS)){
 const src=a['--inputs']?path.resolve(a['--inputs'],pin.file):path.resolve(a['--'+k]);actualPaths[k]=src;
 if(k==='meshes'&&a['--rebuild-cache'])data[k]=await buildCache(a['--inputs']);else try{const f=fs.openSync(src,'r');try{const st=fs.fstatSync(f);if(!st.isFile()||st.size!==pin.bytes)throw Error('expected regular file of '+pin.bytes+' bytes');data[k]=fs.readFileSync(f);}finally{fs.closeSync(f);}}catch(e){throw Error('Pinned '+k+' unavailable: '+e.message);}
 if(crypto.createHash('sha256').update(data[k]).digest('hex')!==pin.sha256)throw Error('Pinned '+k+' SHA-256 mismatch: '+src);
}
const p=path.dirname(actualPaths.audit);
const aliasScene=path.join(p,'model.js'),aliasMeshes=path.join(p,'..','viewer','meshes.js');
const pinnedRead={readFileSync(filename,enc){const f=path.resolve(filename),key=f===aliasScene?'scene':f===aliasMeshes?'meshes':null;if(!key||enc!=='utf8')throw Error('Unexpected pinned reader dependency '+filename);return data[key].toString(enc);}};
const allow=new Map([['node:fs',pinnedRead],['node:path',path],['node:vm',require('node:vm')],['node:assert/strict',assert]]);
function pinnedRequire(r){if(!allow.has(r))throw Error('Unexpected pinned module '+r);return allow.get(r);}
const audit=data.audit.toString('utf8'),marker='const base=';
if(audit.indexOf(marker)<0||audit.indexOf(marker)!==audit.lastIndexOf(marker))throw Error('Frozen audit engine boundary missing or ambiguous.');
const m=new Function('require','__dirname',audit.slice(0,audit.indexOf(marker))+'return {meshes,range,scene,shapeReader,hit,overlap};')(pinnedRequire,p);
function mk(k,id,c,A=(x,y,z)=>[x,y,z]){let v=m.meshes[k].positions,P=[],tris=[];for(let i=0;i<v.length;i+=3)P.push(A(...v.slice(i,i+3)).map((x,i)=>x+c[i]));for(let i=0;i<P.length;i+=3){let g=P.slice(i,i+3);tris.push({g,b:m.range(g)})}return{id,k,b:m.range(P),tris}}
function mate(a,b){return (a==='overGuideFrame'&&b.startsWith('upperFrameRoot'))||(a==='upperStockCap'&&b.startsWith('upper151'))||(a.startsWith('upperTail')&&b.startsWith('bottomArmEye'+a.slice(9)+'_'));} 
function pins(a,b){for(let f of [-1,1])for(let y of [-120,-104])if(a==='outerPin'+f+'_'+y&&['symArm'+f+'_'+y,'upperTail'+f].includes(b))return true;
for(let x of [-32,-16]){if(a==='bottomH'+x&&['upper151'+x,'hanger'+x].includes(b))return true;if(a==='topH'+x&&['highBridge','hanger'+x].includes(b))return true;}
for(let x of [-24,-8])if(a==='capH'+x&&['upperCubeContact','upperStockCap'].includes(b))return true;
for(let y of [64,72]){if(a==='upperFrameCross'+y&&['frameDrop','frameSpacer','upperFrameRoot'+y].includes(b))return true;if(a==='towerFrame'+y&&['towerUpper1','overGuideFrame'].includes(b))return true;}
for(let x of [-56,-48])if(a==='dropBridge'+x&&['frameDrop','highBridge'].includes(b))return true;
for(let y of [-56,-48])if(a==='spliceLow'+y&&['towerLower1','towerSplice','towerSpliceSpacer'].includes(b))return true;
for(let y of [-40,-32])if(a==='spliceHigh'+y&&['towerUpper1','towerSplice'].includes(b))return true;
for(let y of [-144,-136]){if(a==='bottomTowerCross'+y&&['towerLower1','trialLowBridge'+y].includes(b))return true;for(let f of [-1,1])if(a==='bottomArmCross'+f+'_'+y&&['bottomArmEye'+f+'_'+y,'trialLowBridge'+y].includes(b))return true;}
return false;}
const N=m.scene.nodes.filter(n=>n.partId&&!/^(z-[pn]-(?:motor|pinion|cup-core))/.test(n.id));
for(let [t,g,q,u] of [[0,GAUGE,48,56]]){global.gc();const a=Math.abs(t)*Math.PI/180,yp=-4-g/2*(Math.sin(a)+Math.cos(a)),h=yp+32,d=Math.sqrt(576-h*h),c=d/24,s=h/24;
const R=m.shapeReader({'lower-slide':-u,'upper-slide':u,'x-p-slide':48,'x-n-slide':48,'z-p-slide':q,'z-n-slide':q,'z-roll':t,'z-passive':-t,'center-palm-slide':-24});let S=N.map(R),B=[];
B.push(mk('40490','upperCubeContact',[24-d,-yp,0],(x,y,z)=>[z,-y,x]));
for(let f of [-1,1]){
for(let y of [-120,-104]){
B.push(mk('32524','symArm'+f+'_'+y,[-40,y,f*40],(x,y,z)=>[c*z-s*x,s*z+c*x,-y]),mk('2780','outerPin'+f+'_'+y,[-40-d,y-h,f*36],(x,y,z)=>[y,z,x]));
}
B.push(mk('40490','upperTail'+f,[-40-d,-120-h,f*32],(x,y,z)=>[x,z,-y]));}
let J=24-d,K=-h;for(let f of [1]){
B.push(mk('32278','towerLower'+f,[-64+J,-96+K,f*56],(x,y,z)=>[-y,z,-x]),mk('32278','towerUpper'+f,[-72+J,16+K,f*56],(x,y,z)=>[-y,z,-x]));}
for(let y of [-136,-144])B.push(mk('32278','trialLowBridge'+y,[-72+J,y+K,0],(x,y,z)=>[-y,x,z]));
const BAdd=(k,id,P,T)=>B.push(mk(k,id,[P[0]+J,P[1]+K,P[2]],T));
BAdd('64179','overGuideFrame',[-64,80,32],(x,y,z)=>[-y,x,z]);
BAdd('32524','highBridge',[-32,56,16],(x,y,z)=>[z,x,y]);
BAdd('32316','upperStockCap',[-24,40,0],(x,y,z)=>[z,y,-x]);
for(let x of [-32,-16]){
 BAdd('15100','upper151'+x,[x,48,0],(x,y,z)=>[y,-x,z]);
 BAdd('43857','hanger'+x,[x,52,8],(x,y,z)=>[x,z,-y]);
 BAdd('2780','bottomH'+x,[x,48,4],(x,y,z)=>[y,z,x]);
 BAdd('2780','topH'+x,[x,56,12],(x,y,z)=>[y,z,x]);
}
for(let x of [-24,-8])BAdd('2780','capH'+x,[x,36,0],(x,y,z)=>[-y,x,z]);

BAdd('32140','frameDrop',[-56,80,24],(x,y,z)=>[x,z,-y]);
BAdd('43857','frameSpacer',[-56,68,16],(x,y,z)=>[x,z,-y]);
for(let y of [64,72]){
 BAdd('15100','upperFrameRoot'+y,[-56,y,8],(x,y,z)=>[-x,-y,z]);
 BAdd('6558','upperFrameCross'+y,[-56,y,16],(x,y,z)=>[y,z,x]);
 BAdd('2780','towerFrame'+y,[-68,y,56],(x,y,z)=>[x,y,z]);}
for(let x of [-56,-48])BAdd('2780','dropBridge'+x,[x,56,20],(x,y,z)=>[y,z,x]);
BAdd('32316','towerSplice',[-80,-48,56],(x,y,z)=>[-y,z,-x]);
BAdd('43857','towerSpliceSpacer',[-72,-52,56],(x,y,z)=>[-y,z,-x]);
for(let y of [-56,-48])BAdd('6558','spliceLow'+y,[-72,y,56],(x,y,z)=>[x,y,z]);
for(let y of [-40,-32])BAdd('2780','spliceHigh'+y,[-76,y,56],(x,y,z)=>[x,y,z]);
for(let y of [-144,-136]){
 for(let f of [-1,1]){
  BAdd('15100','bottomArmEye'+f+'_'+y,[-64,y,f*40],(x,y,z)=>[f*z,y,-f*x]);
  BAdd('2780','bottomArmCross'+f+'_'+y,[-68,y,f*40],(x,y,z)=>[x,y,z]);}
 BAdd('2780','bottomTowerCross'+y,[-68,y,56],(x,y,z)=>[x,y,z]);
}

let M=[];const Az=(x,y,z)=>[-y,-z,x], Cy=(x,y,z)=>[-y,x,z],Bx=(x,y,z)=>[z,y,-x], F=(k,id,C,T=(x,y,z)=>[x,y,z],roll=false)=>{let ph=(roll?t:0)*Math.PI/180,s=Math.sin(ph),c=Math.cos(ph),rr=([x,y,z])=>[c*x-s*y,s*x+c*y,z],P=rr(C);P[2]+=q;M.push(mk(k,id,P,(...v)=>rr(T(...v))));};
for(let x of [-16,8]){let u=x===-16?-8:0;F('44294','cart'+x,[x,-32,60],Az,true);for(let z of [40,64]){F('6536','cBlock'+x+'_'+z,[x,-32,z],x===-16?((x,y,z)=>[-y,z,-x]):((x,y,z)=>[y,z,x]),true);F('6558','cPin'+x+'_'+z,[u,-24,z],Cy,true);F('18654','cSpacer'+x+'_'+z,[u,-24,z],undefined,true);}
for(let z of [34,86])F('32123a','cBush'+x+'_'+z,[x,-32,z],undefined,true);F('6536','aftBlock'+x,[x,-32,x===-16?72:80],Az,true);F('3713','aftBush'+x,[x,-32,x===-16?80:72],undefined,true);}
const e=[24/Math.sqrt(640),0,8/Math.sqrt(640)],n=[-e[2],0,e[0]];
for(let [x,z] of [[-8,72],[16,80]]){F('15100','wideEye'+x,[x,-40,z],(a,b,c)=>[b*n[0]+c*e[0],a,b*n[2]+c*e[2]],true);for(let h of [-6,6])F('32123a','wideBush'+x+'_'+h,[x+h*e[0],-40,z+h*e[2]],(a,b,c)=>[-a*n[0]+c*e[0],b,-a*n[2]+c*e[2]],true);}
F('3706','wideShaft',[4,-40,76],(x,y,z)=>[x*e[0]+z*n[0],y,x*e[2]+z*n[2]],true);
F('15100','innerStatorEye',[-8,24,48],(x,y,z)=>[z,-x,-y]);F('3705','innerStaticCapture',[-20,24,48]);for(let x of [-26,-14])F('32123a','innerRet'+x,[x,24,48],Bx);F('3713','innerFill',[-20,24,48],Bx);
F('32526','primaryElbow',[-32,40,80],(x,y,z)=>[y,-x,z]);F('32526','fixedCaseTail',[-32,72,48],(x,y,z)=>[-y,-x,-z]);for(let y of [56,72]){F('15100','frontCaseEye'+y,[-24,y,80],(x,y,z)=>[-z,y,x]);F('2780','frontCasePin'+y,[-28,y,80]);}
F('14720','fixedH',[-40,56,64],(x,y,z)=>[y,z,x]);
for(let y of [40,72])for(let z of [56,72])if(y!==40||z!==56)F('2780','HPin'+y+'_'+z,[-36,y,z]);
F('32316','secondaryPlate',[-8,32,48],(x,y,z)=>[z,y,-x]);
for(let x of [0,8]){F('18654','statorSpacer'+x,[x,24,48]);F('6558','statorPin'+x,[x,24,48],Cy);}
F('6536','plateConverter',[-24,40,56],(x,y,z)=>[-x,z,y]);F('2780','converterPin',[-24,36,48],Cy);
F('3705','HShared',[-32,40,56]);for(let x of [-46,-18])F('32123a','HCap'+x,[x,40,56],Bx);
for(let n of m.scene.nodes.filter(n=>/^z-[pn]-cup-core$/.test(n.id)||n.id==='z-p-motor')){const S=R(n),T=n.id==='z-p-motor'?([x,y,z])=>[x-40,y+20,z]:([x,y,z])=>[x,y,z+(n.id.startsWith('z-p')?-8:8)],tris=S.tris.map(s=>{let g=s.g.map(T);return{g,b:m.range(g)}});M.push({id:n.id+'-new',tris,b:m.range(tris.flatMap(v=>v.g))});}
F('32269','modified20T',[0,40,60.1],(x,y,z)=>[x*Math.cos((99-3*t)*Math.PI/180)-y*Math.sin((99-3*t)*Math.PI/180), x*Math.sin((99-3*t)*Math.PI/180)+y*Math.cos((99-3*t)*Math.PI/180),z]);
F('44294','driveShaft',[0,40,80.1],Az);for(let z of [54.1,66.1,74,102])F('32123a','driveBush'+z,[0,40,z]);
let D=[];const vadd=(k,id,p,T)=>D.push(mk(k,id,[p[0]-J,p[1]-K,p[2]],T));
vadd('32525','oldPlaten',[0,-32,0],(x,y,z)=>[z,y,-x]);
for(let f of [-1,1]){
 for(let y of [-120,-104])vadd('2780','oldInnerPivot'+f+'_'+y,[-16,y,f*36],(x,y,z)=>[y,z,x]);
 vadd('32316','oldCarrier'+f,[-16,-112,f*32],(x,y,z)=>[x,z,-y]);for(let y of [-112,-96]){
  vadd('15100','oldElbow'+f+'_'+y,[-16,y,f*24],(x,y,z)=>[-f*z,y,f*x]);
  vadd('2780','oldLowerPin'+f+'_'+y,[-20,y,f*24]);vadd('2780','oldRiserPin'+f+'_'+y,[-20,y,f*8]);}
 vadd('40490','oldRiser'+f,[-16,-80,f*8],(x,y,z)=>[-y,z,-x]);let xx=f===1?-32:-40;
 vadd('6536','oldUpperElbow'+f,[xx,-48,0],(x,y,z)=>[-f*z,x,-f*y]);
 vadd(f===1?'6558':'32073','oldWasherPin'+f,[(-16+xx)/2,-48,f*8]);
 if(f===-1){for(let x of [-32,-24])vadd('43857','oldAux'+x,[x,-48,-12],(x,y,z)=>[-y,x,z]);for(let x of [-46,-10])vadd('32123a','oldHCap'+x,[x,-48,-8],(x,y,z)=>[z,y,-x]);}
 vadd('3705','oldPost'+f,[xx,-40,0],(x,y,z)=>[-y,x,z]);vadd('3713','oldMiddle'+f,[xx,-40,0],(x,y,z)=>[x,z,-y]);for(let yy of [-54,-26])vadd('32123a','oldVerticalCap'+f+'_'+yy,[xx,yy,0],(x,y,z)=>[x,z,-y]);}
vadd('43857','oldTopSpacer',[-24,-48,12],(x,y,z)=>[-y,x,z]);for(let y of [-112,-96])vadd('40490','oldCross'+y,[-24,y,0],(x,y,z)=>[-y,x,z]);

const A=(x,y,z)=>[z,y,-x],YpinOld=(x,y,z)=>[-y,x,z]; const KIT=[]; function ADD(k,id,p,O){KIT.push(mk(k,id,[p[0],p[1],p[2]+q],O));}
ADD('32278','topCarry',[40,40,48],A);for(let x of [-16,-8])ADD('2780','rootPin'+x,[x,36,48],YpinOld);const J0=(x,y,z)=>[z,x,y],J1=(x,y,z)=>[x,z,-y],K2=(x,y,z)=>[y,z,x];for(let x of [64,96]){ADD('15100','corner'+x,[x,32,48],J0);ADD('2780','cornerPin'+x,[x,32,52],K2);}
ADD('64179','legUpper',[80,8,56],J1);for(let x of [64,96])ADD('32524','legLower'+x,[x,-16,64],(x,y,z)=>[-x,z,y]);for(let x of [64,96])for(let y of [-8,0])ADD('2780','legJoin'+x+'_'+y,[x,y,60],K2);
const AXcase=(x,y,z)=>[-z,y,x];for(let y of [-56,-40]){ADD('32316','axleBridge'+y,[80,y,56],(x,y,z)=>[z,-x,-y]);for(let x of [64,96])ADD('2780','shoeCross'+x+'_'+y,[x,y,60],K2);}
ADD('15100','elbowTail',[88,-56,64],(x,y,z)=>[z,y,-x]);ADD('6536','shaftKey',[80,-48,64],(x,y,z)=>[-y,z,x]);ADD('2780','elbowPin',[88,-52,64],(x,y,z)=>[-y,x,z]);
ADD('3705','pilotShaft',[80,-48,68],AXcase);ADD('3648b','pilotGear',[80,-48,72],(x,y,z)=>[-y,x,z]);ADD('3713','pilotFrontBush',[80,-48,80]);ADD('32123a','pilotRearBush',[80,-48,58]);

const skip=/^(pilot|shaftKey|elbowTail|elbowPin|axleBridge-56|shoeCross.*_-56)/;const MY=[];const U=(x,y,z)=>[-y,z,-x],V=(x,y,z)=>[-y,x,z],T=(x,y,z)=>[z,y,-x],Ypin=(x,y,z)=>[-y,x,z];
function FPad(k,id,p,A){MY.push(mk(k,id,[p[0],p[1],p[2]+q],A));}
FPad('64179','rightCarrierWall',[104,-8,80],V);
for(let y of [-24,8]){FPad('15100','wallRootElbow'+y,[96,y,72],(x,y,z)=>[y,-z,-x]);FPad('6558','wallRootPin'+y,[104,y,72]);let z=104;FPad('43857','wallMidShim'+y+'_'+z,[120,y,z+4],V);FPad('3706','wallCross'+y+'_'+z,[116,y,z]);for(let x of [96,136])FPad('3713','wallCrossBush'+x+'_'+y+'_'+z,[x,y,z],T);}
for(let x of [112,128])FPad('32525','rightUpperSaddle'+x,[x,-24,104],U);FPad('32524','rightLowerSaddle112',[112,-16,72],U);FPad('3706','dropPostsLowerCross',[120,-40,72]);for(let x of [96,144])FPad('3713','dropPostsLowerBush'+x,[x,-40,72],T);
for(let [x,x0,o] of [[104,96,1],[136,144,-1]])for(let y of [-56,-40]){FPad('32524','padDropPost'+x+'_'+y,[x,y,88],V);for(let z of [104])FPad('2780','dropPostXpin'+x+'_'+y+'_'+z,[x+4*o,y,z]);FPad('15100','padRootEye'+x0+'_'+y,[x0,y,88],(a,b,c)=>[o*a,b,o*c]);}
for(let x of [96,144])FPad('6558','padYRootPin'+x,[x,-48,88],Ypin);
FPad('32525','broadMovingPad',[112,-48,88],T);const Zaxis=(x,y,z)=>[y,z,x],beamYZ=(x,y,z)=>[x,z,-y];for(let [e,d] of [[96,1],[144,-1]]){for(let y of [-56,-40]){FPad('15100','upperOutEye'+e+'_'+y,[e,y,96],(x,y,z)=>[d*x,-d*z,y]);FPad('2780','upperEyePin'+e+'_'+y,[e,y,100],Zaxis);}FPad('32316','upperOutYBeam'+e,[e,-56,104],beamYZ);FPad('18654','lowerOutSpacer'+e,[e,-72,96],beamYZ);FPad('6558','outPadVertical'+e,[e,-72,96],Zaxis);}FPad('32525','separateNewOutPad',[136,-72,88],(x,y,z)=>[z,-x,-y]);

{const B=MY.find(n=>n.id==='broadMovingPad');for(let x of [96,144]){let C=[x,-48,88+q],O=(a,b,c)=>[-b,a,c], pin=mk('6558','pin',[x,-48,88+q],O);let bw=[B,...[-56,-40].map(y=>mk('15100','eye'+y,[x,y,88+q],(a,b,c)=>[(x===96?1:-1)*a,b,(x===96?1:-1)*c]))];for(let n of bw){let rings={};for(let t of n.tris)for(let p of t.g){if(Math.abs(Math.hypot(p[0]-x,p[2]-C[2])-2.4)<.001)(rings[p[1].toFixed(3)]??=new Set).add([p[0].toFixed(4),p[2].toFixed(4)].join('/'));}let count=0,lo=99,hi=0,bad=[];for(let t of pin.tris){if(!m.overlap(t.b,n.b))continue;for(let u of n.tris){if(!m.overlap(t.b,u.b))continue;let h=m.hit({id:'p',b:t.b,tris:[t]},{id:'n',b:u.b,tris:[u]});if(!h)continue;count++;let R=Math.hypot(h.point[0]-x,h.point[2]-C[2]);lo=Math.min(lo,R);hi=Math.max(hi,R);let depth=Math.abs(h.point[1]-({'working pad':-48,'eye-56':-56,'eye-40':-40}[n.id]));if(R>2.705||R<2.25||depth>4.001)bad.push(h.point);}}if(bad.length||Object.keys(rings).length!==2||Object.values(rings).some(g=>g.size!==16))throw Error('actual named mate native failure');console.log(x,n.id,JSON.stringify(Object.fromEntries(Object.entries(rings).map(([s,z])=>[s,z.size]))),count,lo,hi,bad.length,JSON.stringify(bad.slice(0,2)));}}}
const MA2=new Set();function directMate(a,b){MA2.add(a+'/'+b);}

const IDs=Object.fromEntries(MY.map(n=>[n.id,n]));function rings(n,C,j){return Object.fromEntries(Object.entries(n.tris.flatMap(t=>t.g).reduce((o,p)=>{let d=p.map((v,i)=>v-C[i]);if(Math.abs(Math.hypot(...d.filter((v,i)=>i!==j))-2.4)<.001)(o[p[j].toFixed(3)]??=new Set).add(p.map(x=>x.toFixed(4)).join(','));return o;},{})).map(([k,v])=>[k,v.size]));}for(let [e,x] of [[96,104],[144,136]]){for(let y of [-56,-40]){const A=IDs['padDropPost'+x+'_'+y],C=IDs['upperOutEye'+e+'_'+y],P=IDs['upperEyePin'+e+'_'+y],R=IDs['upperOutYBeam'+e];for(let [n,p,j,c] of [[A,C,0,[x,y,96+q]],[C,P,2,[e,y,96+q]],[R,P,2,[e,y,104+q]]]){let v=rings(n,c,j);if(Object.values(v).filter(n=>n>=16).length!==2)throw Error('bore ring missing '+n.id+JSON.stringify(v));MA2.add(n.id+'/'+p.id);if(t===0)console.log('stock newOut mate',n.id,p.id,j,JSON.stringify(v));}}for(let [n,z] of [[IDs['upperOutYBeam'+e],104],[IDs['lowerOutSpacer'+e],96],[IDs['separateNewOutPad'],88]]){const id='outPadVertical'+e,v=rings(n,[e,-72,z+q],2);if(Object.values(v).filter(n=>n>=16).length!==2)throw Error('bore ring missing '+n.id+JSON.stringify(v));MA2.add(n.id+'/'+id);if(t===0)console.log('stock newOut mate',n.id,id,2,JSON.stringify(v));}} M.push(...KIT.filter(a=>!skip.test(a.id)),...MY);
const remainingMirror=[mk('32523','mirrorBlock',[40,-40,32],(x,y,z)=>[-y,x,z]),...[24,40].flatMap(z=>[mk('15100','mirrorRoot'+z,[48,-40,z],(x,y,z)=>[y,-x,z]),mk('2780','mirrorPin'+z,[44,-40,z])])];
const LK=[mk('32316','cassetteBracket',[-48,56,64+q],(x,y,z)=>[-y,z,-x]),...([40,72].map(y=>mk('2780','cassettePin'+y,[-44,y,64+q])))];
function shift(s,d){let tris=s.tris.map(t=>{let g=t.g.map(([x,y,z])=>[x+d,y,z]);return{g,b:m.range(g)}});return{id:s.id,b:m.range(tris.flatMap(t=>t.g)),tris};}
function lockhits(a,o){let RS=[];for(let n of o){if(n.id===a.id||(a.id.startsWith('cassettePin')&&['fixedH','cassetteBracket'].includes(n.id)))continue;if(m.overlap(a.b,n.b)){let x=m.hit(a,n);if(x)RS.push(x);}}return RS;}
let LN=[...B,...M,...D,...S,...LK,...remainingMirror];console.log('dockFit',t,q,JSON.stringify(LK.flatMap(o=>lockhits(o,LN))),'pinWitness',LK.slice(1).map(o=>['cassetteBracket','fixedH'].map(id=>m.hit(o,LN.find(n=>n.id===id))?.point)));
if(q===48){for(let o of LK){let E=[];for(let s of [24,20,16,12,8,4,2,1,0]){let L=o.id==='cassetteBracket'?LN.filter(n=>!n.id.startsWith('cassettePin')):LN;let H=lockhits(shift(o,-s),L);if(H.length)E.push([s,H]);}console.log('dockStage',o.id,JSON.stringify(E));}}
const CSG=[];const sg=(p,i,v,r)=>CSG.push(mk(p,i,v,r));
const AX=(x,y,z)=>[-y,z,-x],AY=(x,y,z)=>[-y,x,z],XZ=(x,y,z)=>[z,y,-x],ZX=(x,y,z)=>[-y,x,z];
for(let z of [88,104]){
 sg('15100','rightLowerEye'+z,[48,56,z],(x,y,z)=>[z,-x,-y]);
 sg('2780','rightLowerPin'+z,[52,56,z]);
 sg('32316','rightRiser'+z,[56,72,z],AX);
 sg('15100','rightUpperEye'+z,[48,88,z],(x,y,z)=>[x,z,-y]);
 sg('2780','rightUpperPin'+z,[48,92,z],AY);
 sg('32278','topServiceBridge'+z,[0,96,z],XZ);
 sg('15100','leftUpperEye'+z,[-48,88,z],(x,y,z)=>[-z,x,-y]);
 sg('2780','leftUpperPin'+z,[-52,88,z]);
 sg('40490','leftRiser'+z,[-56,56,z],AX);
 for(let y of [48,64])sg('2780','leftCenterPin'+y+'_'+z,[-60,y,z]);
}
for(let y of [48,64]){
 sg('32316','leftAxialTie'+y,[-64,y,104],ZX);
 sg('43857','serviceSpace'+y,[-56,y,116],ZX);
 sg('6558','serviceLock'+y,[-56,y,112]);}
function sm(a,b){
if(a.startsWith('leftGroundEye')&&b==='wrist-foot-48-48')return true;
for(let y of [-64,-56])if(a==='leftGroundAnchor'+y&&['leftGroundEye'+y,'leftGroundTower','leftFootSpacer'].includes(b))return true;
for(let y of [32,40]){if(a==='leftGroundThrough'+y&&['leftGroundTie'+y,'leftGroundAdapter'+y,'leftGroundTower'].includes(b))return true;if(a==='leftGroundTerminal'+y&&['leftGroundTie'+y,'leftRiser88','leftEndSpacer'+y].includes(b))return true;}
 for(let z of [88,104]){
 if(a==='rightLowerEye'+z&&b==='z-guide1-1')return true;
 if(a==='rightLowerPin'+z&&['rightLowerEye'+z,'rightRiser'+z].includes(b))return true;
 if(a==='rightUpperEye'+z&&b==='rightRiser'+z)return true;
 if(a==='rightUpperPin'+z&&['rightUpperEye'+z,'topServiceBridge'+z].includes(b))return true;
 if(a==='leftUpperEye'+z&&b==='topServiceBridge'+z)return true;
 if(a==='leftUpperPin'+z&&['leftUpperEye'+z,'leftRiser'+z].includes(b))return true;
 for(let y of [48,64]) if(a==='leftCenterPin'+y+'_'+z&&['leftRiser'+z,'leftAxialTie'+y].includes(b))return true;
 }
 for(let y of [48,64]) if(a==='serviceLock'+y&&['leftAxialTie'+y,'serviceSpace'+y,'cassetteBracket'].includes(b))return true;
 return false;
}

sg('32278','leftGroundTower',[-48,-8,56],AX);
for(let y of [-64,-56]){
 sg('15100','leftGroundEye'+y,[-40,y,56],(x,y,z)=>[z,y,-x]);
 sg('2780','leftGroundAnchor'+y,[-44,y,56]);}
for(let y of [32,40]){sg('32316','leftGroundTie'+y,[-40,y,72],ZX);
sg('2780','leftGroundThrough'+y,[-44,y,56]);sg('43857','leftEndSpacer'+y,[-48,y,92],ZX);sg('6558','leftGroundTerminal'+y,[-48,y,88]);}
let SB=[];for(let a of CSG)for(let b of LN){if(!m.overlap(a.b,b.b)||sm(a.id,b.id)||sm(b.id,a.id))continue;let H=m.hit(a,b);if(H)SB.push(H);}
for(let i=0;i<CSG.length;i++)for(let j=i+1;j<CSG.length;j++){let a=CSG[i],b=CSG[j];if(!m.overlap(a.b,b.b)||sm(a.id,b.id)||sm(b.id,a.id))continue;let H=m.hit(a,b);if(H)SB.push(H);}
console.log('groundFrame',CSG.length,JSON.stringify(SB));for(let z of [88,104]){const leg=CSG.find(k=>k.id==='rightRiser'+z);const sz=sp=>m.hit(leg,CSG.find(k=>k.id===sp+z))?.point;console.log('shortRiserRealMates',z,sz('rightLowerPin'),sz('rightUpperEye'));}

function ts(a,axis,d){let tris=a.tris.map(t=>{let g=t.g.map(p=>p.map((v,i)=>v+(i===axis?d:0)));return {g,b:m.range(g)}});return{id:a.id,b:m.range(tris.flatMap(t=>t.g)),tris};}
for(let o of CSG.filter(a=>/^(serviceLock|serviceSpace)/.test(a.id))){let is=o.id.startsWith('serviceLock'),R=[...LN,...CSG].filter(b=>b.id!==o.id&&(is||!b.id.startsWith('serviceLock')));let E=[];for(let d of [0,1,2,4,8,12,16,20,24]){let a=ts(o,is?0:2,is?-d:d);for(let b of R)if(m.overlap(a.b,b.b)&&!sm(a.id,b.id)&&!sm(b.id,a.id)){let H=m.hit(a,b);if(H)E.push([d,H]);}}console.log('release',o.id,JSON.stringify(E));}
const REAR=[];const add=(k,id,p,R)=>REAR.push(mk(k,id,p,R)),nZ=(x,y,z)=>[y,z,x],YL=(x,y,z)=>[y,z,x],REARZX=(x,y,z)=>[y,x,-z],Xlong=(x,y,z)=>[z,x,y];for(let z of [80,104]){add('15100','southNativeElbow'+z,[48,-56,z],(x,y,z)=>[y,x,-z]);add('32525','southYrail'+z,[56,-96,z],YL);add('2780','southNativePin'+z,[52,-56,z]);}for(let y of [-112,-128]){add('32316','southZbridge'+y,[64,y,96],REARZX);for(let z of [80,104])add('2780','southBridgePin'+y+'_'+z,[60,y,z]);}
for(let y of [-104,-120]){add('15100','southFarElbow'+y,[64,y,104],(x,y,z)=>[-x,z,y]);add('32278','southXLong'+y,[120,y,112],Xlong);add('2780','southXLongPin'+y,[64,y,108],nZ);}
add('64179','retained outlying positive upright',[144,-112,120],(x,y,z)=>[y,z,x]);for(let y of [-104,-120]){add('15100','retained upright true root eye'+y,[136,y,104],(x,y,z)=>[y,z,x]);add('2780','retained upright true root pin'+y,[140,y,104]);}
let Zpod=[...S.filter(n=>n.id.startsWith('z-p-')),...M.filter(n=>n.id!=='z-n-cup-core-new')];
const PH=require('crypto'),manifestGroups={B,M,D,S,LK,CSG,REAR,remainingMirror,Zpod};
let hm={};for(let [name,group] of Object.entries(manifestGroups)){let aa=[];for(let n of group){let H=PH.createHash('sha256');for(let t of n.tris)for(let p of t.g)H.update(p.map(v=>v.toFixed(8)).join(',')+';');aa.push([n.id,n.tris.length,H.digest('hex')]);}aa.sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));hm[name]=[aa.length,PH.createHash('sha256').update(JSON.stringify(aa)).digest('hex')];}
const expected={B:54,M:129,D:40,S:194,LK:3,CSG:41,REAR:23,remainingMirror:5,Zpod:151};
const expectedHash='9ee2b9d5ac2cbcaadeebec85477404af02efc895137af498f1758558f6435c30';
for(let k of Object.keys(expected))if(hm[k][0]!==expected[k])throw Error('candidate body count mismatch '+k);
if(g===56&&hm.CSG[1]!==expectedHash)throw Error('unexpected portal mesh hash '+hm.CSG[1]);
if(![55.9,56,56.1].includes(g))throw Error('QC_GAUGE must be 55.9, 56, or 56.1');const mode=CHECK_ONLY?'preview-check':'preview';
const common={B,D,S:S.filter(n=>!n.id.startsWith('z-p-')),M:M.filter(n=>n.id==='z-n-cup-core-new'),REAR,remainingMirror};
const stages={
 dockEmpty:{...common,Zpod,CSG,LK},
 dockBeforePortal:{...common,Zpod,LK},
 releasedPortal:{...common,CSG:CSG.filter(n=>!(/^(serviceLock|serviceSpace)/.test(n.id))),withdrawnBracket:[ts(LK[0],0,-8)],Zpod},
 rejoinPlus120:{...common,CSG:CSG.filter(n=>!(/^(serviceLock|serviceSpace)/.test(n.id))),withdrawnBracket:[ts(LK[0],0,-8)],Zpod:Zpod.map(o=>ts(o,2,120))}
};
const shelves=[...[-8,8].flatMap(x=>[mk('32278','inRail'+x,[x,-g/2-4,64]),mk('32316','outRail'+x,[x,-g/2-4,144])])],feet=[];for(let z of [72,104,136,152])feet.push(mk('32316','saddle'+z,[0,-g/2-12,z],XZ),mk('64179','externalFrame'+z,[0,-g/2-44,z],(x,y,z)=>[x,z,-y]));
function gauge(y,z){const T=[],h=g/2,V=[];for(let x of [-h,h])for(let i of [-h,h])for(let j of [-h,h])V.push([x,y+i,z+j]);for(let [a,b,c,d] of [[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]])for(let K of [[a,b,c],[a,c,d]])T.push({g:K.map(k=>V[k])});return [{id:'nominal_'+g+'_mm_gauge_not_LEGO',tris:T}];}
stages.approachY140={...stages.rejoinPlus120,supports:[...shelves,...feet],gauge:gauge(140,140)};
stages.handoffY0Z140={...stages.rejoinPlus120,supports:[...shelves,...feet],gauge:gauge(0,140)};
stages.rejoinSeatedGauge={...stages.rejoinPlus120,gauge:gauge(0,0)};
function lines(groups, fn) {let index=1;fn('# Units millimetres. Verified sampled neutral CAD states only; manual service, not physical release.');for(const [g,L] of Object.entries(groups)){fn('g '+g);for(const n of L){fn('o '+g+'__'+n.id.replace(/[^a-zA-Z0-9_.-]/g,'_'));for(const {g:T} of n.tris){for(const P of T)fn('v '+P.map(x=>x.toFixed(8)).join(' '));fn('f '+[index,index+1,index+2].join(' '));index+=3;}}}return (index-1)/3;}

function makePreview(){
 const roles=[], models=[], tab=new Map(), catalog={};let count=0;
 for(const [stage,groups] of Object.entries(stages)){catalog[stage]=[];
  for(const [role,L] of Object.entries(groups)){
   let ri=roles.indexOf(role);if(ri<0){ri=roles.length;roles.push(role);}
   for(const n of L){
    let key=tab.get(n);if(key===undefined){
     let len=n.tris.length*3,bb=m.range(n.tris.flatMap(t=>t.g));key=models.length;
     models.push({n,first:count,count:len,b:bb});tab.set(n,key);count+=len;
    }
    catalog[stage].push([ri,key]);
   }
  }
 }
 const H={id:'quadcuber-manual-016',version:1,units:'mm',gauge:g,state:'HOLD',srcPortalSha256:hm.CSG[1],roles,stages:catalog,vertices:count,bodies:models.map(({n,first,count,b})=>[n.id,first,count,b])};
 const json=Buffer.from(JSON.stringify(H),'utf8'),prefix=Buffer.alloc(8+((json.length+3)&~3));prefix.write('QCP1');prefix.writeUInt32LE(json.length,4);json.copy(prefix,8);
 function stream(send){send(prefix);const b=Buffer.alloc(196608);let o=0;for(let {n} of models)for(let T of n.tris)for(let P of T.g)for(let z of P){b.writeFloatLE(z,o);o+=4;if(o===b.length){send(b);o=0;}}if(o)send(b.subarray(0,o));}
 return {H,prefix,stream};
}

const {H,prefix,stream}=makePreview(),hash=PH.createHash('sha256');let bytes=0;
stream(b=>{hash.update(b);bytes+=b.length;});
const digest=hash.digest('hex');if(bytes!==prefix.length+H.vertices*12||Object.keys(H.stages).length!==7||digest!==OUT[String(g)])throw Error('Frozen output identity mismatch: '+digest);
if(mode==='preview'){
 const out=path.resolve(OUTPUT_PATH);if(path.extname(out)!=='.qcp')throw Error('Destination must use .qcp extension');
 const fd=fs.openSync(out,'wx');try{stream(b=>{let off=0;while(off<b.length)off+=fs.writeSync(fd,b,off,b.length-off);});}finally{fs.closeSync(fd);}
}
console.log(JSON.stringify({sourceRevision:REV,inputs:Object.fromEntries(Object.entries(INPUTS).map(([k,v])=>[k,v.sha256])),gauge:H.gauge,portal:H.srcPortalSha256,vertices:H.vertices,bytes,sha256:digest,mode,cache:REBUILT?'regenerated in memory from authorized source':'local prebuilt pin verified',verified:'exact frozen .16 CAD source only'}));
}
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
