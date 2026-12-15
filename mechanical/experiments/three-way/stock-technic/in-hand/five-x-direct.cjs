'use strict';
// Restore only the 3 saved exterior-cup coupling stock records consumed by V3.
// No circle approximations, additional prior options, motor enable, or new pose.
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), assert=require('node:assert/strict');
const root=process.argv[2]??path.resolve(__dirname,'../../../../..');
const text=fs.readFileSync(path.join(__dirname,'five-x-direct-v4.mpd'),'utf8').replace(/\r/g,'');
const poses=new Map([...text.matchAll(/^0 QC (.+)\n1 (.+)$/gm)].map(m=>[m[1],m[2].trim().split(/\s+/)]));
const catalog={window:{}};
vm.runInNewContext(fs.readFileSync(path.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),catalog);
const deck=JSON.parse(fs.readFileSync(path.join(root,'web/native-presentation.json'),'utf8'));
const {THREE}=new Function(deck.library+'\nreturn {THREE};')();
function nativeRecord(id){
 const row=poses.get(id);assert(row,id);
 const part=row[13].replace(/\.dat$/,'');
 const T=row.slice(1,4).map(Number).map((x,i)=>x*.4*(i===0?1:-1));
 const m=row.slice(4,13).map(Number),s=[1,-1,-1];
 const M=m.map((v,i)=>v*s[Math.floor(i/3)]*s[i%3]);
 const q=new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().set(
  M[0],M[1],M[2],0,M[3],M[4],M[5],0,M[6],M[7],M[8],0,0,0,0,1)).toArray();
 const g=catalog.window.QUADCUBER_MESHES[part]?.positions;assert(g,part);
 const positions=[];
 for(let i=0;i<g.length;i+=3)for(let j=0;j<3;j++)positions.push(T[j]+M[3*j]*g[i]+M[3*j+1]*g[i+1]+M[3*j+2]*g[i+2]);
 return {id,part,center:T,quat:q,positions};
}
const ids=['stock-key-l-link-32140','receiver-crossmember-pin-0','receiver-crossmember-pin--8'];
console.log(JSON.stringify({source:'five-x-direct-v4.mpd / saved coupling records',configs:[{id:'outside-cup',parts:ids.map(nativeRecord)}]}));
