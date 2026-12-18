# 三案首件实机见证准备（HOLD）

这是待验收数据清单，不是试车步骤。未改变机械、固件、审阅器或设备，未安装/采购传感器。实验分支读回快照为 [c0d380f](https://github.com/gonewx/quadcuber/commit/c0d380f844e327fec5b38de3ee1359f767560430)；其相对 [9ac0a78](https://github.com/gonewx/quadcuber/commit/9ac0a781a7f34b0bd9fe046e15f68468430b1df0) 的新增文件不涉及 Pico/接线。每案的版本只为下表所述首门所用，不拼不同构型的几何、承载或往返记录。

## 两类互证来源，不等于两个来源身份

- **外部光学**：保留原始连续帧、可见性、基座参考、几何标定和误差；读实际末端、方中心/层缝/中心面方向、承托相对位置、滑移和非目标层位移。扫码另保真实六面首扫、每步实方见证、终了新扫。电机轴角、渲染、旧照片、遮挡中插值或同一原片拆成不同角色都不是独立见证。能看见压合不等于能量出承重。
- **独立机械量测**：真实受力路径上，左右各有独立标定和原始通道，分别记录方向、受力/抗滑下界和相对滑移；原承托及接管件需有可区分的支反力证据。另从与静架相连的实际硬止面/锁舌采集到位、抗拔/受力方向、回位状态；只有开关响或“销在位”不能证明承载或防脱。独立力通道应能看出一侧失联、而非总力不变场景；串联同一报文、同一个基座总力、一份原始样本复签均不算双侧。
- **v1 身份门独立于物理充分性**：左、右、限位须有三个不同来源 ID 和公钥，并均不同于指令、独立运动观测和独立扫码这三个来源 ID；每份角色原始 ID/摘要不得复用。可按“外部运动测量＋独立扫码，左/右各自的力通道＋硬停独立读回，外加 Pico 指令”理解，并不规定实际已有这些设备。恰有两个物理读源时可以留下局部证据，但不能给 v1 全角色打勾；另取 ROI、重签、换 MCU 字段名都不能补。v1 固定 `holding`/`at-required-stop` 要整个声明动作窗都成立；本应张开的夹口、在运动中离开限位、逐侧移交都不得改名成全程 `holding`。表中首件记录可作人工审阅原始资料，不保证可直接填成 v1 正例。

## 三案各自最小首件观察

| 案与首件范围 | 光学：分别看什么 | 机械：左／右及独立硬停，不能互相代理 | 首个否决／证据不足 |
|---|---|---|---|
| **四臂，原高托→F/B→原高托的交接窗**；选三驱固定 B 候选的同版装配，无负载转层放行。 | 高托相对同一底架的实际高度和方位置；F/B 各胶胎接到的格带及层缝，观察方与夹头是否同动、邻层是否夹入，保留原托接回到任一臂松开前的连续窗。B 真实零位另读，不能凭另一臂编码器。 | 左／右是两个独立持方支路 F、B（角色绑定实体 ID，不是视野左/右）。分开记原托支反力、每臂有效持力、原托卸载前 F/B 同时承担且无外援，返程先证原托重新承担；独立读高/低真实止挡、B0 保位和可承正反扭的实体锁。 | 双钥或高位视觉只能证位置/配置，不能证接重；B 双梁名义可进但已见横轴向内退出、未成双向止退，故当前即使拍到接触仍 HOLD。实际仅一侧接到、夹跨层或在释放后才补见证须拒。原机接到边/跨层和 CAD 局部反例不等于已量到同轮夹力。 |
| **单臂＋转台，600 断电/无方局部为当前见证上限**；第一份带方记录目标是同一装配的杯座/双夹交接，D 单层按实际安全门另审。 | 真杯角与方实际角分读、方底与杯的座合/滑移、每侧真实夹口；如另有带 D 的合格原始记录，验证上两层静止、只有 D 真动；Y 整方时夹必须真实退净，X 翻方读两侧和返杯落座。 | 左右各自测实际夹爪支路；杯另有重力支反力，X 由原杯卸载前两侧重叠持方，回座后才允许松。硬限位为实际杯/轴两向止退、阶段必需的物理停位；夹持构型如采用 600 四端随动件，四端数据本身仍各独立，不由左右夹口合力替代。 | 驱动角到位不等于杯/底层到位。600 同版 D 已见非啮合杯件碰 3706，32 个四端记录项未测；239 另有空行程与上孔唇负证，不能借来填 600 的 D、A 输入或保持。飞行段无实体接方与实测抗滑不放行。 |
| **单掌，原中心柱→同掌双杯→原中心柱交接窗**；首门只关乎掌内承载，不做层转或设备动作。 | 从掌体基准同时辨左右杯/托鞋、柱顶、退净的停站拨件及方相对掌体的位置。标记实测姿态后仍需分清是整方朝向变还是 U 真层转；台面、第二只手/夹具承方计为外援。 | 左右各独立记杯/托鞋有效支反力、方向及共同承重区；原柱的支反力消失前确认双侧接手、返接先成立；直接读掌内每侧真实锁/轴向止脱和固定停站驱动离位，不能拿舵机角/拨件碰到32140代替。 | 464 停站真轮仅确认局部相切，±90° 可能输入已走而不接触；无竖导、低位正锁和分载实测。64781 轴尖见证也只有名义间隙，端挡固定与承载仍待验。任一侧无信号、柱仍在承重或退净未知，拒“已接管/可转”。 |

## 当前来源清单及最小共用记录

| 当前仓内来源 | 可保留什么 | 不能填什么 |
|---|---|---|
| Pico + EV3 A/B 正交编码器、Pico 串口 | 指令、编码器原计数、轴角估计与空载历史。B1 有同一马达轮插四通道各 20/20 的空载记录，及舵机输出动作记录。 | 末端真实位置、左右夹力、杯/托支反力、硬挡实际到位或失电机械保持。Geekservo G/+ /S 单信号是 PWM 输出，不是力/位置的独立回传；GPIO 预留不等于有开关/独立采集。 |
| 手机慢动作/相机（文档列为量具，顶部视线为计划） | 若取得同版独立标定原始档，可作为实际几何/动作或方态来源。 | 当前只核到历史旧中马达下垂照片等，不是三案交接；没有同构型已接入且标定/同步的相机、真六面扫码原始流、逐侧测力或真实限位原始流的仓内证据。不是断言用户没有相机或器件。 |

共用一条记录的最少字段：构型/实际装配与改版 ID、方 ID/实测边长、工况（角度、方向、正反外载/力臂、失动力状态）、事件 ID/相序、原始文件 ID 和摘要、物理采集源与通道 ID、校准/零点与误差、统一时钟或校过时差及原始区间、可见性/掉样、每侧真实保持与原承托卸载的窗口、真实限位 ID/方向/状态、方与目标/邻层的独立几何。实机整轮另须按冻结验收输入保留两组独立开局 54 格、每步实方变化和新终扫；这不是用 54 格替代力学。

- 分别保留 `未装/无源`、`不可见/过期/不独立`、`直接反证`；前两类是 UNKNOWN，不填 0 或 `false` 冒充测量，均拒接重、放行与实方提交。判定先接后放时，应在校正最坏时差后验证“接手已成立”早于“任何原侧开始卸载/松开”，并覆盖实际卸载/运动；带载测值下界扣除误差后仍须大于已批准载荷/抗滑需求（不在此编造数值）。迟到的正证不能修补已经发生的释放。反扭与承重分审：真实托住不推出正反拧层不滑；静态空载通道测试不当作掉电持方。
- 当前三案的首件物理见证均不足以放行，0 指令、0 实物面片提交。没有经过独立确认的被动承托，不推导任何自动释放、盲退或重试动作。

## 仓内依据

- [四臂高托交接](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/four-arm/B-upper-handoff/README.md#L3-L8)、[三驱 B 双梁退出负证](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/four-arm/B-double-bridge-shoulder/README.md#L3-L8)。
- [转台 600 四端空表及读数边界](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/turntable/correction/600-oem-unpowered-fit-and-first-measurement.md#L15-L21)、[D 非齿干涉](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/turntable/correction/bottom-D-study/README.md#L5-L13)、[D/X/Y 独立离线观测合同](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/turntable/physical-witness/README.md)、[239 孔唇局部负证](https://github.com/gonewx/quadcuber/blob/c0d380f844e327fec5b38de3ee1359f767560430/mechanical/experiments/three-way/stock-technic/turntable/correction/upper-lip-seat-local/README.md#L3-L9)。
- [单掌 464 停站](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/in-hand/two-phase-coupon/station/STOCK-STATION-README.md#L3-L13)、[64781 端挡](https://github.com/gonewx/quadcuber/blob/c0d380f844e327fec5b38de3ee1359f767560430/mechanical/experiments/three-way/stock-technic/in-hand/palm-64781-stock-exact-cap-probe/README.md#L3-L7)。
- [Pico 接线](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/wiring/spec.py#L7-L13)、[PWM 仅输出](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/firmware/pico/motor.py#L88-L119)、[慢动作量具与限位引脚预留](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/docs/single_arm.md#L34-L51)、[历史下垂照片的身份](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/docs/single_arm-results.md#L95-L99)、[B1 四路空载记录与未测项](https://github.com/gonewx/quadcuber/blob/c986ce272308a87fcf7aae56f0bc2980a7b8eb58/docs/b1-motor-channel-debug.md#L44-L69)。
- [v0 实方证据链](https://github.com/gonewx/quadcuber/blob/9ac0a781a7f34b0bd9fe046e15f68468430b1df0/mechanical/experiments/three-way/stock-technic/acceptance-log-review/README.md#L3-L9)、[v1 源身份/窗口/恢复边界](https://github.com/gonewx/quadcuber/blob/c0d380f844e327fec5b38de3ee1359f767560430/mechanical/experiments/three-way/stock-technic/acceptance-mechanical-review-v1/reviewer.cjs#L34-L126)。
