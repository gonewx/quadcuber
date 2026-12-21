# 新版转台固定 D：单动作输入验收（HOLD）
仅用于离线 QA。不是硬件程序、运行指令或真实采集。现有 createRun 是消费端，旧 testRecord 是已记录的固定 D 循环检查；二者不为新版 CAD 或采集背书。

| 输入 | 数字侧可验 | 不可填成实物证据 |
| --- | --- | --- |
| 同版根 | 锁 CAD commit、MPD 根和源 SHA；锁部件实例、活动子组、驱动关节 ID 与单位。每帧引用同一锁；混版拒绝。 | 不用旧 205/600 动画、239 局部或无小齿轮的 Zlock21 凑可动整机。 |
| 初始条件 | 一次原生 D：冻结世界方向、中心色映射、目标层/正负号；记录有效初始 54 格；先核静态就位。 | 合成贴纸、计划角度、CAD 停位不能代替独立曝光、实测零位或落座。 |
| 驱动与方体 | 提供单调 tMs 的起始、中间、末帧；同一证据帧内有驱动关节、底杯及目标层相对上两层位姿。签名角一致；上两层在转层期间不随底层转；只由末态事件更新贴纸。分别报告采样和连续扫掠；禁止插补缺帧。 | 电机编码器不是杯或方块实际角度；CAD 时间不是采集时间；没有中间记录不能假定全程成立。 |
| 持方、反扭、支承 | 同版 CAD 可核对接触几何、反扭传力路线以及全行程净空；离线观察器可拒绝缺证、错层、失持及角/贴纸不一致。 | 布尔 held、CAD 重叠、舵机位置或估值不能填实际接触力、层缝/接触区、滑移、独立承托与断能保持。真实记录需独立原始采集和批准过的标定、误差及共同时间。 |
| 结束及归类 | createRun 只在真实模型证据适配器给出合法事件链且检查通过后允许数字提交。合成名义例 QA_ONLY；混版或缺证 HOLD/0；合成负例验证拒绝而非声称实际故障。 | 真实起止曝光、身份、时间、独立实测以及失败／中断不得由演示输出生成；任何单步或数字通过都不是实体六例。 |

接入：mechanical/experiments/three-way/viewer/run-ui.js → current.engine.compileMove → core/cube3.js:createRun；仅评估现有 turntable/physical-witness/turntable-physical-witness.cjs:testRecord 与 contact/pose replay 的软件门。先断开所有输出接口。此次不跑解算和旧测试，不写 Git，不用设备。实机仍 0/6。

## 5L 直连和机架支承：两套参考几何，不是新总成

- [历史电机与输入齿轮 MPD](https://github.com/gonewx/quadcuber/blob/5a8ff1d9105ad455d52b531b47dac928615194ac/mechanical/experiments/three-way/stock-technic/turntable/correction/bottom-D-study/bottom-D-minus3p0-shaft-collision.mpd) 中，15462 原厂 5L 轴扣除端部过渡后，十字截面在近端键槽名义最多重叠 25.5 LDU（10.2 mm），不到远半键槽。齿轮宽度中面到最近的壳毂候选支承边相距约 30 mm。候选圆柱面的名义吻合不等于实物能承力，不能把键槽长度算作轴承跨距。
- 在独立的 Y349 固定机架参考（51 件目标基线、16 件固定底架、10 件 Y 向底梁、21 件 Z 锁；不含短轴横锁）中，轴线 X0/Z100、Y171–220，逐三角裁切后最近固定件仍离轴 70.859 LDU（28.34 mm）。两处外围固定孔沿 X，不可直接承托沿 Y 的轴。CAD 检查没有把停放的齿轮或电机算作机架支承。
- 对照 [51 件基线原厂回转副](https://github.com/gonewx/quadcuber/blob/5a8ff1d9105ad455d52b531b47dac928615194ac/mechanical/experiments/three-way/stock-technic/turntable/independent-dock/carrier51-zero.mpd)：18938/18939 的最小有效通径至少 24 mm，15462 十字轴身外包径 4.8 mm。它可穿过回转环，不能直接从环得到径向支承。

后续必须在同一新版本确认轴的径向承托、双向轴向止退，以及受力回到固定机架的路径。历史网格出现的微小键槽相交对求交阈值敏感，不作制造公差结论。未进行支承加载、完整装配、浏览器操作或实机动作；固定 D 仍是 HOLD。

## 60 齿环承托转杯：保留路线，不等于驱动放行

在上面的 [51 件基线 MPD](https://github.com/gonewx/quadcuber/blob/5a8ff1d9105ad455d52b531b47dac928615194ac/mechanical/experiments/three-way/stock-technic/turntable/independent-dock/carrier51-zero.mpd) 中，18938 外缘为 12 组真实的 5 齿段，即 60 齿。18938 内环与 18939 固定环同轴；名义公共圆柱半径 37 LDU，Y349 基准重叠区为 Y156–170 LDU，中心是 X0/Z0，不是输入轴 X0/Z100。固定环的四个 X 向端口（X±40、Y180、Z±20 LDU）可在 CAD 中沿固定腿追到机架。既有分段几何证明了传力路线的形状，不证明配合游隙、强度或装入；转杯承托和小齿轮支承是两件事。

69779 名义齿轮位置 (0,160,100) LDU；历史 EV3 输出轴 (0,250,100) LDU 只是停放位置。在同一版本明确固定电机、独立承托小齿轮并核对完整相位、载荷和轴向约束之前，不能把旧裸齿检查算作装好的传动。旧 94 件场景的 32269 曾与外圈相交，不作可直接替换件。60 齿环不代表已经完成带方动作或整机放行。
