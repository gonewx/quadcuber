# 下一轮验证入口（项目在进行，不是结案）

冻结旧三案为 `dd9887f89cb694b91a218a5c93368be3f4a5aa34`。只能用有原厂件号、未改造的 LEGO Technic 件，复用已有执行器，旧主分支和原方案不动。

## 四臂

- [短 B 定位/装载](four-arm/checks/two_B_short_locator_readiness.json)改善了选定硬件的装料样点，但[45° 空回胶入方](four-arm/checks/two_B_short_and_B5_empty_gap.json)，不能当真实顺利交接。不能用更大 PWM 掩盖。
- B5 初态第一次通过四头共存，仍有[实件转层碰撞](four-arm/checks/two_B5_legal_layer_mesh.json)和[空回碰撞](four-arm/checks/two_B5_legal_return_mesh.json)。B5.1 齐平 3L 轴是后续试验方向，不能以摩擦式防退损失换动件放行。
- [24 mm 手推滑架](four-arm/axial/README.md)先验断电无方；启动实体短鼻与始终回归同轴的传扭连接。同时做独立双垫顺应或单舵机差动；现有接触敏感性报告不能以硬性中心做假。
- 机械真值重验从竖装、两臂接力、降托盘、裁剪邻层扫掠、主动转层、撤离、空回、连续角、救险接方逐步展开。用真实布置、负载和装配偏差，不从动画外推。

## 单臂＋转台

- 局部 [EV3 底座](turntable/correction/README.md)和[固定胎](turntable/correction/clamp-cartridge.md)分别优化；保留旧原型数字解序作为逻辑参考，不代表改版已装好。
- 新任务将固定胎接到原厂对置开合件，另设实体开/闭止挡。不以错误齿条中心距或接触区过半假设啮合。之后再做转台翻方末端、落座与底层反力的整机验证；热/失持测试仅在真实台架有操作者确认后进行。

## 仿生单手

- [20T 原厂上层传动](in-hand/five-native-findings.md)和[原厂 X 侧传矩桥](in-hand/five-x-coupling-notes.md)完成局部数字候选。独立 X 模块的 [接管证据](in-hand/five-x-module.json)不移动中心四柱，不提交贴纸。
- 下一关装配检验滑轴配合、侧托鞋切实分载和到位正锁，证明出故障四柱依然承重；然后才考虑 X 翻面、Z 装齐和同掌上层 U/U′。不能借桌面临时调位绕关。

## 后续复核发现（这些部件不能据旧图实装）

- 转台：重新居中齿条已在 321 个原生几何样点消掉两侧穿齿；但右回框仍挡新载架。另发现旧四杆 P/Q 的 6558 销轴和局部 11L 孔轴不是同向，在静止零位就有三角面硬交。换回框时必须同步做真实 X 向枢轴。任何一项局部通过都不能覆盖旧四杆与导轨的接口。
- 单手：X 模块 V1 是已证伪参考，不是装配版。同一滑架内原 18939 固定半环的原生安装孔朝 Y、旧垫梁孔朝 Z，半环/梁为真实硬交。重排 X 固定环、载梁后需重扫同件组内部，不能只查两侧接近时的移动件 vs 固定件。维持中心四柱，不松锁也不降柱。
- 四臂：B5.1 齐头原厂轴让 R ±90° 的四头同场采样暂未见碰，但尚失去 W 向实体防退；Z 整翻仍与短定位梁干涉。继续以纯原厂正锁、空回与整翻防脱为验收，不更改原控制。

### 可搭建样机阶段，不是带电许可

- [四臂 24 mm 断电无方手摇台架](four-arm/axial/drive/README.md)已有手摇曲柄实际网格和固定铰架，11 个采样角未见非配合严格交；[验收表](four-arm/axial/drive/bench-checklist.md)明确停止条件。未连接真实夹口、舵机或带载传动。轴退出仍应只移动窄鼻，不照搬整只旧旋转组件。
- 单手 [X 滑车 V2 同组网格复核](in-hand/five-x-module-v2-internal.json)改用固定半环真实孔向和外移梁，V1 本体碰撞不再照搬。轴孔网格拟合、双侧分载、真实中 EV3 传矩和 Z 交接仍未关。用 [V2 导出器](in-hand/five-x-module-v2-export.py)生成可旋转的 LDraw MPD，别先降柱。

### 最新数字证据与反例

- [四个原厂固定架的竖/横对照](four-arm/axial/narrow-root/four-stators-comparison.json)不能单凭静态净空放行。竖装在 X96 的进料过程仍有上方 3708 硬侵入；X104 的所测两侧竖直进料名义与额外 1 mm 包络清理，仍须装上真正的夹端、传力接头和固定底脚。
- [两段单输入原厂机构反例](four-arm/sequence/README.md)：有足够理论行程的长曲柄不能硬过定座；单一直槽允许提前关夹或未全开就退，准备用端位与开位独立锁，不能伪称已接同一舵机。
- [转台对置 12 mm 夹头与杯/壳连续间隔](turntable/correction/opposed-12-machine-envelope.json)：六路径几何最紧是翻方 **0.623 mm**，下界覆盖样间，不包括部件真实制造偏差、舵机架、齿条浮动和持力。
- [单掌贯穿轴 V4](in-hand/five-x-direct-v4-notes.md)已有原厂轴→杯芯→托鞋的明示孔连接和可离线打开的四步 MPD，仍不减中心托柱。原厂薄止件/短轴 A2 提升平面内容错，但竖向偏位必须证明真正分载，不能以弹簧几何代替承重。

### 机体与传力最新检查点

- [窄站原厂证据](four-arm/compact/models/S1-audit.json)：四个裸站在原输入轴位置避免早期宽轴导穿入。不能直接按原四翼底脚镜像安装；R 正脚避让原托盘手柄后，另三臂必须独立复核。若参考 X104 竖壳路线，[联合安装与方偏位反例](four-arm/axial/narrow-root/true-X104-coupled-feed-stress.json)说明两类误差单独通过仍不足。
- [原厂横销双约束台架](four-arm/and-latch/README.md)出现真正硬挡、能避免已证伪的直槽时序，但横销尚未被固定止壁闭环捕获，且实际同一执行器没有驱动到位。
- [转台原厂双侧 A/P/Q 与对置夹持 MPD](turntable/correction/dual-APQ-opposed-12.mpd)是实件模块，543 个开合/输入样点未见非配合严格交线。尚未装合完整舵机固定部和齿条抗浮，不能上电验证或宣称整机。
- [单手水平容差 A2 与独立弹簧 C](in-hand/five-x-tolerant-notes.md)分别是几何容错与弹簧反力方向试样；[直接合装反例](in-hand/five-x-tolerant-c-integration.json)说明必须改支架/受力路径。保持托柱，使用[测力模板](in-hand/five-x-tolerant-force-template.csv)而非数值假定左右成功分载。

### 最新原厂实体模型入口

- [四翼实脚、裸滑站与旧底座的原生 MPD](four-arm/compact/models/S1-4F-foundation-bare-review.mpd)：它是审核用组件加原基座，不是整机 BOM。24 个原厂孔位与实际脚架匹配，新增腿在所测盘位未出现非配合交叉。负载、双接口夹端、退让卡销与电机轴另验。竖装架另一分线的 [原厂 11L 两轴修正证据](four-arm/axial/narrow-root/housing-129/short-tie-11L-candidate/README.md)只属于 X104 的 129 件壳版本。
- [四臂横销捕获台架](four-arm/captive-latch/README.md)：实际 43857、6558 和 64179 构成挡壁反力回路，有带符号的防退出和名义样本；同一执行器如何换路仍须真实零件摆位。不把试件的独立手拨当自动。
- [整合转台原生 MPD](turntable/correction/turntable-stock-integrated-study.mpd)：已纠正旧同层纵轨重叠，并放入双侧夹架与两只 EV3。仍缺抗浮的真正力链、现有舵机的实物固定尺寸/力、反馈和真实持方试验。联合动态数据有范围限制，不得以图命令真实机器。

### 当前接续：三案均未放行

- 四臂：[3L 双偏轴裸输出](four-arm/axial/narrow-root/housing-129/twin-axial-port-3L-experiment/README.md)已独立复算，适用 129 件退鼻台架，不等于短导、W24 或四翼组合通过。首先验证后向实体防窜、真正夹指、空回、取放和正反受载，不合并不同架构的净距结论。
- 转台：[8.4 mm 轴距齿条的反例](turntable/correction/rack-inward-float-proof.json)显示内浮与相位叠加会卡齿。分别推进原厂防浮与无齿相双摇臂，不以 PWM 到位代替两侧实际持方；已有[实机数据空表](turntable/correction/turntable-loaded-acceptance.csv)，未测不填。
- 单手：中柱不退。实体托鞋回位和下止挡修正未冻结前，先按独立支撑实验设计核对夹鞋受力和接管顺序；仍不能提交物理层转或宣布可解。


### 已复算的装配阶段（仍非整机放行）

- [四臂 S1 裸场、止退轴与手闩](four-arm/recovery/README.md)：1184 个样点与 1168 段外部区间最小保守下界 4.000 mm，不含夹头、内件和受力。新夹桥不能直接复用同孔，继续机械锁、夹口和四翼接口。
- [转台 448 件宽齿条](turntable/correction/wide-full-fit.md)延展成[473 件实体回架试片](turntable/correction/wide-reaction.md)，缺舵机壳固定、预压回读和带载。继续并行研究不依赖齿相的双摇臂。
- [单手 A2 可复算 3D](in-hand/five-x-tolerant-a.mpd)与[托柱和原厂回位带负例](in-hand/five-x-stand-belt-notes.md)已恢复。仍提交 0 个物理层转；先证明实际托鞋、预载与正锁，再考虑撤中柱。

- 更正：单手 432 件无带铰鞋版的两根实轴确认存在正交共占，历史稿不能搭建，详见[原模型复核](in-hand/five-x-heel-unbanded-notes.md)。V5 A2 和中央托柱负例不受影响；改短轴另验。

### 三案当前入口

- **四臂**：[R8 四翼 912件静态与插入](four-arm/wing-r8/README.md)和[S1-G24 R2 四翼双向裸动作 1,888 样点](four-arm/recovery/S1-G24-R2.md)为两个独立设计，不能拼接结论。夹口偏心时的双侧接触、邻层、退位空回碰撞、正止退和同一舵机的机械顺序仍是关键。
- **转台**：[473 件带回架的宽齿条](turntable/correction/wide-reaction.md)与[舵机原厂反力槽、量规和双视](turntable/correction/geekservo-fixture-and-preload.md)作为一条候选；不依赖齿相的[短轴双摇臂](turntable/gearless/grounded-short/README.md)作为另一条。后二者都尚未证明该用户手上舵机实体装配与带载，不能自动运行。
- **单手**：[424 原厂短轴](in-hand/five-x-heel-short-notes.md)排除432/476的实轴共占；仍不以几何轴肩宣称实际止退。不撤支柱，需证实可重复的进方停姿和真正托鞋承重。

- 无齿相 490 件上方定位尺有禁用 32017，且原 MPD 未通过脱机自包含审计。保留为历史负证，不能当可搭；详见[更正](turntable/gearless/upper-input/README.md)。

### 当前查看与台架顺序

先看[三案离线 3D](native-viewer/README.md)。网页只切换已保存的原厂 CAD 姿态，下载后可离线旋转，并不插值为动作或解方证据。原禁用薄梁的 490 件版继续作废。

- 四臂：[RK 新裸架](four-arm/recovery/RK-REPRODUCTION.md)更正旧 R2 前后端销对顶，仅覆盖名义空载手动循环；持方时的固定件与动夹口都必须扫过相邻层，全轮次不按裸架外推。[独立 R8 前端](four-arm/wing-r8/front-reviews/README.md)仍有实三角碰方和单向防脱门。
- 转台：[572 件原厂随动支点](turntable/correction/551-combined-preload-and-seated-return.md)对自由端仅做到数字几何；牵引端弹性、半空失持时独立接方、实际舵机和三驱动实测仍是门。另有[纯离线的观测记录验证器](turntable/physical-witness/README.md)，没有任何控制输出，合成测试不是机器试验。
- 仿生单手：[436 件平动托鞋双挡](in-hand/five-x-level-shoe-two-stops-notes.md)允许查看原厂小样的相邻位姿，中央支柱原位；回位预压、持续分载及实际握持仍未测，禁止据图撤柱／上电。

- 无齿相分支更正：**动态结论更正：原 `coupled.py` 五阶段扫描结论暂撤。** 对比旧机架实体时，原始 LDraw 网格少了基准所需的 Y/Z 轴变换。改正并逐点校验以前，原本‘0 新严格交线’的五阶段结果不能用于选型或放行。该错误不影响各自独立的静态原生零件/签向检查、MPD 实体几何和离线能打开的结论，也不影响使用独立脚本的宽齿条 551/572/600 方案。

### 新证据与首验优先级

- **单臂＋转台先做断电无方首验**：[600 件原厂结构／测量表](turntable/correction/600-oem-unpowered-fit-and-first-measurement.md)与[一页首验单](turntable/bench-first-check/600-断电首验单.pdf)。四个预压支点进同一模型；仍缺实物舵机/力、半空失持后独立接方及真机解方。另一条[无齿相五阶段已按正确坐标复跑](turntable/gearless/coordinate-revalidation/README.md)；旧434[固定架与折架反例](turntable/gearless/catch-refusals/README.md)不是600, 也不能拿任何一条当作接方通过。
- **四臂 OUT8 只改善裸支承**：[原厂3D、BOM和拒绝记录](four-arm/recovery/out8/README.md)：静止裸架在指定偏差下的邻层几何余量下界 2.092 mm，未涵盖夹头。原 P2 后向夹不到；前向 P2 在真托盘/架测试19帧全有硬碰。下一版保留原脚与真反力路径、改窄夹口和桥孔，不把滑轴当固定销。
- **单手**：仍须用真实原厂夹鞋解决装配、回位力和持续分载；不撤中央支撑。未作实机层转，也未完成任一整机实机解方。

- **单掌 472 外侧装轴**：[夹鞋外门装配研究与原生 3D](in-hand/five-x-level-shoe-stock-outboard-notes.md)：解决了原轮在位阻挡固定轮支架的数字装配次序；门外轴套缺失仍可脱出。原中央支撑不撤、无实测持力。[独立全转负证](in-hand/five-x-level-shoe-stock-472-roll-negative.md)已检出 472 原外门结构与固定 EV3 框在正、负转角均硬碰，只保留断电低位检修研究，不作为可转动设计。
- **转台 N4 对照**：[原厂前架和原杯首触证据](turntable/correction/600-independent-front-catch-study.md)：前架必须撤出才有完整转杯净空，名义直落由原杯先触或两端同时相切；独立后向接方仍未证明。不改600断电首验范围。
- **四臂 R8 对照**：[窄轮和弹性回位拒绝记录](four-arm/wing-r8/narrow-contact/README.md)，与OUT8分开；显示的夹头样点不代表能避开邻层并可靠握紧。

### 单翼机械门与下层接方门

- 四臂 [W16 单R原厂模型](four-arm/recovery/w16-single-r/README.md)能通过改托盘、改侧桥后的 0→16 mm 连续开爪直伸。不能夹持和同相转层：+52.5°、−11.5°已有硬碰，±90°未到，周期开环且无实测夹力。下一步找能让实际6536通过并为锁夹提供真实反力的独立原厂架构。
- 转台 [600 杯下真实旋转边界](turntable/correction/lower-guide-principle/README.md)用于限定独立低位导流，不等于接方支撑、N−1 或实测。下一步应有不随18938旋转的真正反力支点，不能让导流件自身进入盘转；继续把600一页单保留为断电无方的唯一首验。
- [新三案离线 3D](native-viewer/QuadCuber-offline-inspection.html)：OUT8、600、472为原厂冻结 CAD。不是连续自动解方，单R改架另在上方自己的MPD，不在该静态查看器串成动作。

### 进一步排除的局部改法

- [四臂 W16 的 A32449 / B90 四姿回放](four-arm/recovery/w16-architecture/README.md)：前移避开架但硬轴套进目标层；重定向旁路局部去碰，但补齐真实承力后撞原手闩和后支撑。保留原控制；下一轮比较夹压与回转分离的架构，不继续把碰撞堆到别处。
- [单手双小轮近杯与 24316 实体轴座](in-hand/five-x-level-shoe-near-cup-fit-notes.md)：轮廓样点有可放点，但真实轴座与原连杆/轴套干涉、缺双向止挡。这两条都不是购件建议。仍保留中央托柱，改作独立两相托鞋或受机械限位的回位对照。

### 从解序回到机械验证

- [600 离线解方记录器](turntable/offline-trace/README.md)：对两组合法54格、各22层步有373/370段纯数字重放，非法状态拒绝。底层动作仍只有很少端点命中现有名义扫掠；下一步补双向和半圈的真实杯/方/上夹相对几何，不补假的夹力或物理状态。
- [四臂夹压与回转分离](four-arm/recovery/split-principle/README.md)：双原厂环与直杆量规看到了空间；实际十字轴在45°阻住，原轮端面硬件先接触。只有独立保持与传力真的做出来，才可将夹头与旋转组合。

### 真架构的当前阻断

- **600 转台**：[底层 D 的齿轮与杯轴实形碰撞](turntable/correction/bottom-D-study/README.md)，及[原轴装配窗口与双向止退失败](turntable/correction/bottom-D-study/stock-assembly/README.md)。数学解方轨迹保留，但底层所需的物理动作不可用。原相位穿齿和杯脚碰驱动轴是两条独立问题，降轴名义可得到净空但未正止退。首验仍限断电无方。
- **四臂**：[原厂横锁、假锁与两条退叉拒绝](four-arm/recovery/indexed-input-lock/README.md)。停站锁住的是滑舌，不是魔方。两股外置叉若能独立退出才可考虑推进，旧叉的停放余量不代表能从工作位走过去。
- **单手**：[两相闭框与真假锁证据](in-hand/two-phase-coupon/TWO-PHASE-COUPON-README.md)；[原厂端位套筒](in-hand/two-phase-coupon/end-sleeve/STOCK-ENDPOINT-README.md)退后和指定旋转件分离，但接入受旧轴挡阻止。下一候选只在停站由固定侧托举原32140，不能以上一小桩证明支架或受力。中央托柱继续保留。

- 四臂 [单R径向外叉](four-arm/recovery/radial-input-fork/README.md)：在零位先拔独立键，沿真实64 mm 路径退、回名义至少0.400 mm，原机械真锁保留。不是有了自动退叉，也未闭合两侧夹力、转层和保持；下一步改查夹力从滑舌到原厂夹口的真反力。
- 单手 [停站原厂滚轮试样](in-hand/two-phase-coupon/station/STOCK-STATION-README.md)：两侧各27姿对原生32140纯向上接触；X96固定横梁进装几何通过，X72互撞。轮和固定横梁尚无导轨或可靠联接，掌杯的两侧低位正锁、到位读回以及分载未完成，不撤中柱。

### 三案实机验收入口

[三案实机验收矩阵](PHYSICAL_ACCEPTANCE_MATRIX.md)：分清数字几何、真实持力/失持保护和独立六面复原记录，不假设三案已通过。转台 [32209同姿侧入](turntable/correction/bottom-D-study/low-stop-precheck/PARKED-PATH-ADDENDUM.md)只有局部名义装配窗口，键面、实际相位和两个方向止退仍各自待证。

- 四臂 [原厂32526后置摇臂负证](four-arm/recovery/tongue-jaws/STOCK-SPLIT-R-32526-ROCKER-HOLD.md)：定长几何能闭合，但是零位撞原 U48 轴与真横锁，远端未成座。保留原横锁及正边反力，不扩大成四翼可夹。
- 转台 [独立 EV3 转子/7229 轴肩筛选](turntable/correction/bottom-D-study/low-stop-precheck/ROTOR-7229-NOGEAR-HOLD.md)：低位没有外架碰撞但圆袖包入十字孔，高位真撞承梁。更短原厂轴零键入或撞真毂；不再试换小止环，下一步换可装而有真实双挡的轴承/输出架构。

- 单手 [双独立轮槽与轴座拒绝](in-hand/two-phase-coupon/dual-seat/DUAL-42610-README.md)：名义肩及轮槽有局部双挡，轴座自身仍可外退，带偏时部分初始姿就硬撞；不算实物概率。保留中央托柱，[最少实物量测计划](in-hand/two-phase-coupon/dual-seat/BENCH-MINIMUM-MEASUREMENTS.md)先零点与无载止挡，再讨论分载。现不要求用户拆件或带方。

- 四臂 [双侧外走廊真件对照](four-arm/recovery/outboard-corridor/STOCK-SPLIT-OUTBOARD-CORRIDORS-R-HOLD.md)：实际拉杆在假设正交邻扫内留出几何余量，但合装后旧叉一退出即碰新负侧拉杆，独立长舌又碰导圈。独立退叉旧结论不变；不能把两组各过的子系统合称全机过。
- 转台 [降20 轴盒](turntable/correction/bottom-D-study/drop20-cassette/CASSETTE-DROP20-HOLD.md)与[保高中心通道](turntable/correction/bottom-D-study/center-drive-datum/CENTER-DRIVE-LIMITS.md)：原机床、EV3、承杯三处均制约直接降位；单环通孔不是整机贯通。应比较可独立回框的新台面驱动子模块，不能仅挪轮轴、删旧承力或假定接孔。

- 转台 [600 单页离线轨迹技术预览](turntable/offline-trace/review/README.md)可独立选择两份数学日志、逐帧看名义轴和缺证理由。Node 真解压及逻辑复核；真实 Chromium 无法在本次环境跑，不能称浏览器验收；不替代原厂三案 3D 或实机复原。
- 四臂 [新夹担反向退叉](four-arm/recovery/outboard-corridor/STOCK-SPLIT-OUTBOARD-OPPOSITE-INPUT-R-HOLD.md)即使保持U56真锁并先拔U64键，反向才0.410 mm便硬撞长舌。正反两路皆排除；下一轮换接口，不重复微调此叉。

- 四臂 [偏心／滚角误差预算与轴外输入](four-arm/recovery/offaxis-press/STOCK-STOP-OFFAXIS-PRESS-R-REVIEW.md)：名义16 mm整叉各余1.333 mm；指定偏心0.8 mm、滚偏1°的保守结果已转负。优先原实物零点、托座和支承相对层缝，不建议加夹力。轴外新触点可复算，旧外叉停车冲突，不能合装。
- 转台 [外置独立轴盒与低位中心驱动比较](turntable/correction/bottom-D-study/architecture-compare/D-DRIVE-ARCHITECTURE-CHOICE.md)：三只原生齿轮名义齿带共高，但真实相位/啮合仍未验；X48内探4 mm的原厂轴挡撞杯。外置架优先研究，不是已选定可用方案，不否定需要新的承力与止退布局。

- 现机四臂 [可选、断电、原位对中记录](four-arm/recovery/original-jaw-alignment/ORIGINAL-JAW-ALIGNMENT-OPTIONAL-MEASUREMENT-ZH.md)与[空表](four-arm/recovery/original-jaw-alignment/original-jaw-alignment-blank.csv)：把实际层缝、整体硬叉包络和两个测站分开，不把CAD名义16 mm写成实物读数。只在用户主动选择时使用，不为取数拆件、买件、拨动或转到另一相位；未知项填NA。

- **转台新方向**：[独立翻压转台的动作链与五个验证门](turntable/independent-dock/README.md)。参考作者实拍，先独立台面和单个真实底层，不给600叠件。纯方向枚举 24×6＝144 对，不是装配或实机结果；保留[外置双挡的真实装入负证](turntable/correction/bottom-D-study/architecture-compare/external-e1/)。

- **四臂**：[原厂 30374 单轴向对中量规](four-arm/recovery/outboard-corridor/STOCK-SAME-AXIS-REAR-TRIGGER-R-HOLD.md)到原舌背前不触导圈，不能解开真锁。已复现原32449硬叉在同一偏心0.8 mm/滚偏1°工况干涉正在拧的相邻层；后端量规不改变近方包络。
- **单掌**：[固定 U 工位的41677上挂／下挂反例](in-hand/two-phase-coupon/upper-station/UPPER-STATION-README.md)逐字离线重建。上挂不接管原40490，下挂会跨邻层；两枚中心的24朝向逻辑不等于真实读回。保留4中央柱，零层提交。

- **独立翻压转台已核到零件**：[51件原厂子装与双姿3D／单独12/36齿面复跑](turntable/independent-dock/README.md#两个已独立离线复跑的原厂小样都不是整机)。承杯用真X向环孔，但上下原环刚性互交，单独保真实卡扣/止退门；12/36扫描不放行，不能说原作者实机不能转。两个包不同机架，0个新实机转层。

- **四臂改近方实体**：[11478＋24316近方试片的4帧自包含3D与签名对照](four-arm/recovery/near-hard-twin-stop/README.md)。保留原输入时两方向仍会用新硬件挡住邻层；主动R的18个采样未见新硬交不抵消保持态反例。不再重复这一对薄板拓扑。
