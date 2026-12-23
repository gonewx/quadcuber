'use strict';
// HOLD: OEM nominal mesh screening only, not a physical assembly or force validation.
// Input: archived single hand MPD, baseline MPD, OEM part lib directory, 32269 recursive library.
const fs=require('node:fs');
const [mpd,m2,library,gearLibrary]=process.argv.slice(2);
if(!gearLibrary)throw Error('need four input paths');
const tab=new Map([fs.readFileSync(m2,'utf8'),fs.readFileSync(mpd,'utf8')].flatMap(a=>a.replaceAll(String.fromCharCode(92),'/').split('0 FILE ').slice(1).map(s=>[s.split('\n',1)[0].trim().toLowerCase(),s])));
const e=[[1,0,0],[0,1,0],[0,0,1]],neg=v=>v.map(x=>-x), add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]),times=(v,t)=>v.map(x=>x*t);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((t,x,i)=>t+x*b[i],0);
const tr=(p,m)=>e.map((u,j)=>p.reduce((a,c,i)=>a+c*m[i][j],0));
const bcache=new WeakMap();
function bb(g){if(bcache.has(g))return bcache.get(g);const a=[Infinity,Infinity,Infinity],b=a.map(v=>-v);for(const t of g)for(const p of t)for(let j=0;j<3;j++){a[j]=Math.min(a[j],p[j]);b[j]=Math.max(b[j],p[j]);}const val=[a,b];bcache.set(g,val);return val;}
const hits=(a,b,eps=1e-8)=>e.every((p,k)=>a[1][k]>=b[0][k]-eps&&b[1][k]>=a[0][k]-eps);
const cm=new Map();
function rd(name){if(cm.has(name))return cm.get(name);if(!tab.has(name))throw Error(name);const dst=[];for(const l of tab.get(name).split("\n")){const q=l.trim().split(/\s+/);if(q[0]==="1"){const m=q.slice(5,14).map(Number),d=q.slice(2,5).map(Number);for(const u of rd(q.slice(14).join(" ").toLowerCase()))dst.push(u.map(v=>add([dot(v,m.slice(0,3)),dot(v,m.slice(3,6)),dot(v,m.slice(6,9))],d)));}if(q[0]==="3"||q[0]==="4"){const a=q.slice(2).map(Number);let z=[a.slice(0,3),a.slice(3,6),a.slice(6,9)];dst.push(z);if(q[0]==="4")dst.push([z[0],z[2],a.slice(9,12)]);}}cm.set(name,dst);return dst;}
function shape(id,p,m=e){return rd(id+".dat").map(t=>t.map(q=>add(tr([q[0]*.4,-q[1]*.4,-q[2]*.4],m),p)));}
function moved(A,v){return A.map(t=>t.map(p=>add(v,p)));}
function rotY(A,center,a){const r=a*Math.PI/180,m=[[Math.cos(r),0,-Math.sin(r)],[0,1,0],[Math.sin(r),0,Math.cos(r)]];return A.map(t=>t.map(p=>add(center,tr(sub(p,center),m))));}
function ray(p,dr,t,end=true){
 const [a,b,c]=t,k=sub(b,a),f=sub(c,a),u=cross(dr,f),det=dot(k,u);if(Math.abs(det)<1e-9)return null;const q=sub(p,a),inv=1/det,v=dot(q,u)*inv,z=cross(q,k),w=dot(dr,z)*inv,g=dot(f,z)*inv;
 const er=2e-4;
 if(v>er&&w>er&&v+w<1-er&&g>er&&(!end||g<1-er))return add(p,times(dr,g));
 return null;
}
function crossing(A,B){if(!hits(bb(A),bb(B)))return null;return directional(A,B)||directional(B,A);}
function directional(A,B){const bbA=bb(A),bbB=bb(B),AA=A.filter(t=>hits(bb([t]),bbB)),BB=B.filter(t=>hits(bb([t]),bbA)).map(t=>[t,bb([t])]);
 for(let k=0;k<3;k++)for(const a of AA){const p=a[k],q=a[(k+1)%3],box=bb([[p,q]]),v=sub(q,p);for(const [t,b] of BB){if(hits(box,b,1e-7)){const x=ray(p,v,t);if(x)return x.map(n=>+n.toFixed(6));}}}
 return null;
}
const S=(i,j)=>[i,j,cross(i,j)],x=e[0],y=e[1],z=e[2];



const A=[[0,1,0],[0,0,1],[1,0,0]],B=[[0,0,1],[1,0,0],[0,1,0]],PY=[[0,1,0],[1,0,0],[0,0,-1]],PZ=[[0,0,1],[1,0,0],[0,1,0]],RB=[[0,-1,0],[1,0,0],[0,0,1]],ZB=[[1,0,0],[0,0,1],[0,-1,0]];
const pp=(id,p,b,name)=>({id,p,b,name,g:shape(id,p,b)});
const parts=[pp('99550c01',[168,0,-40],[[-1,0,0],[0,0,1],[0,1,0]],'EV3')];
for(const z of [-24,24])parts.push(pp('32525',[200,-24,z],A,'mobile'+z));
for(const a of [160,176]){
parts.push(pp('32525',[a,-16,-8],e,'cross'+a),pp('2780',[a,-12,-32],PY,'motor-pin'+a))
for(const z of [-24,24])parts.push(pp('2780',[a,-20,z],PY,'rail-pin'+a+','+z))}
parts.push(pp('32278',[152,0,0],[[0,0,-1],[0,1,0],[1,0,0]],'spine0'));
for(const a of [168,184])parts.push(pp('32278',[a,0,8],B,'bridge'+a),
pp('32523',[a,-24,16],B,'spacer'+a),pp('6558',[a,-24,16],PZ,'through-Z'+a),pp('15100',[a,-8,0],[[0,1,0],[0,0,1],[1,0,0]],'rear-eye'+a),pp('2780',[a,-8,4],PZ,'rear-eye-pin'+a))
parts.push(pp('18939',[104,0,0],RB,'stator'),pp('32525',[88,0,0],B,'front-cross'))
for(const s of [-1,1])parts.push(pp('2780',[92,s*16,0],e,'ring-pin'+s));
const mountparts=[];
for(const s of [-1,1]){
 const z=s*24;mountparts.push(pp('32316',[240,-32,z],A,'outer'+s),pp('32523',[240,-16,z],A,'inner'+s),
 pp('32316',[232,-24,z+8],ZB,'upper'+s),pp('32316',[248,-24,z-8],ZB,'lower'+s));
 for(const y of [-32,-16])mountparts.push(pp('2780',[232,y,z+4],PZ,'upperpin'+s+','+y),pp('2780',[248,y,z-4],PZ,'lowerpin'+s+','+y))
 for(const x of [224,256])mountparts.push(pp('40490',[x,-72,z],ZB,'leg'+s+','+x),pp('2780',[x,-36,z],PY,'legtop'+s+','+x),pp('2780',[x,-108,z],PY,'legfoot'+s+','+x))
 mountparts.push(pp('32278',[200,-112,z],A,'rear-ground'+s),pp('32278',[96,-120,z],A,'middle-ground'+s))
 for(const x of [144,152])mountparts.push(pp('2780',[x,-116,z],PY,'groundjoint'+s+','+x));
for(const x of [40,48])mountparts.push(pp('32524',[x,-112,s*40],PY,'front-transfer'+s+','+x),pp('2780',[x,-116,z],PY,'newfront-pin'+s+','+x),pp('6558',[x,-104,s*48],PY,'oldroot'+s+','+x));mountparts.push(pp('32523',[40,-104,s*48],A,'spacer-original'+s));
}
for(const y of [-8,8])parts.push(pp('15100',[96,y,0],[[-1,0,0],[0,1,0],[0,0,-1]],'front-eye'+y));parts.push(pp('6558',[96,0,0],PY,'central-front-pin'));
 const rotor=pp('18938',[104,0,0],RB,'rotor'),moving=[rotor];
for(const z of [-1,1]){
 moving.push(pp('32316',[112,0,z*16],B,'ear'+z),pp('32524',[120,0,z*16],B,'ear2'+z));
 for(const y of [-1,1]){
 moving.push(pp('87083',[43.85,8*y,16*z],e,'tip'+y+','+z),pp('41677',[57.05,8*y,16*z],B,'seat'+y+','+z),pp('4519',[62,16*y,16*z],e,'secondkey'+y+','+z),
 pp('11478',[66,16*y,32*z],PY,'frontthin'+y+','+z),pp('32316',[72,16*y,32*z],PY,'frontshort'+y+','+z),
 pp('32524',[80,16*y,48*z],PY,'outer80'+y+','+z),pp('32524',[72,40*y,56*z],ZB,'spoke72'+y+','+z),
 pp('32524',[96,64*y,64*z],A,'outerrail'+y+','+z),pp('32524',[120,40*y,56*z],ZB,'spoke120'+y+','+z),
 pp('32316',[128,24*y,32*z],PY,'rearinner'+y+','+z),pp('32524',[136,24*y,40*z],PY,'rearouter'+y+','+z),pp('32523',[128,24*y,64*z],PY,'rearext'+y+','+z));
 }}
for(const z of [-1,1])for(const y of [-1,1]){moving.push(pp('2780',[68,16*y,32*z],e,'front-seat-pin'+y+','+z),pp('2780',[112,16*y,12*z],PZ,'earpin'+y+','+z),pp('2780',[116,8*y,16*z],e,'earpin2'+y+','+z),pp('2780',[124,24*y,16*z],e,'earpin3'+y+','+z),pp('2780',[132,24*y,32*z],e,'rear-pin1'+y+','+z),pp('2780',[132,24*y,48*z],e,'rear-pin2'+y+','+z),pp('6558',[128,24*y,56*z],e,'rear-pin3'+y+','+z),pp('2780',[132,24*y,64*z],e,'rear-pin4'+y+','+z),pp('2780',[120,64*y,60*z],PZ,'rear-corner-pin'+y+','+z),pp('2780',[76,16*y,40*z],e,'front-pin1'+y+','+z),pp('2780',[76,16*y,48*z],e,'front-pin2'+y+','+z),pp('2780',[76,16*y,56*z],e,'front-pin3'+y+','+z),pp('2780',[72,64*y,60*z],PZ,'front-corner-pin'+y+','+z));}
const path=library.replace(/\/$/,'')+'/';for(const n of fs.readdirSync(path,{recursive:true}))if(n.endsWith('.dat'))tab.set(n,fs.readFileSync(path+n,'utf8').replaceAll(String.fromCharCode(92),'/'));const all=[];const ring=pp('18938',[0,72,0],[[1,0,0],[0,-1,0],[0,0,-1]],'YR');all.push(ring);const xbeam=pp('32525',[0,56,0],[[0,0,-1],[0,1,0],[1,0,0]],'central');all.push(xbeam);for(const y of [-1,1])all.push(pp('2780',[16*y,60,0],PY,'ringpin'+y));for(const t of [-1,1]){all.push(pp('32524',[32*t,48,0],PY,'side'+t));all.push(pp('2780',[32*t,52,0],PY,'pin'+t));all.push(pp('32523',[32*t,32,24*t],ZB,'wallX'+t));all.push(pp('32523',[24*t,32,32*t],[[0,0,1],[1,0,0],[0,1,0]],'wallZ'+t));}for(const t of [-1,1]){all.push(pp('32316',[40*t,40,24*t],ZB,'wallBridgeX'+t));for(const y of [32,40])all.push(pp('2780',[36*t,y,24*t],e,'wallXpin'+y+','+t));all.push(pp('32524',[48*t,48,0],PY,'sideOuter'+t));for(const z of [-8,16])all.push(pp('6558',[40*t,48,z*t],e,'outerpin'+z+','+t));all.push(pp('2780',[44*t,48,24*t],e,'tieX'+t));}for(const t of [-1,1]){all.push(pp('32316',[24*t,40,40*t],[[0,0,1],[1,0,0],[0,1,0]],'wallBridgeZ'+t));for(const y of [32,40])all.push(pp('2780',[24*t,y,36*t],PZ,'wallZpin'+y+','+t));all.push(pp('32524',[32*t,48,48*t],[[0,0,-1],[0,1,0],[1,0,0]],'Zouter'+t));all.push(pp('2780',[24*t,48,44*t],PZ,'tieZ'+t));}for(const t of [-1,1]){all.push(pp('32524',[48*t,56,24*t],PY,'YTopSide'+t),pp('2780',[48*t,52,8*t],PY,'topTie16'+t),pp('2780',[48*t,52,0],PY,'topTie24'+t));all.push(pp('32524',[32*t,64,48*t],[[0,0,-1],[0,1,0],[1,0,0]],'Ztop'+t),pp('6558',[40*t,56,48*t],PY,'ZtopPin'+t),pp('32523',[40*t,56,48*t],PY,'ZtopSpacer'+t),pp('6558',[48*t,56,48*t],PY,'ZtopPin2'+t));}const base2=gearLibrary.replace(/\/$/,'')+'/';for(const dir of ['parts','p'])for(const n of fs.readdirSync(base2+dir,{recursive:true})){if(n.endsWith('.dat'))tab.set(n,fs.readFileSync(base2+dir+'/'+n,'utf8').replaceAll(String.fromCharCode(92),'/'));}const M=[];let stator=pp('18939',[0,72,0],[[1,0,0],[0,-1,0],[0,0,-1]],'YS');let gear=pp('32269',[0,72,40],[[1,0,0],[0,0,-1],[0,1,0]],'gear');let motor=pp('qc99455/99535c01',[0,80,40],[[-1,0,0],[0,0,-1],[0,-1,0]],'motor');console.log('motor',bb(motor.g),'gear',bb(gear.g),'stator',bb(stator.g));const hub=pp('qc99455/99543',[0,80,40],[[-1,0,0],[0,0,-1],[0,-1,0]],'hub');const shaft=pp('87083',[0,76,40],[[0,-1,0],[1,0,0],[0,0,1]],'shaft');console.log('hub',bb(hub.g),'shaft',bb(shaft.g));const rot=(g,a,o=[0,0,40])=>g.map(t=>t.map(v=>{let r=a*Math.PI/180;let x=v[0]-o[0],z=v[2]-o[2];return [o[0]+x*Math.cos(r)+z*Math.sin(r),v[1],o[2]-x*Math.sin(r)+z*Math.cos(r)]}));let runs=[];for(let a=0;a<90;a+=.5){let sh=rot(shaft.g,a),gr=rot(gear.g,9),hb=rot(hub.g,9);if(!crossing(sh,gr)&&!crossing(sh,hb))runs.push(a)}console.log('key exact',JSON.stringify(runs));const ymount=[];const mb=[[0,1,0],[1,0,0],[0,0,-1]];for(const t of [-1,1]){ymount.push(pp('32316',[16*t,84,40],mb,'motorSide'+t));for(let z of [32,48])ymount.push(pp('2780',[12*t,84,z],e,'mount'+z+','+t));}for(const t of [-1,1]){ymount.push(pp('32523',[16*t,88,0],[[0,0,-1],[0,1,0],[1,0,0]],'statorcross'+t),pp('2780',[16*t,84,0],PY,'statorpin'+t));}for(const t of [-1,1]){ymount.push(pp('32524',[24*t,84,40],mb,'longside'+t),pp('2780',[20*t,84,24],e,'longsidepin24'+t),pp('2780',[20*t,84,56],e,'longsidepin56'+t));}for(const t of [-1,1]){ymount.push(pp('32525',[24*t,92,48],mb,'outerlong'+t));for(let z of [32,48])ymount.push(pp('2780',[24*t,88,z],PY,'outerpin'+z+','+t));}for(const t of [-1,1]){ymount.push(pp('32524',[24*t,100,32],mb,'nextlong'+t));for(let z of [16,24])ymount.push(pp('2780',[24*t,96,z],PY,'nextpin'+z+','+t));}for(const t of [-1,1]){ymount.push(pp('32523',[16*t,96,0],[[0,0,-1],[0,1,0],[1,0,0]],'statorSecond'+t),pp('2780',[8*t,92,0],PY,'statorSecondpin8'+t));}for(const t of [-1,1]){ymount.push(pp('32525',[24*t,108,0],mb,'upperlong'+t));for(let z of [8,32])ymount.push(pp('2780',[24*t,104,z],PY,'upperlongpin'+z+','+t));ymount.push(pp('6558',[24*t,100,0],PY,'statorReturn'+t));}for(const t of [-1,1]){ymount.push(pp('11478',[24*t,102,0],[[0,0,-1],[0,1,0],[1,0,0]],'returnThin'+t));}let h=[];for(let i=0;i<ymount.length;i++)for(let j=0;j<i;j++){let v=crossing(ymount[i].g,ymount[j].g);if(v)h.push([ymount[i].name,ymount[j].name,v])}for(const p of ymount)for(const q of [motor,gear,hub,shaft,stator,...all]){let v=crossing(p.g,q.g);if(v)h.push([p.name,q.name,v])}console.log('mount checks',JSON.stringify(h.slice(25)),h.length,ymount.length);const yHits=[];for(let a=0;a<360;a+=15)for(const p of ymount)for(const q of all){let w=crossing(p.g,rot(q.g,a,[0,0,0]));if(w)yHits.push([a,p.name,q.name,w])}console.log('full cap vs 42 new stationary mounts',yHits.length,JSON.stringify(yHits.slice(0,10)));for(const p of [motor,hub,gear,stator,shaft])for(const q of all){let w=crossing(p.g,q.g);if(w)console.log(p.name,q.name,w)} 

