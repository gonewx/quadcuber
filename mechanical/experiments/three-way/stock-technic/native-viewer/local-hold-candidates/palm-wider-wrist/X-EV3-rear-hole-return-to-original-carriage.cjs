// HOLD: nominal assembly mesh of motor tail side path, actual hub tested. 49 local polygon hits are designated pin/eye-hole interfaces; axle/key and spacer insertion need physical verification. The opposite side and angular full sweeps are not accepted.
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
const path=library.replace(/\/$/,'')+'/';for(const n of fs.readdirSync(path,{recursive:true}))if(n.endsWith('.dat'))tab.set(n,fs.readFileSync(path+n,'utf8').replaceAll(String.fromCharCode(92),'/'));const all=[];const ring=pp('18938',[0,72,0],[[1,0,0],[0,-1,0],[0,0,-1]],'YR');all.push(ring);const xbeam=pp('32525',[0,56,0],[[0,0,-1],[0,1,0],[1,0,0]],'central');all.push(xbeam);for(const y of [-1,1])all.push(pp('2780',[16*y,60,0],PY,'ringpin'+y));for(const t of [-1,1]){all.push(pp('32524',[32*t,48,0],PY,'side'+t));all.push(pp('2780',[32*t,52,0],PY,'pin'+t));all.push(pp('32523',[32*t,32,24*t],ZB,'wallX'+t));all.push(pp('32523',[24*t,32,32*t],[[0,0,1],[1,0,0],[0,1,0]],'wallZ'+t));}for(const t of [-1,1]){all.push(pp('32316',[40*t,40,24*t],ZB,'wallBridgeX'+t));for(const y of [32,40])all.push(pp('2780',[36*t,y,24*t],e,'wallXpin'+y+','+t));all.push(pp('32524',[48*t,48,0],PY,'sideOuter'+t));for(const z of [-8,16])all.push(pp('6558',[40*t,48,z*t],e,'outerpin'+z+','+t));all.push(pp('2780',[44*t,48,24*t],e,'tieX'+t));}for(const t of [-1,1]){all.push(pp('32316',[24*t,40,40*t],[[0,0,1],[1,0,0],[0,1,0]],'wallBridgeZ'+t));for(const y of [32,40])all.push(pp('2780',[24*t,y,36*t],PZ,'wallZpin'+y+','+t));all.push(pp('32524',[32*t,48,48*t],[[0,0,-1],[0,1,0],[1,0,0]],'Zouter'+t));all.push(pp('2780',[24*t,48,44*t],PZ,'tieZ'+t));}for(const t of [-1,1]){all.push(pp('32524',[48*t,56,24*t],PY,'YTopSide'+t),pp('2780',[48*t,52,8*t],PY,'topTie16'+t),pp('2780',[48*t,52,0],PY,'topTie24'+t));all.push(pp('32524',[32*t,64,48*t],[[0,0,-1],[0,1,0],[1,0,0]],'Ztop'+t),pp('6558',[40*t,56,48*t],PY,'ZtopPin'+t),pp('32523',[40*t,56,48*t],PY,'ZtopSpacer'+t),pp('6558',[48*t,56,48*t],PY,'ZtopPin2'+t));}const base2=gearLibrary.replace(/\/$/,'')+'/';for(const dir of ['parts','p'])for(const n of fs.readdirSync(base2+dir,{recursive:true})){if(n.endsWith('.dat'))tab.set(n,fs.readFileSync(base2+dir+'/'+n,'utf8').replaceAll(String.fromCharCode(92),'/'));}const M=[];let stator=pp('18939',[0,72,0],[[1,0,0],[0,-1,0],[0,0,-1]],'YS');let gear=pp('32269',[0,72,40],[[1,0,0],[0,0,-1],[0,1,0]],'gear');let motor=pp('qc99455/99535c01',[0,80,40],[[-1,0,0],[0,0,-1],[0,-1,0]],'motor');console.log('motor',bb(motor.g),'gear',bb(gear.g),'stator',bb(stator.g));const hub=pp('qc99455/99543',[0,80,40],[[-1,0,0],[0,0,-1],[0,-1,0]],'hub');const shaft=pp('87083',[0,76,40],[[0,-1,0],[1,0,0],[0,0,1]],'shaft');console.log('hub',bb(hub.g),'shaft',bb(shaft.g));const rot=(g,a,o=[0,0,40])=>g.map(t=>t.map(v=>{let r=a*Math.PI/180;let x=v[0]-o[0],z=v[2]-o[2];return [o[0]+x*Math.cos(r)+z*Math.sin(r),v[1],o[2]-x*Math.sin(r)+z*Math.cos(r)]}));const ymount=[];const mb=[[0,1,0],[1,0,0],[0,0,-1]];for(const t of [-1,1]){ymount.push(pp('32316',[16*t,84,40],mb,'motorSide'+t));for(let z of [32,48])ymount.push(pp('2780',[12*t,84,z],e,'mount'+z+','+t));}for(const t of [-1,1]){ymount.push(pp('32523',[16*t,88,0],[[0,0,-1],[0,1,0],[1,0,0]],'statorcross'+t),pp('2780',[16*t,84,0],PY,'statorpin'+t));}for(const t of [-1,1]){ymount.push(pp('32524',[24*t,84,40],mb,'longside'+t),pp('2780',[20*t,84,24],e,'longsidepin24'+t),pp('2780',[20*t,84,56],e,'longsidepin56'+t));}for(const t of [-1,1]){ymount.push(pp('32525',[24*t,92,48],mb,'outerlong'+t));for(let z of [32,48])ymount.push(pp('2780',[24*t,88,z],PY,'outerpin'+z+','+t));}for(const t of [-1,1]){ymount.push(pp('32524',[24*t,100,32],mb,'nextlong'+t));for(let z of [16,24])ymount.push(pp('2780',[24*t,96,z],PY,'nextpin'+z+','+t));}for(const t of [-1,1]){ymount.push(pp('32523',[16*t,96,0],[[0,0,-1],[0,1,0],[1,0,0]],'statorSecond'+t),pp('2780',[8*t,92,0],PY,'statorSecondpin8'+t));}for(const t of [-1,1]){ymount.push(pp('32525',[24*t,108,0],mb,'upperlong'+t));for(let z of [8,32])ymount.push(pp('2780',[24*t,104,z],PY,'upperlongpin'+z+','+t));ymount.push(pp('6558',[24*t,100,0],PY,'statorReturn'+t));}for(const t of [-1,1]){ymount.push(pp('11478',[24*t,102,0],[[0,0,-1],[0,1,0],[1,0,0]],'returnThin'+t));}
const b=[[0,1,0],[0,0,1],[1,0,0]],p=[32.05,-4,0];const pad=pp('45590',p,b,'pad');let rad=0,frontA=0;for(const t of pad.g){for(const v of t)rad=Math.max(rad,Math.hypot(v[1],v[2]));if(t.every(v=>Math.abs(v[0]-28.05)<1e-7))frontA+=Math.abs(cross(sub(t[1],t[0]),sub(t[2],t[0]))[0])/2}console.log('actual rubber pad',bb(pad.g),'radial',rad,'front planar area',frontA);const P=[pad,...[-4,4].map(y=>pp('87083',[44.25,y,0],e,'ax'+y)),pp('6536',[56,-4,0],e,'holder-'),pp('6536',[56,4,0],[[1,0,0],[0,-1,0],[0,0,-1]],'holder+')];for(const y of [-12,12]){P.push(pp('32316',[64,y,8],A,'root'+y),pp('2780',[56,y,4],PZ,'pin'+y))};P.push(pp('32525',[72,0,16],B,'bridge'),pp('2780',[72,-12,12],PZ,'crosspin-'),pp('2780',[72,12,12],PZ,'crosspin+'));for(const p of P)for(const q of P)if(p.name>q.name){let x=crossing(p.g,q.g);if(x)console.log('contact',p.name,q.name,x)};for(const p of P)console.log(p.name,bb(p.g));P.push(pp('32524',[80,28,32],PY,'rise'),pp('2780',[76,28,16],e,'rise-pin'));P.push(pp('32523',[88,28,48],PY,'rise2'),pp('2780',[84,28,40],e,'rise2-pin24'),pp('2780',[84,28,48],e,'rise2-pin48'),pp('32524',[96,52,56],ZB,'corner'),pp('2780',[92,28,56],e,'corner-side-pin'),pp('2780',[96,64,60],PZ,'corner-root'));P.push(pp('32524',[80,-28,32],PY,'rise-other'),pp('2780',[76,-28,16],e,'rise-other-pin'),pp('32523',[88,-28,48],PY,'rise2-other'),pp('2780',[84,-28,40],e,'other-pin40'),pp('2780',[84,-28,48],e,'other-pin48'),pp('32524',[96,-52,56],ZB,'corner-other'),pp('2780',[92,-28,56],e,'other-side-pin'),pp('2780',[96,-64,60],PZ,'other-corner-root'));const old=moving.filter(q=>!['tip','seat','secondkey','frontthin','frontshort'].some(n=>q.name.startsWith(n))&&!q.name.startsWith('front-seat-pin'));
const Xmoving=[...old,...P], Xstill=parts, Ymoving=all, Ystill=[...ymount,motor,hub,shaft,gear,stator];
const rX=(g,a,d=0)=>g.map(t=>t.map(v=>{let r=a*Math.PI/180;return [v[0]+d,v[1]*Math.cos(r)-v[2]*Math.sin(r),v[1]*Math.sin(r)+v[2]*Math.cos(r)]}));const rZ=(g)=>g.map(t=>t.map(v=>[-v[2],v[1],v[0]])); const transY=(g,d)=>g.map(t=>t.map(v=>[v[0],v[1]+d,v[2]]));

const ppad=pp('45590',[32.05,-4,0],A,'ppad');const Passive=[ppad];for(let y of [-4,4])Passive.push(pp('87083',[44.25,y,0],e,'ax'+y),pp('6536',[56,y,0],y<0?e:[[1,0,0],[0,-1,0],[0,0,-1]],'hold'+y),pp('2780',[56,y*3,4],PZ,'pin'+y));Passive.push(pp('32524',[56,4,8],B,'headboard'));const pshaft=pp('3707',[100,0,0],e,'pshaft');const headlink=pp('6536',[64,0,0],e,'headlink');const B2=[[0,1,0],[1,0,0],[0,0,-1]];const h2=pp('6536',[72,0,0],[[1,0,0],[0,0,-1],[0,1,0]],'headlink2');Passive.push(pshaft,h2,pp('32524',[72,4,16],B,'rearboard'),pp('32524',[64,4,8],B,'midboard'),pp('2780',[60,20,8],e,'p20'),pp('2780',[60,-20,8],e,'pm20'),pp('2780',[72,0,12],PZ,'linkpin'));Passive.push(pp('32524',[64,4,16],B,'spacer'),pp('2780',[64,4,12],PZ,'new4'),pp('2780',[64,28,12],PZ,'new28'),pp('2780',[68,12,16],e,'new12'),pp('2780',[68,-12,16],e,'newm12'));Passive.push(pp('32523',[96,0,0],B,'bearing1'),pp('32523',[112,0,0],B,'bearing2'),pp('3713',[88,0,0],A,'thrust1'),pp('3713',[120,0,0],A,'thrust2'));const pbearings=Passive.splice(Passive.length-4,2);for(const b of [...pbearings])for(const y of [-8,8])pbearings.push(pp('2780',[b.p[0],y,4],PZ,'bearing-pin'+b.p[0]+y));pbearings.push(pp('32316',[104,-8,8],A,'rail1'),pp('32316',[104,8,8],A,'rail2'));
const flip=g=>g.map(t=>t.map(v=>[-v[0],v[1],-v[2]])); const mk=(axis,sign,a,d)=>{let active=sign===1,ms=active?Xmoving:Passive,ss=active?Xstill:pbearings;let o=[...ms.map(p=>({...p,g:rX(p.g,a,d)})),...ss.map(p=>({...p,g:rX(p.g,0,d)}))];if(sign<0)o=o.map(p=>({...p,g:flip(p.g)}));if(axis==='Z')o=o.map(p=>({...p,g:rZ(p.g)}));return o};const test=(A,B)=>{let C=[];for(const p of A)for(const q of B){let v=crossing(p.g,q.g);if(v)C.push([p.name,q.name,v])}return C;};

const guideMove=[],guideFix=[];const XB=[[0,0,-1],[0,1,0],[1,0,0]];for(const t of [-1,1])for(const zz of [-24,24]){for(const yy of [116,124,132])guideMove.push(pp('32523',[32*t,yy,zz],XB,'gb'+t+','+zz+','+yy));guideMove.push(pp('2780',[24*t,112,zz],PY,'basepin'+t+','+zz),pp('6558',[32*t,124,zz],PY,'triple'+t+','+zz));guideFix.push(pp('3708',[40*t,148,zz],PY,'guide'+t+','+zz));for(const yy of [104,192])guideFix.push(pp('32523',[48*t,yy,zz],XB,'fixedBearing'+t+','+zz+','+yy));}

const rails=[];for(const t of [-1,1])for(const zz of [-24,24]){for(const yy of [104,192]){rails.push(pp('32523',[56*t,yy,zz+8],ZB,'lateral'+t+','+yy+','+zz),pp('2780',[48*t,yy,zz+4],PZ,'stfix'+t+','+yy+','+zz));}rails.push(pp('32278',[56*t,148,zz+16],ZB,'vertical'+t+','+zz));rails.push(pp('2780',[56*t,104,zz+12],PZ,'verticalpin'+t+',104,'+zz));}
const roof=[];for(const zz of [-24,24]){roof.push(pp('32278',[0,192,zz+24],A,'roof'+zz));for(const t of [-1,1])roof.push(pp('6558',[56*t,192,zz+16],PZ,'roofpin'+t+','+zz));}

const fixedY=[...guideFix,...rails,...roof];console.log('GUIDE',JSON.stringify(guideFix.slice(0,3).map(p=>[p.name,bb(p.g)])));const fixedX=mountparts, fixedZ=mountparts.map(p=>({...p,g:rZ(p.g)}));console.log('full fixed XZ cross',JSON.stringify(test(fixedX,fixedZ).slice(0,40)));
const Xkeep=fixedX.filter(p=>!['front-transfer','oldroot','newfront-pin','spacer-original'].some(n=>p.name.startsWith(n))),Zkeep=fixedZ.filter(p=>!['front-transfer','oldroot','newfront-pin','spacer-original'].some(n=>p.name.startsWith(n)));
const joint=[];for(const y of [-128])for(const v of [-24,24]){joint.push(pp('32278',[0,y,v],A,'groundX'+y+','+v));joint.push(pp('32278',[v,y-8,0],[[0,1,0],[1,0,0],[0,0,-1]],'groundZ'+y+','+v));}for(const x of [40,48])for(const z of [-24,24])joint.push(pp('2780',[x,-124,z],PY,'rootX'+x+','+z));for(const z of [40,48])for(const x of [-24,24])joint.push(pp('6558',[x,-128,z],PY,'rootZ'+x+','+z));for(const x of [-24,24])for(const z of [-24,24])joint.push(pp('2780',[x,-132,z],PY,'groundpin'+x+','+z));for(const z of [40,48])for(const x of [-24,24])joint.push(pp('32523',[x,-128,z],XB,'zspacer'+x+','+z));

for(let i=0;i<pbearings.length;i++)if(pbearings[i].name.startsWith('rail'))pbearings[i]=pp('32278',[144,pbearings[i].p[1],8],A,pbearings[i].name);

const passiveCarriage=[];for(const x of [176,192]){passiveCarriage.push(pp('32525',[x,-16,16],ZB,'pdrop'+x));for(const yy of [-8,8])passiveCarriage.push(pp('2780',[x,yy,12],PZ,'pdrop-pin'+x+','+yy));}for(const yy of [-24,-40]){passiveCarriage.push(pp('32278',[200,yy,24],A,'pmobile'+yy));for(const x of [176,192])passiveCarriage.push(pp('2780',[x,yy,20],PZ,'pmobile-pin'+x+','+yy));}
const pfix=[];for(const yy of [-24,-40]){pfix.push(pp('32316',[256,yy,32],A,'pouter'+yy),pp('32523',[256,yy,16],A,'pinner'+yy));}for(const xx of [248,264]){pfix.push(pp('32316',[xx,-32,40],ZB,'poutbar'+xx),pp('32316',[xx,-32,8],ZB,'pinbar'+xx));for(const yy of [-24,-40])pfix.push(pp('2780',[xx,yy,36],PZ,'poutpin'+xx+','+yy),pp('2780',[xx,yy,12],PZ,'pinpin'+xx+','+yy));}
const finalFixed=[...Xkeep,...Zkeep,...joint,...fixedY,...pfix.map(p=>({...p,g:flip(p.g)})),...pfix.map(p=>({...p,g:rZ(flip(p.g))}))];
const groups={ground:finalFixed, XpRotor:Xmoving, XpCarriage:Xstill, XnRotor:Passive.map(p=>({...p,g:flip(p.g)})), XnCarriage:[...pbearings,...passiveCarriage].map(p=>({...p,g:flip(p.g)})), ZpRotor:Xmoving.map(p=>({...p,g:rZ(p.g)})), ZpCarriage:Xstill.map(p=>({...p,g:rZ(p.g)})), ZnRotor:Passive.map(p=>({...p,g:rZ(flip(p.g))})),ZnCarriage:[...pbearings,...passiveCarriage].map(p=>({...p,g:rZ(flip(p.g))})),Ycap:Ymoving,Ycarriage:[...Ystill,...guideMove]};




const pbase=[];for(const x of [248,264]){
pbase.push(pp('32278',[x,-72,48],ZB,'pbaseLeg'+x));for(const y of [-24,-40])pbase.push(pp('6558',[x,y,40],PZ,'pbaseLegpin'+x+','+y));
}
for(const y of [-112,-120]){pbase.push(pp('32278',[208,y,56],A,'pbaseRail'+y));for(const x of [248,264])pbase.push(pp('2780',[x,y,52],PZ,'pbaseRailpin'+x+','+y));}
for(let i=pfix.length-1;i>=0;i--)if(pfix[i].name.startsWith('poutpin'))pfix.splice(i,1);
const extend=[];for(const y of [-112,-120]){extend.push(pp('32278',[104,y,64],A,'ext'+y));for(const x of [152,160])extend.push(pp('2780',[x,y,60],PZ,'extpin'+x+','+y));}
const gext=[];for(const y of [-112,-120]){gext.push(pp('32316',[64,y,72],A,'ext2'+y));for(const x of [72,80])gext.push(pp('2780',[x,y,68],PZ,'ext2pin'+x+','+y));}

const pnew=[...pbase,...extend,...gext];const Xneg=pnew.map(p=>({...p,g:flip(p.g),name:'X-'+p.name})),Zneg=pnew.map(p=>({...p,g:rZ(flip(p.g)),name:'Z-'+p.name}));

const bridge=[];for(const x of [48,56]){bridge.push(pp('32525',[-x,-136,-48],PY,'Xroot'+x),pp('2780',[-x,-132,-24],PY,'oldpin'+x),pp('32523',[-x,-128,-72],PY,'shim'+x),pp('6558',[-x,-128,-72],PY,'newpin'+x));}
console.log('bridge to new root',JSON.stringify(test(bridge,[...Xneg,...Zneg])));console.log('bridge to old root',JSON.stringify(test(bridge,[...joint,...Xkeep,...Zkeep])));console.log('bridge own',JSON.stringify(bridge.flatMap((p,i)=>test([p],bridge.slice(0,i)))));
const zBridge=[];for(const x of [48,56]){zBridge.push(pp('32525',[48,-144,-x],[[0,0,-1],[0,1,0],[1,0,0]],'Zroot'+x),pp('2780',[24,-140,-x],PY,'Zoldpin'+x),pp('32523',[72,-136,-x],[[0,0,-1],[0,1,0],[1,0,0]],'Zshim'+x),pp('32523',[72,-128,-x],[[0,0,-1],[0,1,0],[1,0,0]],'ZshimB'+x),pp('6558',[72,-128,-x],PY,'Znewpin'+x),pp('2780',[80,-140,-x],PY,'Zlowpin'+x));}

groups.ground=[...Xkeep,...Zkeep,...joint,...fixedY,...pfix.map(p=>({...p,g:flip(p.g),name:'Xn-'+p.name})),...pfix.map(p=>({...p,g:rZ(flip(p.g)),name:'Zn-'+p.name})),...Xneg,...Zneg,...bridge,...zBridge];


const TT=[];for(const si of [1]){
TT.push(pp('32524',[56*si,144,-16],ZB,'Yanchor'+si));for(const y of [140,148])TT.push(pp('2780',[56*si,y,-12],PZ,'Yanchor-pin'+si+','+y));
for(const y of [128,160]){TT.push(pp('32278',[112*si,y,-24],A,'Ywing'+si+','+y),pp('2780',[56*si,y,-20],PZ,'Ywing-pin'+si+','+y));}}

const extw=[];for(const si of [1])for(const y of [128,160]){extw.push(pp('32278',[208*si,y,-32],A,'extw'+si+','+y));for(const x of [160,168])extw.push(pp('2780',[x*si,y,-28],PZ,'extwPin'+si+','+y+','+x));}const posts=[];for(const si of [1]){
for(const x of [248,264]){posts.push(pp('32278',[si*x,104,-40],ZB,'YP1'+si+','+x));for(const y of [128,160])posts.push(pp('2780',[si*x,y,-36],PZ,'YP1pin'+si+','+x+','+y));posts.push(pp('32278',[si*x,8,-48],ZB,'YP2'+si+','+x));for(const y of [48,56])posts.push(pp('2780',[si*x,y,-44],PZ,'YP2pin'+si+','+x+','+y));posts.push(pp('32278',[si*x,-88,-56],ZB,'YP3'+si+','+x));for(const y of [-32,-40])posts.push(pp('2780',[si*x,y,-52],PZ,'YP3pin'+si+','+x+','+y));}}


const f=[];for(const x of [248,264]){
f.push(pp('32524',[x,-112,-64],ZB,'Yfoot'+x));}
for(const y of [-104,-112]){f.push(pp('32278',[216,y,-72],A,'footRail'+y));for(const x of [248,264])f.push(pp('6558',[x,y,-64],PZ,'footRailpin'+x+','+y));}

const fj=[];for(const x of [176,184]){fj.push(pp('32278',[x,-120,-16],PY,'YbottomJoin'+x));fj.push(pp('6558',[x,-112,-72],PY,'footInPin'+x));for(const z of [-24,24])fj.push(pp('2780',[x,-116,z],PY,'rootFpin'+x+','+z));}

groups.ground.push(...TT,...extw,...posts,...f,...fj);


const yturn=(g,a,o=[0,0,0])=>rot(g,a,o);const rz=(g,a,d)=>rZ(rX(g,a,d));
const pose=(k,a,d)=>{const path=groups[k];let r=[];for(const p of path){let g=p.g;if(k.startsWith('X')){const rotA=k.endsWith('Rotor')?a:0;g=rX(g,rotA,k[1]==='p'?d:-d);}else if(k.startsWith('Z')){g=rZ(rX(rZ(rZ(rZ(g))),k.endsWith('Rotor')?a:0,k[1]==='p'?d:-d));}else if(k==='Ycap')g=transY(rot(g,a,[0,0,0]),d);else if(k==='Ycarriage')g=transY(['gear','hub','shaft'].includes(p.name)?rot(g,-3*a):g,d);r.push({...p,g,name:k+':'+p.name});}return r;};
const assembly=(axis,qa,d)=>[...pose(axis+'pRotor',qa,d),...pose(axis+'pCarriage',0,d),...pose(axis+'nRotor',qa,d),...pose(axis+'nCarriage',0,d)];
const Y=(qa,d)=>[...pose('Ycap',qa,d),...pose('Ycarriage',qa,d)];
const check=(label,x,z,y)=>{const hits=[...test(x,z),...test(x,y),...test(z,y),...test(x,groups.ground),...test(z,groups.ground),...test(y,groups.ground)];if(hits.length)console.log(label,hits.length,JSON.stringify(hits.slice(0,6)));return hits.length;};




const Cb=[[0,0,1],[1,0,0],[0,1,0]];const localCrank=pp('11478',[0,16,6],ZB,'crank'); console.log('crank raw',JSON.stringify(bb(localCrank.g)));
const rzz=(g,a)=>g.map(t=>t.map(v=>{let r=a*Math.PI/180;return [v[0]*Math.cos(r)-v[1]*Math.sin(r),v[0]*Math.sin(r)+v[1]*Math.cos(r),v[2]]}));
const poseCrank=(q,sg)=>{let a=sg*q;return rzz(localCrank.g,-q+(sg<0?180:0)).map(t=>t.map(v=>[v[0],v[1],sg*v[2]]));};
const chain=(q,sg)=>{let rr=q*Math.PI/180,ax=24*Math.sin(rr)*sg,ay=24*Math.cos(rr)*sg,bx=(24*Math.sin(rr)+Math.sqrt(32**2-(24*Math.cos(rr))**2))*sg;let center=[(ax+bx)/2,ay/2,12*sg];let angle=Math.atan2(-ay,bx-ax);let rotm=[[Math.cos(angle),Math.sin(angle),0],[-Math.sin(angle),Math.cos(angle),0],[0,0,1]];let g=shape('32316',[0,0,0],A).map(t=>t.map(v=>add(tr(v,rotm),center)));return {name:'rod'+sg,g,a:[ax,ay,8*sg],b:[bx,0,16*sg]};};

const pinShape=(p)=>shape('6558',p,[[0,0,1],[0,1,0],[-1,0,0]]);

const centralAx=pp('3707',[0,0,0],[[0,0,1],[0,1,0],[-1,0,0]],'center-axis');
const fixedCrank=[];for(const z of [-24,24]){fixedCrank.push(pp('32525',[0,0,z],ZB,'shaft-bearing'+z));}

const mount=[];for(const z of [-24,24]){for(const y of [-32,32]){mount.push(pp('32525',[0,y,z+(z>0?8:-8)],A,'crossRoot'+z+','+y),pp('2780',[0,y,z+(z>0?4:-4)],PZ,'crossPin'+z+','+y));}}

const pillars=[];for(const x of [-24,24])for(const y of [-32,32]){pillars.push(pp('32278',[x,y+(y>0?8:-8),0],e,'pillar'+x+','+y));for(const z of [-32,32])pillars.push(pp('2780',[x,y+(y>0?4:-4),z],PY,'pillarPin'+x+','+y+','+z));}



const child=require('node:child_process'),gearRoot=library.replace(/\/$/,'')+'/../axial/ldraw/';
for(const f of ['94925']){let p=gearRoot+f+'.zip';for(const n of child.execFileSync('unzip',['-Z1',p],{encoding:'utf8'}).split('\n').filter(n=>n.endsWith('.dat'))){tab.set(n.split('/').slice(1).join('/'),child.execFileSync('unzip',['-p',p,n],{encoding:'utf8'}).replaceAll(String.fromCharCode(92),'/'));}}
const shaft2=pp('3708',[0,0,0],[[0,0,1],[0,1,0],[-1,0,0]],'12L');const G1=pp('94925',[0,0,32],e,'G1'),G2=pp('94925',[0,-16,32],e,'G2');


const D=[];for(const z of [24,40]){D.push(pp('32525',[0,-16,z],A,'driverBearing'+z));}
for(const x of [-16,16]){D.push(pp('32523',[x,-8,48],ZB,'drivBridge'+x));for(const y of [-16,0])D.push(pp('2780',[x,y,44],PZ,'drivBridgePin'+x+','+y));}

const DB=[];DB.push(pp('32525',[0,0,40],A,'centralBackBearing'));



const fixed2=fixedCrank.filter(p=>p.name!=='shaft-bearing24');fixed2.push(pp('32278',[0,0,24],ZB,'dualBearing24'));for(let i=D.length-1;i>=0;i--)if(D[i].name==='driverBearing24')D.splice(i,1);


const backTie=[];for(const x of [-16,16]){backTie.push(pp('32525',[x,8,56],ZB,'rearCross'+x));for(const y of [-16,0]){let idx=D.findIndex(p=>p.name==='drivBridgePin'+x+','+y);D.splice(idx,1);backTie.push(pp('6558',[x,y,48],PZ,'rearCrossPin'+x+','+y));}}

const rootLink=[];for(const y of [-32])for(const x of [-16,16]){rootLink.push(pp('32525',[x,y-8,48],e,'rootlink'+y));for(const z of [32,56])rootLink.push(pp('2780',[x,y-4,z],PY,'rootlinkpin'+y+','+z));}



const extension=[];for(const sg of [-1,1]){extension.push(pp('32278',[80*sg,0,28*sg],A,'longPush'+sg));for(const x of [24,32])extension.push(pp(x===24?'6558':'2780',[x*sg,0,x===24?20*sg:24*sg],PZ,'pushpin'+sg+','+x));}

const eps=24,origin=[0,-96,0]; // near closed push rods relative to wheel axes
const globalG=g=>moved(g,origin);





const Xorigin=[0,-64,0];const Zorigin=[-72,-72,0];const Xmod=[...D,...DB,...backTie,...rootLink,...fixed2,...mount,...pillars].map(p=>({...p,g:moved(p.g,Xorigin)}));const Zmod=[...D,...DB,...backTie,...rootLink,...fixed2,...mount,...pillars].map(p=>({...p,g:moved(rZ(p.g),Zorigin)}));
const Froot=[];for(const x of [-24,24]){Froot.push(pp('32523',[x,-112,56],e,'drivebase-spacer'+x));Froot.push(pp('2780',[x,-108,56],PY,'drivebase-pin1'+x));Froot.push(pp('2780',[x,-116,64],PY,'drivebase-pin2'+x));}



const Zroot=[];for(const z of [-24,24]){Zroot.push(pp('32523',[-24,-120,z],[[0,0,-1],[0,1,0],[1,0,0]],'Zbase'+z));for(const x of [-32,-16])Zroot.push(pp('6558',[x,-120,z],PY,'Zthrough'+x+','+z));}


const fixedDrive=[...Xmod,...Zmod,...Froot,...Zroot];

const Pext=[];for(const sg of [-1,1]){Pext.push(pp('32278',[(24+152)*sg,0,36*sg],A,'Pext'+sg));for(const x of [24+104,24+112])Pext.push(pp('2780',[x*sg,0,32*sg],PZ,'Pextpin'+sg+','+x));}

const roott=[];for(const sg of [-1,1]){for(const x of (sg===1?[24+144,24+152]:[24+144,24+152])){roott.push(pp('32525',[x*sg,-40,44*sg],ZB,'rodUp'+sg+','+x));roott.push(pp('2780',[x*sg,-64,40*sg],PZ,'rodUpPin'+sg+','+x));}}

const ret=[];for(const sg of [-1,1]){ret.push(pp('32316',[184*sg,-24,36*sg],A,'crossTop'+sg));for(const x of [168,176])ret.push(pp('2780',[x*sg,-24,40*sg],PZ,'topUp'+sg+','+x));for(const x of (sg===1?[192,200]:[184,200])){ret.push(pp('11478',[sg*x,-24,30*sg],ZB,'thinTie'+sg+','+x));ret.push(pp('6558',[x*sg,-24,28*sg],PZ,'carTie'+sg+','+x));}}
const zp=[...extension,...Pext].map(p=>({...p,g:moved(rZ(p.g),Zorigin)}));const ztop=[];const Bx=[[0,1,0],[1,0,0],[0,0,-1]];for(const sg of [-1,1]){const x=-72-sg*36;for(const z of [168,176]){const eye=x-sg*8;ztop.push(pp('15100',[eye,-72,sg*z],[[ sg,0,0],[0,1,0],[0,0,sg]],'zeye'+sg+','+z));ztop.push(pp('32278',[sg===1?-64:32,-80,sg*z],[[0,0,-1],[0,1,0],[1,0,0]],'zlink'+sg+','+z));ztop.push(pp('2780',[eye,-76,sg*z],PY,'zlinkPin'+sg+','+z));}}const zdown=[];for(const sg of [-1,1]){let hx=sg===1?-48:48;for(const z of [168,176]){let eye=sg===1?-40:40;zdown.push(pp('15100',[eye,-68,sg*z],[[0,-1,0],[sg,0,0],[0,0,sg]],'zbasEye'+sg+','+z));zdown.push(pp('32525',[hx,-28,sg*z],B,'zup'+sg+','+z));zdown.push(pp('2780',[hx+sg*4,-68,sg*z],e,'zzbase'+sg+','+z));}}const zf=[];for(const sg of [-1,1]){zf.push(pp('32316',[-40*sg,-24,184*sg],Bx,'zback'+sg));for(const z of [168,176])zf.push(pp('2780',[-44*sg,-24,z*sg],e,'zbackpin'+sg+','+z));for(const z of (sg===1?[192,200]:[184,200])){zf.push(pp('32523',[-32*sg,-24,z*sg],ZB,'ztie'+sg+','+z));zf.push(pp('6558',[-32*sg,-24,z*sg],e,'ztiepin'+sg+','+z));}}const zd=[...zp,...ztop,...zdown,...zf];const xd=[...extension.map(p=>({...p,g:moved(p.g,Xorigin)})),...Pext.map(p=>({...p,g:moved(p.g,Xorigin)})),...roott,...ret];const bxpos=q=>{let r=q*Math.PI/180;return 24*Math.sin(r)+Math.sqrt(1024-(24*Math.cos(r))**2)};const solve=x=>{let lo=0,hi=70;for(let i=0;i<60;i++){let m=(lo+hi)/2;if(bxpos(m)<x)lo=m;else hi=m;}return (lo+hi)/2;};const q0=solve(24),q1=solve(48);const shaftB=pp('3706',[0,-16,40],PZ,'inputshaft');function crankset(d,ax){const q=solve(24+d),m=[];for(const sg of [-1,1]){let c=chain(q,sg);m.push({name:'crank'+sg,g:poseCrank(q,sg)},c,{name:'aPin'+sg,g:pinShape(c.a)},pp('32523',[c.b[0]+8*sg,0,20*sg],A,'bEar'+sg));}const gg=[...m,{...G1,g:rzz(G1.g,q-q0)},{...G2,g:moved(rzz(moved(G2.g,[0,16,0]),-(q-q0)+11.25),[0,-16,0])},{...shaft2,g:rzz(shaft2.g,q)},{...shaftB,g:moved(rzz(moved(shaftB.g,[0,16,0]),-q),[0,-16,0])}];return gg.map(p=>({...p,g:ax==='X'?moved(p.g,Xorigin):moved(rZ(p.g),Zorigin),name:ax+'D:'+p.name}));}const yR=[];for(const sg of [-1,1]){for(const z of [-24,24]){yR.push(pp('32523',[sg*24,140,z],PY,'Yrear'+sg+','+z));}yR.push(pp('32525',[sg*24,148,0],[[0,1,0],[1,0,0],[0,0,-1]],'Ycross'+sg));for(const z of [-24,24])yR.push(pp('6558',[sg*24,140,z],PY,'YcrossPin'+sg+','+z));}const yy=[];for(const sg of [-1,1]){for(const z of [8,16]){yy.push(pp('15100',[sg*24,156,z],[[0,-1,0],[0,0,1],[1,0,0]],'Yey'+sg+','+z));yy.push(pp('6558',[sg*32,156,z],e,'YoutPin'+sg+','+z));}yy.push(pp('32523',[sg*32,156,16],e,'Ypush'+sg));}let yp=[...yR,...yy];const ylong=[];for(const sg of [-1,1]){for(const z of [8,16])ylong.push(pp('32525',[sg*40,196,z],B,'Ylong'+sg+','+z));}const Yend=[];for(const z of [8,16]){Yend.push(pp('32278',[0,244,z],A,'Yend'+z));for(const x of [-40,40])Yend.push(pp('2780',[x,240,z],PY,'YendPin'+x+','+z));}const Yact=[];for(const z of [8,16]){Yact.push(pp('15100',[0,252,z],[[0,-1,0],[0,0,1],[1,0,0]],'Yacteye'+z));}const YC=[];for(const z of [8,16])YC.push(pp(z===16?'6558':'2780',[z===16?8:4,252,z],e,'YCpin'+z));YC.push(pp('32523',[8,252,16],e,'YCblock'));const support=[];for(const x of [-8,32]){for(const y of [292,300]){support.push(pp('15100',[x+(x<0?-8:8),y,16],[[x<0?1:-1,0,0],[0,0,1],[0,x<0?-1:1,0]],'ybTie'+x+','+y));}}const yf=[];for(const x of [-16,40]){yf.push(pp('32278',[x,248,40],ZB,'YfixedBack'+x));yf.push(pp('2780',[x,192,44],PZ,'YroofPin'+x));}const ya=[];for(const x of [-16,40]){for(const y of [292,300]){ya.push(pp('15100',[x,y,32],[[0,0,1],[1,0,0],[0,1,0]],'YrearPocket'+x+','+y));ya.push(pp('2780',[x,y,24],PZ,'YrearPin'+x+','+y));}}const xb=[];const eb=[[-1,0,0],[0,0,1],[0,1,0]];xb.push(pp('99617c01',[168,0,-40],eb,'Xhub'),pp('32269',[108,0,-40],[[0,1,0],[0,0,1],[1,0,0]],'Xgear'),pp('3707',[136,0,-40],e,'Xaxle'));const mm=[];mm.push(pp('32525',[148,64,-40],B,'MotorSide'));for(const y of [56,72])mm.push(pp('2780',[152,y,-40],e,'MP'+y));const rr=[];for(const y of [32,40]){rr.push(pp('15100',[140,y,-40],e,'MSeye'+y));}const mbase=[];mbase.push(pp('32525',[188,64,-40],B,'MSside2'));for(const y of [56,72])mbase.push(pp('2780',[184,y,-40],e,'MSside2Pin'+y));const fbase=[];fbase.push(pp('32525',[196,24,-48],ZB,'Mback'));for(const y of [40,48]){fbase.push(pp('15100',[196,y,-40],[[-1,0,0],[0,1,0],[0,0,-1]],'Meye'+y));fbase.push(pp('2780',[196,y,-44],PZ,'Mpin'+y));}const fbase2=[];fbase2.push(pp('32525',[196,-8,-56],ZB,'Mback2'));for(const y of [0,8])fbase2.push(pp('2780',[196,y,-52],PZ,'Mback2pin'+y));const fbase3=[];fbase3.push(pp('15100',[196,-24,-48],[[0,0,-1],[1,0,0],[0,-1,0]],'Mbottom'));const fbase4=[];fbase4.push(pp('32523',[196,-32,-40],[[0,1,0],[1,0,0],[0,0,-1]],'Mroot'));fbase4.push(pp('2780',[196,-32,-48],PY,'Mrootpin'));const last=[];last.push(pp('11478',[190,-32,-32],[[0,1,0],[1,0,0],[0,0,-1]],'halfgrid'));last.push(pp('32524',[184,-32,-32],[[0,1,0],[1,0,0],[0,0,-1]],'gridReturn'));for(const z of [-40,-32])last.push(pp('6558',[190,-32,z],e,'gridPin'+z));const last2=[];for(const z of [-16,-8]){last2.push(pp('15100',[176,-32,z],e,'gridEye'+z));}const last3=[];last3.push(pp('32524',[176,-40,-8],[[0,1,0],[1,0,0],[0,0,-1]],'gridcross'));for(const z of [-16,-8])last3.push(pp('2780',[176,-36,z],PY,'gridcp'+z));const last4=[];last4.push(pp('32525',[176,-48,-8],[[0,1,0],[1,0,0],[0,0,-1]],'gridroot'));for(const z of [0,8])last4.push(pp('2780',[176,-44,z],PY,'gridrootpin'+z));let last5=[];for(const z of [-24,-16]){last5.push(pp('32523',[176,-56,z],A,'gridfoot'+z));last5.push(pp('2780',[176,-52,z],PY,'gridfootpin'+z));}let last6=[];for(const z of [-24,-16]){last6.push(pp('32525',[200,-64,z],A,'gridfootB'+z));for(const x of [168,184])last6.push(pp('2780',[x,-60,z],PY,'gridfootBpin'+x+','+z));}let last7=[];for(const x of [200,208]){last7.push(pp('32525',[x,-48,-8],ZB,'gridup'+x));last7.push(pp('2780',[x,-64,-12],PZ,'griduppin'+x));}let last8=[];for(const x of [200,208]){last8.push(pp('32523',[x,-24,-16],ZB,'gridup2'+x));last8.push(pp('2780',[x,-24,-12],PZ,'gridup2pin'+x));}let last9=[];for(const x of [200,208]){last8.splice(last8.findIndex(p=>p.name==='gridup2pin'+x),1);last9.push(pp('6558',[x,-24,-16],PZ,'gridup3pin'+x));}const mountCandidate=[...mbase,...fbase,...fbase2,...fbase3,...fbase4,...last,...last2,...last3,...last4,...last5,...last6,...last7,...last8,...last9];const own=mountCandidate.flatMap((p,i)=>test([p],mountCandidate.slice(0,i)));console.log('BODY',JSON.stringify(own.filter(([a,b])=>!(/pin/i.test(a)||/pin/i.test(b)||/eye/i.test(a)||/eye/i.test(b)||a==='Mbottom'||b==='Mbottom'))));console.log('PINPIN',JSON.stringify(own.filter(([a,b])=>/pin/i.test(a)&&/pin/i.test(b))));console.log('ALL',own.length,JSON.stringify(test(mountCandidate,[...groups.XpCarriage.filter(p=>!p.name.startsWith('motor-pin')),...groups.XpRotor,...xb])));