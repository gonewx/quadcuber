/* In-hand, hand-operated 56 mm fixture. All dimensions mm; no physical-pass claim. */
(function () {
  'use strict';
  const Q0 = [0,0,0,1];
  const r = (axis,deg) => {
    const a=deg*Math.PI/360, s=Math.sin(a);
    return [s*axis[0],s*axis[1],s*axis[2],Math.cos(a)];
  };
  const X=[1,0,0], Y=[0,1,0], Z=[0,0,1];
  const qx=a=>r(X,a), qy=a=>r(Y,a), qz=a=>r(Z,a);
  const multiply=([x,y,z,w],[a,b,c,d])=>[
    w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c
  ];
  const part=(id,parent,partId,position,quaternion=Q0,color=71)=>({
    id,parent,position,quaternion,partId,meshId:partId,includeInBom:true,color
  });
  const group=(id,parent,position=[0,0,0],quaternion=Q0)=>({id,parent,position,quaternion});
  const proxy=(id,parent,position,proxySize,quaternion=Q0)=>({
    id,parent,position,quaternion,meshId:'proxy-'+id,proxySize,includeInBom:false,color:25
  });
  const model = {
    id:'in-hand',label:'掌内单手 · 断电小样',status:'手动换位候选 · 仅几何筛选 · 未实装',
    description:'两条掌托梁承担重量，F/B持方指独立开合；同一拨指手动移到R或U工位。参考色块不代表实际被拨指带动。',
    units:'mm',axes:'RH_Y_UP',cube:56,cubeCenter:[0,0,0],
    nodes:[],joints:[],
    modes:['idle','retention','dry-motion','reference','manual-reindex'],
    actions:[]
  };
  const n=model.nodes;
  n.push(group('palm',null));
  // Palm width stays within the D-center band; 15L lower splints share its centerline.
  for (const [i,x] of [-8,0].entries()) {
    n.push(part('palm-deck-'+i,'palm','40490.dat',[x,-32,4],Q0,7));
    n.push(part('palm-rail-'+i,'palm','32278.dat',[x,-40,4],Q0,71));
    for (const z of [-20,20]) n.push(part('rail-pin-'+i+'-'+z,'palm','2780.dat',[x,-36,z],qz(90),0));
  }
  for (const z of [-28,28]) {
    n.push(part('palm-tie-'+z,'palm','32524.dat',[0,-48,z],qy(90),71));
    for (const x of [-8,0]) n.push(part('tie-pin-'+x+'-'+z,'palm','2780.dat',[x,-44,z],qz(90),0));
  }
  n.push(part('wrist-longeron','palm','32278.dat',[8,-56,4],Q0,72));
  for (const z of [-28,28]) n.push(part('wrist-tie-pin-'+z,'palm','2780.dat',[8,-52,z],qz(90),0));

  for (const [name,sgn] of [['F',1],['B',-1]]) {
    const z=52*sgn;
    n.push(part('hold-cross-'+name,'palm','32523.dat',[-4,-48,z],qy(90),71));
    n.push(part('hold-ground-pin-'+name,'palm','2780.dat',[-8,-44,z],qz(90),0));
    const pivot=[-8,-24,z];
    n.push(part('hold-fixed-'+name,'palm','40490.dat',[-16,-32,z],
                multiply(qz(90),qy(90)),71));
    n.push(part('hold-fixed-pin-'+name,'palm','2780.dat',[-12,-40,z],Q0,0));
    n.push(part('hold-fixed-brace-'+name,'palm','32524.dat',[-24,-32,z],
                multiply(qz(90),qy(90)),72));
    n.push(part('hold-split-pin-'+name,'palm','2780.dat',[-20,-40,z],Q0,0));
    n.push(part('hold-split-upper-'+name,'palm','2780.dat',[-20,-24,z],Q0,0));
    n.push(group('hold-'+name,'palm',pivot));
    n.push(part('hold-shaft-'+name,'hold-'+name,'4519.dat',[-8,0,0],Q0,72));
    n.push(part('hold-lever-'+name,'hold-'+name,'32526.dat',[0,24,0],
                multiply(qz(90*sgn),qy(90*sgn)),14));
    n.push(part('hold-bush-out-'+name,'hold-'+name,'32123a.dat',[-20,0,0],qy(90),0));
    n.push(part('hold-bush-in-'+name,'hold-'+name,'32123a.dat',[4,0,0],qy(90),0));
    n.push(part('hold-tip-axle-'+name,'hold-'+name,'32062.dat',[0,24,-16*sgn],Q0,72));
    n.push(part('hold-tip-bearing-'+name,'hold-'+name,'42610.dat',[0,24,-16*sgn],qy(90),71));
    n.push(part('hold-tip-tyre-'+name,'hold-'+name,'50945_nominal.dat',[0,24,-16*sgn],qy(90),0));
    model.joints.push({id:'hold'+name,nodeId:'hold-'+name,type:'revolute',axis:X,min:-20,max:20,label:name+'持方指'});
  }

  // Two sockets share the same palm frame. Their non-stock alignment extensions
  // are translucid design gauges only and deliberately NOT a claimed fixture.
  n.push(part('wrist-tower','palm','32525.dat',[8,-12,60],qx(90),72));
  n.push(part('wrist-tower-tie','palm','32524.dat',[8,-52,44],Q0,72));
  n.push(part('right-socket','palm','32523.dat',[44,0,52],qy(90),71));
  n.push(part('upper-socket','palm','32523.dat',[0,44,52],qx(90),71));
  n.push(proxy('right-socket-link','palm',[26,0,56],[36,8,8]));
  n.push(proxy('upper-socket-link','palm',[4,22,56],[8,44,8]));
  // mount: detached manual recenter/re-pin. Rotation here is an inspection index,
  // NOT a promised physical continuous hinge or a cube-handling wrist.
  n.push(group('index','palm'));
  n.push(group('digit-slide','index',[44,0,0]));
  n.push(group('digit-dial','digit-slide'));
  n.push(part('digit-axle','digit-dial','4519.dat',[0,0,0],Q0,72));
  n.push(part('digit-axis-bushing','digit-dial','32123a.dat',[9,0,0],qy(90),0));
  n.push(part('digit-crank','digit-dial','32526.dat',[0,-8,32],qz(180),14));
  n.push(part('digit-root-connector','digit-dial','6536.dat',[0,0,8],qx(-90),71));
  n.push(part('digit-root-pin','digit-dial','2780.dat',[0,-4,8],qz(90),0));
  n.push(proxy('digit-rotation-lock','digit-dial',[0,-4,16],[8,8,8]));
  // Visible gauge: the detached indexing fixture does not move the cube.
  n.push(proxy('digit-support','digit-slide',[8,0,24],[8,8,48]));
  model.joints.push(
    {id:'mount',nodeId:'index',type:'revolute',axis:Z,min:0,max:90,label:'工位视图（手工拆换，不是铰链）'},
    {id:'liftOff',nodeId:'digit-slide',type:'prismatic',axis:X,min:0,max:16,label:'拨指退开示意'},
    {id:'dial',nodeId:'digit-dial',type:'revolute',axis:X,min:-90,max:90,label:'拨指转角'}
  );
  model.screening=[
    {move:'R',physicalStatus:'not-tested',retainer:'掌托+D，F/B中带抗反扭矩',gate:'实测拨指能否沿R外层形成切向力；不保证90°。'},
    {move:'U',physicalStatus:'not-tested',retainer:'保持F/B，拨指脱离后手工换销至U',gate:'验证换工位时不借助手扶方或整方转台，U转动不带起中下层。'},
    {move:"R'",physicalStatus:'not-tested',retainer:'保持F/B，退拨指回R',gate:'反向须另测背侧抓取、回差；单点可推不等于可拉。'},
    {move:"U'",physicalStatus:'not-tested',retainer:'保持F/B，退拨指回U',gate:'确认反向结束可退出且不拉动方块，检查重复定位。'}
  ];
  model.evidence={
    quality:'repository-stock-part triangulated preview + explicit placeholder fixtures; no as-built geometry',
    guarantees:['56 mm reference and independent display joints','4 reference face turns with declared retention and blocker'],
    unresolved:['双层掌托及F/B框架的实体孔轴/销肩复核','R/U socket + 非约束过渡的固定接头实装','两处相对触点不构成握持证明：测保持力及抗反扭矩','摆动件与邻层、持方指、两工位固定件的连续扫掠','正反拨动是否打滑/只推不能拉','撤拨指后的方位漂移与回差','仅预留现有EV3/Geekservo接口设想；无带电或自动换位实现','换位期间不触碰魔方只移动脱离的拨指'],
    axialBands:{'R holding frame max x (palm rails only)':4,'R nearest moving layer x':56/6,'U nominal F/B retention-pad center y max absolute at reference grip':0.8}
  };
  const HOLD='掌托承D；F/B两持方指接触中带，设计意图承担反扭矩，力和不滑移未测。';
  const mode=(mount,liftOff,dial,holdF=-2.5,holdB=2.5)=>({mount,liftOff,dial,holdF,holdB});
  const f=(tMs,pose,cube,contact,warning,mode='reference')=>({tMs,pose,cube,contact,warning,mode});
  model.actions.push({
    id:'inspection',label:'独立动作：单指试动（无方空载）',
    frames:[
      f(0,mode(0,16,0,16,-16),{moves:[]},'拨指脱离；双指都打开。','视图为无方动作的尺寸参考；画面魔方是参考块。','dry-motion'),
      f(300,mode(0,16,0,-2.5,-16),{moves:[]},'仅F指闭合。','必须用独立支承；一指不能作为抗扭保持。','dry-motion'),
      f(600,mode(0,16,0,-2.5,2.5),{moves:[]},HOLD,'试两只夹指能否各自回位。','dry-motion'),
      f(900,mode(0,16,24,-2.5,2.5),{moves:[]},'拨指在脱离位置试转。','本动作不拨转魔方。','dry-motion')
    ]
  });
  const moves=[];
  for (const s of model.screening) {
    const face=s.move[0], mount=face==='R'?0:90, axis=face==='R'?'x':'y';
    const turn=s.move.endsWith("'")?90:-90;
    const history=moves.slice(); moves.push(s.move);
    model.actions.push({
      id:'screen-'+moves.length,label:s.move+'｜参考层转，未验证',move:s.move,evidence:'reference-not-executed',
      frames:[
        f(0,mode(mount,16,0),{moves:history},HOLD,face+'工位仅显示人工卸轴重插后的索引。','manual-reindex'),
        f(400,mode(mount,0,0),{moves:history},HOLD,s.gate),
        f(800,mode(mount,0,turn/2),{moves:history,turn:{axis,side:1,degrees:turn/2}},HOLD,'鬼影/色块仅为理想层转，不表示拨指接触力、无碰撞或能真实完成。'),
        f(1200,mode(mount,0,turn),{moves:moves.slice()},HOLD,s.gate),
        f(1600,mode(mount,16,turn),{moves:moves.slice()},'保持掌托和双指，拨指退开。','未证明无碰脱离；不可用手扶方冒充通过。')
      ]
    });
  }
  QUADCUBER_3D.register(model);
})();
