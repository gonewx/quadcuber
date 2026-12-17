/* Connectivity over the frozen measured pin/receiver graph, never physics or motion. */
const createBedGraph=(data)=>{
 'use strict';
 const {roots,edges,reference}=data;
 const A='-1:MHardFace',B='1:MHardFace',LOW=['bedCross:-8','bedCross:8'];
 const ids=Object.keys(roots);
 const check=(ok,why)=>{if(!ok)throw Error(why);};
 check(ids.length===58&&edges.length===74&&[A,B,...LOW].every(k=>Object.hasOwn(roots,k)),'试件身份不符');
 const adj=new Map(ids.map(k=>[k,[]]));const keys=new Set();
 for(const [u,v] of edges){
  check(adj.has(u)&&adj.has(v)&&u!==v&&['6558','2780'].includes(roots[u].part),'未核真销连接');
  const k=[u,v].sort().join('/');
  check(!keys.has(k),'销孔连接重复');keys.add(k);
  adj.get(u).push(v);adj.get(v).push(u);
 }
 for(const l of adj.values())l.sort();
 const bfs=(src,missing)=>{
  const parent=new Map([[src,null]]),queue=[src];
  for(let i=0;i<queue.length;i++)for(const y of adj.get(queue[i])){
   if(!missing.has(y)&&!parent.has(y)){parent.set(y,queue[i]);queue.push(y);}
  }
  return {parent,queue};
 };
 const path=missing=>{
  const {parent}=bfs(A,missing);
  if(!parent.has(B))return null;
  const out=[];for(let k=B;k!==null;k=parent.get(k))out.push(k);
  return out.reverse();
 };
 function view(cuts){
  check(Array.isArray(cuts)&&cuts.length<=2&&new Set(cuts).size===cuts.length&&cuts.every(k=>LOW.includes(k)),'未知低横检查键');
  const hidden=new Set(cuts), routes=[];
  for(const k of LOW){
   if(hidden.has(k))continue;
   const q=path(new Set([...hidden,...LOW.filter(x=>x!==k)]));
   if(q)routes.push({cross:k,path:q});
  }
  const connected=path(hidden)!==null;
  check(connected===(routes.length>0),'接续图与低横路径不一致');
  return {cuts:[...hidden].sort(),connected,routes,visible:ids.filter(x=>!hidden.has(x)),leftCount:bfs(A,hidden).queue.length,rightCount:bfs(B,hidden).queue.length};
 }
 for(const [i,k] of LOW.entries()){
  const {routes}=view([LOW[1-i]]);
  check(routes.length===1&&routes[0].path.includes(k)&&JSON.stringify(routes[0].path)===JSON.stringify(reference[k.split(':')[1]]),
        '同签低横路径与已核原件顺序不同');
 }
 check(view(LOW).connected===false,'两根低横同时排除未分隔');
 return Object.freeze({view});
};
if(typeof module!=='undefined')module.exports=createBedGraph;
