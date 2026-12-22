'use strict';
// Read-only full 74-part X cage candidate, first pose only. Node 20+, Python 3; geometry libraries supplied as inputs.
// Subset only: old shifted stops are removed, no widened members or headed pins are used to assert these rejections.
const fs=require('node:fs');const [mpd,rail,modelPath,officialLDrawZip,gearLibrary]=process.argv.slice(2);
if(!gearLibrary||!officialLDrawZip)throw Error('usage: node X74-centreline-replay.cjs baseline.mpd 41239.dat original-palm.js complete-ldraw.zip gear-library-directory');
let rawText=fs.readFileSync(mpd,'utf8').replaceAll(String.fromCharCode(92),'/'),text=x=>console.log(JSON.stringify(x)),modelText=fs.readFileSync(modelPath,'utf8');
const tab=new Map(rawText.split("0 FILE ").slice(1).map(s=>[s.split("\n",1)[0].trim().toLowerCase(),s]));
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


tab.set("41239.dat",fs.readFileSync(rail,"utf8"));
let model;
new Function('QUADCUBER_3D','globalThis',modelText)({register:c=>{model=c;}},{});
const pm=new Map(model.nodes.map(u=>[u.id,u])),jm=new Map(model.joints.map(j=>[j.nodeId,j]));
const pose={...model.actions.find(a=>a.id==='palm-seat').frames[0].pose,'z-p-slide':0,'z-n-slide':0};
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const qaxis=(axis,d)=>[...times(axis,Math.sin(d*Math.PI/360)),Math.cos(d*Math.PI/360)];
const rot=(p,q)=>{const w=q[3],a=q.slice(0,3),u=cross(a,p);return add(p,times(add(times(u,w),cross(a,u)),2));};
const cache=new Map();
function flatten(n,d=0){
 if(cache.has(n.id))return cache.get(n.id);
 let q=n.quaternion,p=n.position;
 const k=jm.get(n.id);
 if(k){if(k.type==='prismatic')p=add(p,rot(times(k.axis,k.nodeId==='center-palm'?d:pose[k.id]),q));else q=qm(q,qaxis(k.axis,pose[k.id]??0));}
 if(n.parent){const [r,s]=flatten(pm.get(n.parent),d);p=add(r,rot(p,s));q=qm(s,q);}
 cache.set(n.id,[p,q]);return [p,q];
}
const whole={},skip=[];
for(const n of model.nodes.filter(n=>n.partId && (n.id.endsWith('-motor')||n.id.endsWith('turntable-base')))){
 if(!tab.has(n.partId)){skip.push([n.id,n.partId]);continue;}
 const [p,q]=flatten(n,-.45);whole[n.id]=shape(n.partId.slice(0,-4),p,e.map(v=>rot(v,q)));
}




const base=gearLibrary;for(const dir of ['parts','p'])for(const item of fs.readdirSync(base+'/'+dir,{recursive:true})){if(item.endsWith('.dat'))tab.set(item,fs.readFileSync(base+'/'+dir+'/'+item,'utf8').replaceAll(String.fromCharCode(92),'/'));}function zrot(A,x,y,a){let t=a*Math.PI/180,C=Math.cos(t),S=Math.sin(t);return A.map(T=>T.map(([u,v,z])=>[x+(u-x)*C-(v-y)*S,y+(u-x)*S+(v-y)*C,z]));}let Q=[[0,1,0],[-1,0,0],[0,0,1]],XY=[[0,1,0],[0,0,1],[1,0,0]],OX=[[0,1,0],[1,0,0],[0,0,-1]],OZ=[[0,1,0],[0,0,1],[1,0,0]];let H=[-1,1].map(s=>['H'+s,shape('14720',[40+s*8,0,88],Q)]), M=[['motor',moved(whole['z-p-motor'],[0,-20,32])],['gear',shape('32269',[40,0,56])]], O=Object.entries(whole).filter(([n])=>n!=='z-p-motor'&&n!=='z-p-pinion'&&!n.startsWith('z-p-shell')&&!['z-p-cup-core','z-p-axial-end-stop'].includes(n)), F=[72,104].map(a=>['F'+a,shape('64179',[40,0,a],XY)]);let QL=[[0,-1,0],[1,0,0],[0,0,1]];let J=[-1,1].map(s=>['outer'+s,shape('32316',[40+s*16,0,88],QL)]);let K=[];for(let a of [72,104])for(let s of [-1,1])K.push(['pin'+s+'/'+a,shape('2780',[40+s*12,0,a])]);let C=shape('6558',[40,0,96]);let P=[[40,-8,72],[40,8,104]].map((p,i)=>['pinOff'+i,shape('6558',p)]),A8=shape('3707',[40,0,84],[[0,0,1],[1,0,0],[0,1,0]]);tab.set('55013.dat',"1 16 -80 0 0 0 1 0 1 0 0 0 0 -1 axleend2.dat\n1 16 78 0 0 0 -155.5 0 1 0 0 0 0 1 axlehol8.dat\n1 16 78 0 0 0 -1 0 1 0 0 0 0 1 axlehol2.dat\n1 16 78 0 0 0 -1 0 1 0 0 0 0 1 axlehol9.dat\n1 16 78 0 0 0 1 0 8 0 0 0 0 8 4-4disc.dat\n1 16 80 0 0 0 -2 0 8 0 0 0 0 8 4-4cylc.dat");let [fp,fq]=flatten(pm.get('z-p-motor'),-.45),M0=add(fp,[0,-20,32]),Rm=e.map(v=>rot(v,fq)),L=shape('99550c01',M0,Rm),U=shape('99617c01',M0,Rm),QF=[[0,0,-1],[1,0,0],[0,-1,0]],A=shape('55013',[40,0,84],QF);const zf=officialLDrawZip;let ZP=require('child_process').execFileSync('python',['-c',`import zipfile,json,sys
z=zipfile.ZipFile(sys.argv[1]); D={}
def walk(k):
 if k in D:return
 for p in ['ldraw/parts/','ldraw/p/']:
  try:f=z.read(p+k).decode('utf-8-sig').replace(chr(92),'/');break
  except KeyError:pass
 else: raise Exception(k)
 D[k]=f
 for l in f.splitlines():
  q=l.split()
  if q and q[0]=='1':walk(' '.join(q[14:]).lower())
walk('64178.dat'); print(json.dumps(D))`,zf],{encoding:'utf8'});for(let [k,v] of Object.entries(JSON.parse(ZP))) {tab.set(k,v);cm.delete(k);}
const path0=officialLDrawZip;let o=require('child_process').execFileSync('python',['-c',`import zipfile,sys,json
z=zipfile.ZipFile(sys.argv[1]); D={}
def walk(k):
 if k in D:return
 for p in ['ldraw/parts/','ldraw/p/']:
  try:f=z.read(p+k).decode('utf-8-sig').replace(chr(92),'/');break
  except KeyError:pass
 else: raise Exception(k)
 D[k]=f
 for l in f.splitlines():
  q=l.split()
  if q and q[0]=='1':walk(' '.join(q[14:]).lower())
for k in ['18651.dat','6587.dat','24316.dat','32062.dat','87994.dat','87083.dat','59426.dat','33299b.dat','6536.dat','41677.dat']:walk(k)
print(json.dumps(D))`,path0],{encoding:'utf8'});for(let [k,v] of Object.entries(JSON.parse(o))){tab.set(k,v);cm.delete(k);}let D=[];for(let s of [-1,1]){let A=[];for(let t of [-1,1]){let q0=[[0,0,1],[0,1,0],[-1,0,0]],qy=[[0,1,0],[-1,0,0],[0,0,1]];A.push(['stub'+t,shape('32523',[32,32*t,20*s],[[1,0,0],[0,0,1],[0,-1,0]])],['front'+t,shape('32523',[40,40*t,28*s],q0)],['long'+t,shape('32524',[40,32*t,48*s])],['rear'+t,shape('32316',[32,24*t,64*s],q0)],['fEye'+t,shape('15100',[40,40*t,40*s],[[0,-t,0],[0,0,s],[-t*s,0,0]])],['rEye'+t,shape('15100',[40,24*t,72*s],[[0,t,0],[0,0,s],[t*s,0,0]])],['rPin'+t,shape('2780',[40,24*t,68*s],[[0,0,1],[1,0,0],[0,1,0]])],['fPin'+t,shape('6558',[40,40*t,34*s],[[0,0,-s],[1,0,0],[0,-s,0]])],['Ear'+t,shape('15100',[24,16*t,64*s],[[-1,0,0],[0,1,0],[0,0,-1]])],['ePin'+t,shape('2780',[24,20*t,64*s],qy)],['stubPin'+t,shape('2780',[32,40*t,24*s],[[0,0,1],[1,0,0],[0,1,0]])]);}A.push(['stockEar',shape('32316',[16,0,64*s],[[0,0,1],[1,0,0],[0,1,0]])]);for(let t of [-1,1])A.push(['earAnchor'+t,shape('2780',[12,16*t,64*s])]);let W=shape('64178',[64,-56,s*48],[[0,0,1],[1,0,0],[0,1,0]]);let NX=[];for(let y of [-8.4,7.6])for(let z of [-16,16]){NX.push(['tip'+y+'/'+z,shape('87083',[43.85,y,z])],['seat'+y+'/'+z,shape('41677',[57.05,y,z],[[0,0,1],[1,0,0],[0,1,0]])]);}let G=shape('32269',[105.6,0,-40],[[0,0,-1],[0,1,0],[1,0,0]]),MX=moved(whole['x-p-motor'],[32,-20,0]);let XQ=[];for(let k of [-1,1]){XQ.push(['Xear'+k,shape('32524',[112,0,k*16],[[0,0,1],[1,0,0],[0,1,0]])]);for(let y of [-16,16]){XQ.push(['Xrear'+y+'/'+k,shape('32316',[120,1.5*y,k*32],[[0,1,0],[1,0,0],[0,0,-1]])],['XrearPin'+y+'/'+k,shape('2780',[116,1.5*y,k*16])],['XrotorPin'+y+'/'+k,shape('2780',[112,y,k*12],[[0,0,1],[1,0,0],[0,1,0]])]);}}const zb=[[0,1,0],[1,0,0],[0,0,-1]],yb=[[1,0,0],[0,0,1],[0,-1,0]],xa=[[0,0,1],[1,0,0],[0,1,0]];let J=[],Q0=[];for(let t of [-1,1]){let y=16*t, Fseat=shape('41677',[57.05,8*t,16*s],t===1?[[0,0,-1],[1,0,0],[0,-1,0]]:xa),Tip=shape('87083',[43.85,8*t,16*s]),L=shape('11478',[66,y,32*s],zb),B=shape('32524',[72,y,40*s],zb),Y=shape('32524',[64,40*t,56*s],yb),K=shape('4519',[62,y,16*s]),P1=shape('2780',[68,y,32*s]),P2=shape('2780',[68,y,56*s]);let Q=[['seat',Fseat],['tip',Tip],['frontThin',L],['bridge',B],['spoke',Y],['key',K],['pin/keyRoot',P1],['pin/spokeRoot',P2]];let RL=shape('32525',[88,64*t,64*s],[[0,1,0],[0,0,1],[1,0,0]]),CP=shape('2780',[64,64*t,60*s],xa);Q.push(['outerRL',RL],['spoke-rail-Pin',CP]);const rear=[['rearSpoke',shape('32524',[120,40*t,56*s],yb)],['rearOuterPin',shape('2780',[120,64*t,60*s],xa)],['rearWeb',shape('32524',[128,24*t,40*s],zb)],['rearWebPinLo',shape('2780',[124,24*t,32*s])],['rearWebPinHi',shape('2780',[124,24*t,56*s])],...XQ.filter(([k,v])=>(k.endsWith('/'+s)||k==='Xear'+s)).filter(([k,v])=>k==='Xear'+s?t<0:k.endsWith((t<0?'-16':'r16')+'/'+s)||k.endsWith((t<0?'-16':'Pin16')+'/'+s))];Q.push(...rear);Q0.push(Q);let O=[...A,['gear',G],['motor',MX],['stator',whole['x-p-turntable-base']],['frame',moved(W,[-64,-8,0])]];let H=[];for(let i=0;i<Q.length;i++){for(let j=i+1;j<Q.length;j++){let w=crossing(Q[i][1],Q[j][1]);if(w)H.push([Q[i][0],Q[j][0],w]);}for(let [n,v] of O){let w=crossing(Q[i][1],v);if(w)H.push([Q[i][0],n,w]);}}J.push([t,Q.map(([n,v])=>[n,bb(v)]),H]);}const rep=[];for(const [k,a] of Q0[0])for(const [n,b] of Q0[1]){let w=crossing(a,b);if(w)rep.push([k,n,w]);}D.push([s,J.map(([t,x,o])=>[t,x.map(i=>i[0]),o.map(([n,k,h])=>[n,k,h])]),rep]);}text(D);
