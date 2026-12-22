// Necessary-condition upper-floor sweep, NOT a full clearance proof.
// 2780 modeled by r<=8 conservative nominal envelope and length 40 LDU.
// Target heads center X=+/-30. Start each far axial entrance 44 LDU outside final centre.
// All flat support beams centered at Z=-60 with true thickness 18 LDU on world Z.
for(const s of [-1,1]){
 let min=Infinity;
 for(let gap=44;gap>=0;gap--){
  const pin={x:s*(30+gap),y:-50*s,z:-40};
  min=Math.min(min,(pin.z-8)-(-60+9));
 }
 console.log(JSON.stringify({side:s,stepCount:45,outsideToHomeLDU:44,verifiedClearAgainst:"10 floor beam references only",minimumZSeparationLDU:min,expectedHosts:["92907.dat","32140.dat"],allOtherPieces:"NOT_RUN",verdict:"HOLD"}));
 if(min<=0)process.exitCode=1;
}
