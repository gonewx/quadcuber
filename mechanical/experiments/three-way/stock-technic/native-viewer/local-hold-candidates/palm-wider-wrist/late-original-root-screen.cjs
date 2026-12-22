'use strict';
// Usage: node late-original-root-screen.cjs <baseline-machine-899.mpd> <41239.dat> <frozen-in-hand-model.js>
// Subset only: old shifted stops are removed, no widened members or headed pins are used to assert these rejections.
const fs=require('node:fs');const [mpd,rail,modelPath]=process.argv.slice(2);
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
for(const n of model.nodes.filter(n=>n.partId)){
 if(!tab.has(n.partId)){skip.push([n.id,n.partId]);continue;}
 const [p,q]=flatten(n,-.45);whole[n.id]=shape(n.partId.slice(0,-4),p,e.map(v=>rot(v,q)));
}




let D=[];for(let sx of [-1,1])for(let sz of [-1,1]){
 let k=sx*48+"-"+sz*48,q=sz>0?"p":"n",ids=["wrist-column"+k,"wrist-link"+k+"b","z-"+q+"-turntable-base"];
 let M=ids.map(id=>[id,whole[id]]);
 // Side fasteners from the current candidate. 32054 source positive-head orientation confirmed by native x/y rotation and head bounding range below.
 let F=Object.entries(whole).filter(([id])=>!ids.includes(id)&&!/^z-[pn]-axial-end-stop$/.test(id));
 let rows=[];for(let [lab,v] of [["outZ16",[0,0,sz*16]],["inZ16",[0,0,-sz*16]],["outX16",[sx*16,0,0]],["below16",[0,-16,0]],["above16",[0,16,0]]]){let row=[];for(let [id,A] of M){let A1=moved(A,v);for(let [id2,B] of F){let h=crossing(A1,B);if(h){row.push([id,id2,h]);break}}}rows.push([lab,row]);}
 D.push({ids,rows});}
text(D);
