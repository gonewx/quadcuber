/* One-task palm frame, 56 mm 3x3. Models only catalog rigid components.
   Logical state never advances from estimates or inspection motion. */
(function () {
  'use strict';
  const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],I=[1,0,0,0,1,0,0,0,1],Q=[0,0,0,1];
  const dirs={R:X,U:Y,F:Z,L:[-1,0,0],D:[0,-1,0],B:[0,0,-1]};
  const q=(axis,deg)=>[...axis.map(v=>v*Math.sin(deg*Math.PI/360)),Math.cos(deg*Math.PI/360)];
  const qx=a=>q(X,a),qy=a=>q(Y,a),qz=a=>q(Z,a);
  const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
  const mv=(a,p)=>[0,1,2].map(i=>a[i*3]*p[0]+a[i*3+1]*p[1]+a[i*3+2]*p[2]);
  const mm=(a,b)=>a.map((_,i)=>[0,1,2].reduce((s,k)=>s+a[(i-i%3)+k]*b[3*k+(i%3)],0));
  const R={
    'X+':[1,0,0,0,0,-1,0,1,0],'X-':[1,0,0,0,0,1,0,-1,0],
    'Z+':[0,-1,0,1,0,0,0,0,1],'Z-':[0,1,0,-1,0,0,0,0,1]
  };
  const isUp=a=>a[0]===0&&a[1]===1&&a[2]===0;
  const validOri=a=>Array.isArray(a)&&a.length===9&&a.every(v=>[-1,0,1].includes(v))&&
    [0,1,2].every(i=>[0,1,2].every(j=>[0,1,2].reduce((s,k)=>s+a[k*3+i]*a[k*3+j],0)===(i===j?1:0)))&&
    a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6])===1;
  function find(face,orientation){
    const head=[{ori:orientation,flips:[]}],seen=new Set([orientation.join(',')]);
    for(let i=0;i<head.length;i++){
      const cur=head[i];
      if(isUp(mv(cur.ori,dirs[face])))return cur;
      for(const [id,m] of Object.entries(R)){
        const ori=mm(m,cur.ori), key=ori.join(',');
        if(!seen.has(key)){seen.add(key);head.push({ori,flips:[...cur.flips,id]});}
      }
    }
    throw Error('No orthogonal path for '+face);
  }
  const dimensions=Object.freeze({
    cube:56,ringBeamHalf:3.6,ringFaceHalf:4,lipRingCenter:12,topRingLowCenter:16,
    lowerRingHighCenter:0,lowerStroke:64,upperStroke:64,flipStroke:48,ringRadius:32,centerDrop:24
  });
  const d=dimensions,h=d.cube/2, boundary=d.cube/6, sweep=h*Math.SQRT2;
  const nominalChecks=Object.freeze({
    orthogonalSweepRadius:sweep,
    lowerRelease:d.lowerStroke-d.lowerRingHighCenter-2*d.ringFaceHalf,
    upperRelease:d.topRingLowCenter+d.upperStroke-d.ringFaceHalf,
    xMidLip:boundary-(d.lipRingCenter-d.ringFaceHalf),
    zMidLip:boundary-(d.lipRingCenter-d.ringFaceHalf),
    topInner:d.topRingLowCenter-d.ringFaceHalf,
    parallelAperture:2*(d.ringRadius-d.ringBeamHalf),
    orthogonalInnerXInRelease:d.lipRingCenter+d.flipStroke-d.ringFaceHalf,
    centerPlateSideGap:d.lipRingCenter-d.ringFaceHalf-(4+3.6),
    centerRelease:h+d.centerDrop,
    apertureFreeAngleDeg:(Math.asin(2*(32-3.6)/(56*Math.SQRT2))-Math.PI/4)*180/Math.PI
  });
  function usesGate(kind) {
    if(kind==='layer'){
      return {id:'STATION-EVIDENCE-MISSING',place:'上层正啮合及下两层反扭矩',
        reason:'下套筒和顶套筒只有名义几何，未验证满角输出、实物抗扭矩、角回差或真实齿轮/轴定位。不可提交一层。'};
    }
    return {id:'HANDOFF-ENDSTOP-DRIVE-MISSING',place:'首个正交套爪亮相，尚不能接走中央柱',
      reason:'同掌分体中央柱＋下抱箍的名义接近不等同于可靠接管。端挡与轴承还没有闭合的被动锁止及实测承重，不能撤中央柱或翻整方。'};
  }
  function planMove({move, orientation=I}={}){
    if(typeof move!=='string'||!/^[URFDLB](?:2|')?$/.test(move))throw Error('Invalid move '+move);
    if(!validOri(orientation))throw Error('Invalid orientation');
    const result=find(move[0],orientation);
    const steps=[{kind:'palm_support',holder:'四只中央柱帽承重；下套口可抗扭'}];
    for(const id of result.flips){
      const holder=id[0]+' 翻方套爪';
      steps.push({kind:'disengage_lower_ring',axis:id[0],holder:'中央四柱持续支承',request:'联动打开上下套口，各64 mm'},
        {kind:'handoff_approach',axis:id[0],holder:'中央四柱',next:holder,fallback:'中柱持续承重'},
        {kind:'handoff_above',axis:id[0],holder:'中央四柱 + '+holder,fallback:'失配立即退回，不降掌'},
        {kind:'whole_cube_turn_request',axis:id[0],degrees:id[1]==='+'?90:-90,
         holder, reaction:'中带内圈 → 轮缘/角轴 → 翻转轴轴承 → 同掌框架',purpose:'只改空间姿态，不改贴纸'},
        {kind:'handoff_back',holder:holder+' + 中央四柱',fallback:'中掌确认落座才可退出套爪，最后复位下套口'});
    }
    steps.push({kind:'layer_turn_request',worldFace:'U',degrees:move.endsWith('2')?-180:move.endsWith("'")?90:-90,
      holder:'下托及下套筒的两排边；上套筒只作用顶层',
      reaction:'上套 → 齿圈 → EV3壳座 → 掌框 → 下套筒'});
    return {move,mapFound:true,orientation:result.ori,worldTarget:mv(result.ori,dirs[move[0]]),
      flips:result.flips,steps,completed:0,blocker:usesGate(result.flips.length?'handoff':'layer')};
  }
  function planSequence({moves,orientation=I}={}){
    if(!Array.isArray(moves))throw Error('Expected moves array');
    if(!moves.length)return {status:'empty',completed:0,steps:[]};
    const prefix=planMove({move:moves[0],orientation});
    return {status:'blocked',completed:0,blocker:prefix.blocker,steps:prefix.steps,orientation};
  }

  const m={id:'in-hand',label:'任务型单掌 · 双轴交接',status:'LDraw实件总体布局 · 物理门暂停',
    description:'固定同一掌框托住方块。X/Z套爪只负责整方交接与翻姿；唯一顶套筒转层。无桌面转台、无可换拨指。几何未证实，不提交面转。',
    units:'mm',axes:'RH_Y_UP',cube:56,cubeCenter:[0,0,0],nodes:[],joints:[],actions:[],
    modes:['inspection','palm','contact-candidate','blocked']};
  const N=m.nodes;
  const group=(id,parent,position=[0,0,0],quaternion=Q)=>N.push({id,parent,position,quaternion});
  const part=(id,parent,partId,position,quaternion=Q,color=71)=>N.push({
    id,parent,position,quaternion,partId,meshId:partId,color,includeInBom:true
  });
  const hinge=(id,nodeId,axis,min,max,label,type='revolute')=>m.joints.push({id,nodeId,type,axis,min,max,label});
  const AXLOAD= qz(90);
  function squareSection(id,parent,yRailX,zRailX,color=71){
    for(const a of [-1,1]){
      part(id+'-h'+a,parent,'40490.dat',[yRailX,32*a,0],qz(90),color);
      part(id+'-v'+a,parent,'40490.dat',[zRailX,0,32*a],qm(qx(90),qz(90)),color);
    }
  }
  // Corners y,z = +/-32 align the holes of the alternating rail planes. No
  // generated wedges. A four-corner transverse axle ties the split planes.
  function cage(id,parent,sections,color){
    sections.forEach(([a,b],i)=>squareSection(id+'-rim'+i,parent,a,b,color));
    const min=sections[0][0]-4,max=sections.at(-1)[1]+4,center=(min+max)/2;
    for(const sy of [-1,1])for(const sz of [-1,1]){
      const name=id+'-corner'+sy+'-'+sz;
      part(name,parent,sections.length>1?'32073.dat':'4519.dat',[center,32*sy,32*sz],Q,72);
      part(name+'a',parent,'32123a.dat',[min-2,32*sy,32*sz],qy(90),0);
      part(name+'b',parent,'32123a.dat',[max+2,32*sy,32*sz],qy(90),0);
    }
  }
  function retainerBase(id,parent,axis){
    for(const sign of [-1,1]){
      const pos=(h,v)=>axis==='x'?[h,-96,v]:[v,-88,h];
      part(id+'-beam'+sign,parent,'32278.dat',pos(0,48*sign),axis==='x'?qy(90):Q,72);
    }
  }
  group('palm',null);
  retainerBase('wrist-x','palm','x'); retainerBase('wrist-z','palm','z');
  for(const x of [-48,48])for(const z of [-48,48]){
    part('wrist-pin'+x+'-'+z,'palm','2780.dat',[x,-92,z],AXLOAD,0);
    part('wrist-column'+x+'-'+z,'palm','32278.dat',[x,-28,z],qx(90),72);
    part('wrist-foot'+x+'-'+z,'palm','32278.dat',[x+8,-104,z],qx(90),72);
    part('foot-pin-upper'+x+'-'+z,'palm','2780.dat',[x+4,-48,z],Q,0);
    part('foot-pin-lower'+x+'-'+z,'palm','2780.dat',[x+4,-72,z],Q,0);
    part('wrist-extension'+x+'-'+z,'palm','40490.dat',[x-8,-4,z],qx(90),72);
    part('wrist-link'+x+'-'+z+'a','palm','2780.dat',[x-4,-28,z],Q,0);
    part('wrist-link'+x+'-'+z+'b','palm','2780.dat',[x-4,12,z],Q,0);
  }
  for(const sy of [-1,1])for(const sz of [-1,1]){
    part('x-guide'+sy+'-'+sz,'palm','32278.dat',[48*sz,48*sy,48],qy(90),71);
    part('z-guide'+sy+'-'+sz,'palm','32278.dat',[48,48*sy,48*sz],Q,71);
  }
  group('center-palm','palm');
  for(const x of [-4,4])for(const z of [-4,4]){
    part('center-cap-'+x+'-'+z,'center-palm','3713.dat',[x,-32,z],qx(-90),7);
    part('center-axle-'+x+'-'+z,'center-palm','3708.dat',[x,-76,z],qz(90),72);
    part('center-retainer-'+x+'-'+z,'center-palm','32123a.dat',[x,-120,z],qx(-90),0);
  }
  part('center-crossmember','center-palm','64179.dat',[0,-116,0],Q,72);
  hinge('center-palm-slide','center-palm',Y,-24,0,'中央四柱独立回撤','prismatic');
  group('lower','palm',[0,0,0],qz(90));
  // Local X is vertical world Y. Axle/rail axis is consistently local X.
  cage('bottom-shell','lower',[[-24,-16],[-8,0]],7);
  hinge('lower-slide','lower',X,-64,0,'下套口（和顶套口同一反向联动）','prismatic');
  group('upper','palm',[0,0,0],qz(90));
  group('upper-dial','upper');
  cage('layer-shell','upper-dial',[[16,24]],14);
  part('layer-inner-paddle','upper-dial','64179.dat',[32,0,0],qz(-90),7);
  part('layer-turntable-ring','upper-dial','18938.dat',[48,0,0],qz(-90),72);
  part('layer-ring-base','upper','18939.dat',[48,0,0],qz(-90),71);
  part('layer-motor','upper','95658.dat',[16,20,-40],qm(qx(90),qy(180)),71);
  part('layer-pinion','upper','3648b.dat',[48,0,-40],qy(90),71);
  hinge('upper-slide','upper',X,0,64,'顶套筒（和下套口同一反向联动）','prismatic');
  hinge('layer-roll','upper-dial',X,-180,180,'唯一转层齿圈');
  for(const axis of ['x','z'])for(const side of [-1,1]){
    const s=side===1?'p':'n', id=axis+'-'+s;
    const pos=axis==='x'?[52*side,0,0]:[0,0,52*side];
    const ori=axis==='x'? (side===1?Q:qy(180)) : qy(-90*side);
    group(id+'-slide','palm',pos,ori); group(id+'-dial',id+'-slide');
    cage(id+'-shell',id+'-dial',[[-40,-32],[-24,-16]],axis==='x'?1:10);
    part(id+'-axial-end-stop',id+'-dial','64179.dat',[-20,0,0],qz(-90),7);
    part(id+'-cup-core',id+'-dial','64179.dat',[-4,0,0],qz(-90),7);
    part(id+'-turntable-ring',id+'-dial','18938.dat',[4,0,0],qz(-90),72);
    part(id+'-turntable-base',id+'-slide','18939.dat',[4,0,0],qz(-90),71);
    if(side===1){
      part(id+'-motor',id+'-slide','95658.dat',[36,20,-40],qm(qx(90),qy(180)),71);
      part(id+'-pinion',id+'-slide','3648b.dat',[4,0,-40],qy(90),71);
    }
    hinge(id+'-slide',id+'-slide',X,0,48,axis.toUpperCase()+' '+s+' 套爪退让','prismatic');
    hinge(side===1?axis+'-roll':axis+'-passive',id+'-dial',X,-180,180,axis.toUpperCase()+' '+(side===1?'主动':'随动')+'翻姿环');
  }
  const reset={'center-palm-slide':0,'lower-slide':-64,'upper-slide':64,'layer-roll':0,
    'x-p-slide':48,'x-n-slide':48,'z-p-slide':48,'z-n-slide':48,
    'x-roll':0,'x-passive':0,'z-roll':0,'z-passive':0};
  function f(tMs,pose,contact,warning,mode='inspection'){return {tMs,pose:{...reset,...pose},contact,warning,mode};}
  m.actions.push({id:'palm-seat',label:'掌托就位 · 固定下两层',frames:[
    f(0,{},'中央四柱承重，其他套筒退出。','零件布局图。并未测到实体抗扭矩。','palm'),
    f(700,{'lower-slide':0,'upper-slide':0},'上套筒接近，仅能套住顶层的名义位置。',usesGate('layer').reason,'contact-candidate'),
    f(1200,{},'重新退到可支承的起始姿态。','没有执行面转。','blocked')
  ]});
  for(const axis of ['x','z']){
    const cap=axis.toUpperCase(), down={'lower-slide':-64,[axis+'-p-slide']:0,[axis+'-n-slide']:0};
    const empty={'lower-slide':-64,'center-palm-slide':-24,...down};
    m.actions.push({id:axis+'-handoff',label:cap+' 交接 · 只检查接近',frames:[
      f(0,{'lower-slide':0,'upper-slide':0},'中央四柱和上下套口均在工作区。','不能先撤中掌。','palm'),
      f(800,{},'上、下套口联动退开，中央四柱仍承担重力。','套口联动与中柱不共滑。','palm'),
      f(1600,down,cap+'套口到中层：中柱仍承重。',usesGate('handoff').reason,'contact-candidate')
    ]});
    m.actions.push({id:axis+'-empty',label:cap+' 空载翻转环行程（单件检查）',frames:[
      f(0,empty,'空载关节示意。画面魔方只是量规。','不表示任何已验证的夹持或连续无碰撞。'),
      f(1400,{...empty,[axis+'-roll']:90,[axis+'-passive']:-90},'主动/随动轮的理论空载姿态。','先实测从动回驱阻力及轴向窜量。')
    ]});
  }
  m.actions.push({id:'layer-empty',label:'顶套筒 · 空载角度检查',frames:[
    f(0,{'upper-slide':64},'顶层套筒退开；下掌保持。','机构的空载参考，不显示层转。'),
    f(1400,{'upper-slide':64,'layer-roll':90},'上齿圈拟达到90°。','齿轮接合、轴承及真实编码器不能由本动作证明。')
  ]});
  m.evidence={dimensions,nominalChecks,physicalStatus:'unverified',actuators:{
    rotary:'X正、Z正、顶套各拟一台EV3；模型画三处现有大马达外形，不主张库存有三台大马达。',
    linear:'X对爪、Z对爪、竖直上下套口各一反向联动；中心四柱独立为第四舵机。未完成实装齿条节距、正锁、同步与导轨公差。'
  }};
  m.engine=Object.freeze({
    initial(){return {orientation:I.slice(), completed:0};},
    compileMove(context,req){
      const p=planMove({move:req.move,orientation:context.orientation});
      // Stop at a safe, contact-labelled diagnosis. No sticker mutation and no
      // inferred advance from the mechanical concept, axes mapping or a slider.
      const axis=p.flips[0]?.[0].toLowerCase();
      const visual=axis?{'lower-slide':-64,'upper-slide':64,[axis+'-p-slide']:0,[axis+'-n-slide']:0}:{'lower-slide':0,'upper-slide':0};
      const warning=p.blocker.reason, contact='仅显示名义接近：中央四柱持续支承，未完成下一承载确认。';
      const prefix=[f(0,{},'中央四柱持续承重。','空载几何显示，不发驱动命令。','palm')];
      if(axis)prefix.push(f(600,{},'中央四柱留在上位，上下套打开。','不能降中掌；规定两个套口行程相反。','palm'));
      prefix.push(f(1200,visual,contact,warning,'contact-candidate'));
      return {context, blocked:p.blocker,events:[
        {type:'approach',seq:req.seq,actionId:req.actionId,move:req.move,contact,
          frames:prefix},
        {type:'blocked',seq:req.seq,actionId:req.actionId,move:req.move,reason:warning,
          blocker:p.blocker,contact}
      ]};
    }
  });
  globalThis.QC_IN_HAND=Object.freeze({planMove,planSequence,nominalChecks,engine:m.engine});
  QUADCUBER_3D.register(m);
})();
