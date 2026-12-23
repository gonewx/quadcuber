'use strict';
// HOLD: authentic rigid closed Y turner from 45590 pads to single rotor, no radial release yet. Do not command motor.
const fs=require('node:fs');
const [mpd,m2,library]=process.argv.slice(2);if(!mpd||!m2||!library) throw Error('Expected source MPD, baseline and original LDraw part directory arguments');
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
const fix=[];
for(const s of [-1,1]){
 const z=s*24;fix.push(pp('32316',[240,-32,z],A,'outer'+s),pp('32523',[240,-16,z],A,'inner'+s),
 pp('32316',[232,-24,z+8],ZB,'upper'+s),pp('32316',[248,-24,z-8],ZB,'lower'+s));
 for(const y of [-32,-16])fix.push(pp('2780',[232,y,z+4],PZ,'upperpin'+s+','+y),pp('2780',[248,y,z-4],PZ,'lowerpin'+s+','+y))
 for(const x of [224,256])fix.push(pp('40490',[x,-72,z],ZB,'leg'+s+','+x),pp('2780',[x,-36,z],PY,'legtop'+s+','+x),pp('2780',[x,-108,z],PY,'legfoot'+s+','+x))
 fix.push(pp('32278',[200,-112,z],A,'rear-ground'+s),pp('32278',[96,-120,z],A,'middle-ground'+s))
 for(const x of [144,152])fix.push(pp('2780',[x,-116,z],PY,'groundjoint'+s+','+x));
for(const x of [40,48])fix.push(pp('32524',[x,-112,s*40],PY,'front-transfer'+s+','+x),pp('2780',[x,-116,z],PY,'newfront-pin'+s+','+x),pp('6558',[x,-104,s*48],PY,'oldroot'+s+','+x));fix.push(pp('32523',[40,-104,s*48],A,'spacer-original'+s));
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
const path=library.replace(/\/$/,'')+'/';for(const n of fs.readdirSync(path,{recursive:true}))if(n.endsWith('.dat'))tab.set(n,fs.readFileSync(path+n,'utf8').replaceAll(String.fromCharCode(92),'/'));const b=[[0,0,1],[0,1,0],[-1,0,0]],p=[32.05,18.7,-4];const YC=[];for(let sign of [-1,1]){const P=[pp('45590',p,b,'pad')];for(let z of [-4,4])P.push(pp('87083',[44.25,18.7,z],e,'ax'+z),pp('6536',[56,18.7,z],z<0?[[1,0,0],[0,0,1],[0,-1,0]]:[[1,0,0],[0,0,-1],[0,1,0]],'hold'+z),pp('2780',[56,22.7,z*3],PY,'pin'+z));P.push(pp('32524',[56,26.7,4],PY,'headboard'));P.push(pp('32524',[64,26.7,4],PY,'secondboard'));for(const z of [-20,20])P.push(pp('2780',[60,26.7,z],e,'boardpin'+z));for(const z of [-4,12])P.push(pp('32524',[80,34.7,z],A,'radial'+z),pp('2780',[64,30.7,z],PY,'radialpin'+z));P.push(pp('32524',[96,42.7,4],PY,'radialback'));for(let z of [-4,12])P.push(pp('2780',[96,38.7,z],PY,'radialbackpin'+z));for(let p of P)YC.push({...p,name:'side'+sign+p.name,g:p.g.map(t=>t.map(v=>[sign*v[0],v[1],sign*v[2]]))});}
const ring=pp('18938',[0,90.7,0],[[1,0,0],[0,-1,0],[0,0,-1]],'Yring');const frame=[];for(let t of [1]){frame.push(pp('32278',[0,74.7,0],A,'Yrot-'+t),pp('2780',[16*t,78.7,0],PY,'Yringpin'+t),pp('2780',[-16*t,78.7,0],PY,'Yringpin-negative'));}for(let t of [-1,1]){frame.push(pp('32525',[64*t,66.7,0],A,'Yextend'+t));for(let x of [40,48])frame.push(pp('2780',[x*t,70.7,0],PY,'Yextendpin'+x+','+t));}for(let t of [-1,1]){frame.push(pp('32524',[96*t,58.7,4*t],PY,'Ystem'+t),pp('2780',[96*t,62.7,0],PY,'YstemPin'+t),pp('32524',[104*t,58.7,4*t],PY,'Yneck'+t),pp('2780',[100*t,58.7,20*t],e,'YneckPin'+t));}for(let t of [-1,1]){frame.push(pp('2780',[100*t,58.7,12*t],e,'Ynecksecond'+t),pp('32524',[104*t,50.7,4*t],PY,'YlowerStem'+t),pp('2780',[104*t,54.7,28*t],PY,'YverticalPin'+t),pp('2780',[104*t,54.7,-4*t],PY,'YverticalPin2'+t));}for(let t of [-1,1])for(let z of [-12,20])frame.push(pp('2780',[100*t,46.7,z*t],e,'finger-neck-pin'+z+','+t));for(let t of [-1,1]){frame.push(pp('32524',[88*t,58.7,4*t],PY,'Ystem2'+t),pp('2780',[88*t,62.7,0],PY,'YstemPin2'+t));for(let z of [-20,-12])frame.push(pp('2780',[92*t,58.7,z*t],e,'YstemCross'+z+','+t));}let h=[];for(const p of frame){let v=crossing(p.g,ring.g);if(v)h.push([p.name,'ring',v]);for(const q of YC){let v=crossing(p.g,q.g);if(v)h.push([p.name,q.name,v]);}}for(let i=0;i<frame.length;i++)for(let j=0;j<i;j++){let v=crossing(frame[i].g,frame[j].g);if(v)h.push([frame[i].name,frame[j].name,v]);}console.log('Yring span pairs',h.length);const all=[...YC,...frame,ring];let r=0;for(const p of all)for(const t of p.g)for(const v of t)r=Math.max(r,Math.hypot(v[0],v[2]));console.log('pieces',all.length,'radial',r);

