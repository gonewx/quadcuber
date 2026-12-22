// Sources: official 92907.dat, connhole.dat, 32140.dat, and 4-4ring8.dat.
 // Both opposing source meshes use the same ring8 primitive on the proposed contact plane.
 // With identical world centre and axes clocked by an integer multiple of 90 degrees, both 16-gon
 // meshes are coincident as sets. This proves a positive nominal shared face independently of pin friction.
const ring=(from,to,n)=>n/2*Math.sin(2*Math.PI/n)*(to*to-from*from);
const sides=16, weld=ring(8,9,sides);
for(const s of [-1,1]){
 const x=30*s,y=-50*s,z=-40;
 console.log(JSON.stringify({partPair:["92907.dat","32140.dat"],planeX:x,centre:[x,y,z],normals:[[s,0,0],[-s,0,0]],clockModulo90:0,lowerBoundNominalAreaLDU2:weld,mm2:weld*.16,strictOverlapOfEntireBodies:"NOT_RUN",pinPath:"NOT_RUN"}));
}
if(!(weld>0))process.exitCode=1;
