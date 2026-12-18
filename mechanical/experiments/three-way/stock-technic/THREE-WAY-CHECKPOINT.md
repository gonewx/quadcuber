# 三案当前对比与验收入口

**全部 HOLD。** 这里是实验分支的证据路线图，不是制造/接电/解方说明。三案只使用原厂未修改 Technic 结构件，既有舵机、马达仍需确认接合和实际响应；不将名义 56 mm 当实测尺寸。

| 方向 | 已验证到哪 | 先解决什么 |
|---|---|---|
| 四臂 | [原夹头](four-arm/native-head-factor-separation/)已用相同网格分别复现跨层和掉夹；[窄夹头](four-arm/11478-flat-jaw/)在模型中远离邻层，仍会因上下偏斜而失接；[双导向和独立预压](four-arm/11478-dual-guide-preload/)在 CAD 中可分出两条几何力路，不代表已测得持力。预压件自身走不了 12.5 mm 主张口。 | 末端独立补偿必须保留主张口/退让；导杆不能抽出，后板要有真实装序。第一次带方验收先观察 F/B 是否在降托前同时接管，不直接试拧。 |
| 单臂＋转台 | [中央双轨](turntable/correction/forward-twin-slide-witness/)在直立名义方有极小余量，倾斜及卸料已有反例；[外置双轨](turntable/correction/cap-rooted-external-twin-slide/)外置的 24 件相对固定方心可避方，不包括工作端、进出料、开位锁或实际承载。 | 第一关是两侧都真实保持在开位，任一侧失开时不得启动 B。在原架端形成独立反力路径、验证台面和夹具是真正实体接管后，再考虑 D。 |
| 真单手 | [移轴齿传动](in-hand/palm-geekservo-offset-16-16-24-drive/)名义 48 mm 的 193 个采样点仅验证齿面。实际轴承的物理间隙未测，不能拿网格分面的微小交线断言会卡；A 主轮防拔未闭合。[轴尖端挡](in-hand/palm-64781-stock-exact-cap-probe/)排除一处不实的止挡面。 | 先证舵机十字公轴不拔脱、原厂转轴与支承在实际公差下运行及挡梁回到静架，然后才测两侧承载是否先于中心柱卸载。 |

## 12 月 18 日：先看本轮能排除或复跑的证据

- **四臂：[18 件随动共托](four-arm/11478-crosslinked-centre-support/)。** 两片原厂托面由两根下横梁和四枚原厂销连接。同版 1152 件四翼停在零转角，整体直退 0–40.8 mm 的名义净空下界为 0.40 mm。三张原生姿态只对照空载及理想 56 mm 方的静态位置；不是原 988 件六态的下一帧。实际双面接重、高低硬止、导向、拔出风险和旋转扫掠未闭合。四处压合面能向下传力不等于向上抗拔。
- **单臂＋转台：分开看 [低杯 51 件](turntable/independent-51-static-path-summary/) 和 [高杯 74 件](turntable/independent-68-D-keyed-Z-sleeves/)。** 低杯有原厂环座和明确装序，但不等于带方双向夹持。高杯六个套件的同步几何仅是数字姿态，既无真实联动，也未证明能确认方已居中并安全锁住。不同高度及不同底架的证据不能互借。
- **真单手：[原四柱之下的固定 U 脚反证](in-hand/palm-fixed-u-foot-conflict/)。** 局部原厂挡面可截住一个轴向行程，但旧固定脚的假共孔及实体穿入仍切断反力回路。原四柱保留；不能把局部两侧限位写成已承载，更不能外推为整掌换握。

### 本轮已排除和可继续的结构

- **四臂：** [两种直轴导向](four-arm/11478-grounded-guide-duty/)分别在很小的转层角就侵入方体，或不足 16 mm 即受原底脚平面限制。独立 [8 件浅托](four-arm/11478-outboard-short-swing/)在两组固定张口下分别下降 20/32 mm，再横移 39.7 mm，名义 0.80 mm 净空可退出理想方投影；不等于可装回旧机或已有导向、硬止和接重。
- **单臂＋转台：** 同低杯的[右侧闭框](turntable/independent-61-right-stock-return/)和[独立三角副支路](turntable/independent-61-right-triangle/)分版复算。没有副支路时，失去一根上销可导致指定虚拟摆角下高孔约 1.955 mm 位移；补强约束该摆动，但补强销自身防拔、带载、左侧、整机都没证。另一套 74 高杯的[人工 L 规](turntable/independent-74-manual-L-alignment-shoes/)不作为自动化；[六只原厂鞋](turntable/independent-74-opposed-keyed-guides/)不能用原键径向开合或在底下停车，不能把换规当自动定心。
- **真单手：** [X40 右侧局部返力](in-hand/palm-fixed-u-x40-local-return/)已验证停在 q48 时与 U 旋转组分离，左右两个局部止退有独立真件证据。该低止挡没有独立捕获上销，本身也仍依赖弹性扣；D 板回同一静掌和上方真实电机固定尚未闭合。没有用它替旧全掌补证。

## 05:32 后新增的独立证据（依旧未放行）

- **四臂：** [开放托床](four-arm/11478-open-seat-keeper/)采用两片可撤扣，不再把托孔套进横轴。两侧有真实压合面，但**没有托也能闭扣**，浮托也不能用锁位识别；持方、托接重与转层许可是三项不同的门。
- **单臂＋转台：** [低 61 左右基架](turntable/independent-61-opposed-stock-base/)保留真正锚点，[固定八鼻](turntable/independent-61-upper-hard-nose/)不夹方。右侧[拆耳架](turntable/independent-61-right-split-drive-seat/)只给原厂曲柄局部净空。另一台 [74 的外撤回程鞋](turntable/independent-74-Z-outboard-return-shoe/)只压一只 Z 套，退出不证明套回位；两版证据不互借。
- **真单手：** [G2 两路底脚](in-hand/palm-g2-dual-stock-seats/)能形成真实支撑域，但旧柱仍承重时不能推断新脚各自分载。[独立移动笼](in-hand/palm-g2-candidate-moving-cage/)只是数字随动，横偏约 2.125 mm 的故障对照能失去两个支点，仍不能撤柱。
- **演示：** [七份静态原厂引用索引](native-viewer/static-native-source-index.json)不启用动作键；[两组合法乱方附表](acceptance-route-debug/STATIC-NATIVE-APPENDIX.md)保留六条机械路线均停在首步。数字复原没有冒充实机。

## 前鞋与原销、分体肩的复跑更新

- **四臂：** [前鞋与原 2780 同退](four-arm/recoverable-front-cassettes/)而非从模型删除残销。已知托盘由独立支点抬持 0.40 mm，两个高度都复现：两侧实际侧退 8 mm 后，硬托的第一严格碰撞样点是下移 4.05 mm；仅一侧退到位、另一侧掉鞋留下销，首样点是 0.85 mm。数字托持不是实际承重；保持、抗滚和载荷尚未过门。
- **单臂＋转台：** [低 61 的 X 向末端](turntable/independent-61-M-X-slot-screen/)仅证局部约 1 mm 输出，不能由运动游标推断导向已固定。另一个 74 样机的[分体肩](turntable/independent-74-split-stock-shoulder/)和[右侧低绕](turntable/independent-74-split-right-underroute/)可出现夹套止面，但真实安装与独立防上爬未成立，不借低 61 结论。
- **真单手：** [旧冠短轴盒的接驳座](in-hand/palm-g2-short-axle-box/)保留局部回力练习，不是现有驱动已接入，也不证明转层与换握。

## 预览与实机的边界

[一条命令生成三种局部 3D 的统一入口](native-viewer/three-local-previews/)。[五份现有局部页的实浏览器检查](native-viewer/three-local-previews/FIVE-LOCAL-CHROMIUM-HOLD.md)只通过精确输入预检，未启动浏览器。新增的[原腕足与独立空杯两份静态原件引用](native-viewer/first-same-revision-diagnostics/)没有动作键，不能与旧页动作合并。

- [239 转台只读 3D](native-viewer/orthogonal239-bound-preview/)绑定 73 个已取样位置，可生成局部查看器。离线核对了实际 Three CPU 实例，**真实 WebGL、拖动及整机交互未算通过**。未验的开位保持、夹方、D 层和完整复原全部禁用。
- 四臂新增：[四翼新环根无方六态](native-viewer/four-arm-ring-empty-local-preview/)分别显示 R/L 开闭，静件许可未确认的 48 个仅不绘制，988 个全源件仍进入机械审计。没有底架驱动、负载夹持或旋转资格。
- 四臂：[薄夹五态 3D 源](native-viewer/four-arm-11478-local-preview/)和[原厂夹头 MPD](four-arm/11478-flat-jaw/)已复跑，数字方三轴 56 mm；旧四臂整机只作独立参照。没有把薄夹头装回旧机或播放未经核验的动作。
- 真单手：[16／16T＋24T 齿条局部 3D 源](native-viewer/palm-16-24-drive-local-preview/)列出 193 个已核姿态。可生成独立双窗，分开看齿面传动和轴孔争议；没有完整掌架或舵机运行，也未验证真实浏览器。
- 尚缺的整机动作：四臂的降托接管后正反转层；转台的独立开位锁及杯接管后 D 层正反转；单手的中心柱至两杯交接、再单层正反转。每案最终需同版整机模型，部件、固定/随动和魔方层一一对应。
- [实机首件见证清单](acceptance-mechanical-review-v1/FIRST-PIECE-WITNESS-HOLD.md)区分编码器读回、真实运动、机械承载、限位和六面识别。即使 [独立审阅器](acceptance-mechanical-review-v1/)认可了签名及记录结构，也不等于实机通过。每案都要分别以两组不同合法乱方独立首扫、完全无人操作层转，终了再独立扫六面。

[参考演示：单手换面和单层转动](REFERENCE-MOTIONS.md)。

当前排序是**先证故障下仍安全的承力/锁止，再做带方单步，最后对照三案的整机速度和重复成功率**。不能以一案的已验证部件替另一案补证，也不以旧模型的数字复原替代实验分支的实机复原。
