import fs from "node:fs";
const src=fs.readFileSync(process.argv[2]??new URL("original-cup-assembly-floor-rebased-p45.mpd",import.meta.url),"utf8");
const lines=src.split(/\r?\n/).filter(x=>x.startsWith("1 ")).map((l,i)=>{let a=l.split(/\s+/);return {i:i+1,id:a[14],loc:a.slice(2,5).map(Number),R:a.slice(5,14).map(Number)}});
const det=(m)=>m[0]*(m[4]*m[8]-m[5]*m[7])-m[1]*(m[3]*m[8]-m[5]*m[6])+m[2]*(m[3]*m[7]-m[4]*m[6]);
const tr=({loc,R},p)=>loc.map((x,i)=>x+R.slice(i*3,i*3+3).reduce((s,r,j)=>s+r*p[j],0));
const floor=lines.filter(p=>["32316.dat","32523.dat","40490.dat"].includes(p.id)&&p.loc[2]===-60&&p.R[2]===1&&Math.abs(p.loc[1])<=50);
const segLen={"32316.dat":40,"32523.dat":20,"40490.dat":80};
const clip=(a,b)=>Math.max(0,Math.min(a[1],b[1])-Math.max(a[0],b[0]));
const faceAreas=floor.map(p=>{const [x,y,z]=p.loc;return {i:p.i,part:p.id,z:z-9,area:clip([x-segLen[p.id],x+segLen[p.id]],[-70,70])*clip([y-10,y+10],[-70,70])}});
const cubeFloorNominalSupportArea=faceAreas.reduce((s,p)=>s+p.area,0); // flat upper faces only, no rounded ends
const radii={"62462.dat":10,"59443.dat":10};
const tracks=lines.filter(p=>Object.hasOwn(radii,p.id)).map(p=>({id:p.id,loc:p.loc,radiusBound:radii[p.id]}));
const partsSymmetry=lines.every(p=>det(p.R)===1);
const roots=lines.filter(p=>p.id==="92907.dat").map(p=>({axis:p.R.filter((x,i)=>i%3===2),ends:[tr(p,[0,0,-10]),tr(p,[0,0,10])]}));
console.log(JSON.stringify({referenceCount:lines.length,properRigidPartOrientations:partsSymmetry,cube:{sizeLDU:140,baseZ:-69},floor:{flatFaceAreas:faceAreas,totalLDU2:cubeFloorNominalSupportArea,nominalOnly:true},redAndGreyRailCentreBodies:tracks,roots,fixedFrame:{present:false,sweepVerdict:"NOT_RUN_MISSING_STATIONARY_FRAME"},pinInsertion:"NOT_RUN_MISSING_OFFICIAL_TRIANGLE_EXPANSION",result:"HOLD"},null,2));
if(!partsSymmetry||lines.length!==69||cubeFloorNominalSupportArea<=0)process.exitCode=1;
