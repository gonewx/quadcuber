# 强负例：杯角正确也不能把偏航算成 D 层（HOLD）

直接运行 [ffead0a 已发布首门合同](https://github.com/gonewx/quadcuber/tree/ffead0a764484d449eed4b536eb91ca47b781a4f/mechanical/experiments/three-way/stock-technic/acceptance-prelayer-contract)，对照它仓内冻结的完整报告：600 A/B 两个首门结构例确实都返回 `STRUCTURE_ONLY_SYNTHETIC`。再用同一对原始合法 54 格及 [6355660 路线](https://github.com/gonewx/quadcuber/blob/6355660c9ac522601f246b16bd1cc6e07ef62844/mechanical/experiments/three-way/stock-technic/acceptance-route-debug/REPLAY.md) 的首个 D 见证点做反事实。允许“启动前第二关的条件都已经齐、底杯读角也正确”**只作假设**；不编造传感帧、签名、实际载荷或任何实测记录，不运行实机或修改原观察器。

| 固定试例 | 原600待证明动作 | 强反例：整个魔方随杯转了同角 | 必拒 |
|---|---|---|---|
| A `U'` | 目标面换位后朝世界D；杯 −90°；内部格串若真转一层，会有 **17 个颜色索引**变化。 | 杯仍 −90°，U仍朝世界D，左右前后四个中心的空间方向换了，**内在格串0变**。 | `RIGID_WORLD_ORIENTATION_CHANGED_IN_LAYER` 和 `WRONG_INTRINSIC_LAYER_DELTA`。 |
| B `R2` | 目标面换位后朝世界D；杯 +180°；真转一层则 **18 个颜色索引**变化。 | 杯仍 +180°，R仍朝世界D，四个非轴中心换向，**内在格串0变**。 | 同上，180°末端指针也不区分两个动作。 |

17/18 是这两套乱方的颜色差异计数，不是被置换的物理面片数。用同一方体坐标先还原整体姿态，再比较内在54格；只把摄像图的世界面顺序拿来比，会把整方换面误计为转层。若缺少能判朝向或实际贴纸变化的独立数据，结论是未知/HOLD，不能默认是转层。[原600只读观测器](https://github.com/gonewx/quadcuber/blob/ffead0a764484d449eed4b536eb91ca47b781a4f/mechanical/experiments/three-way/stock-technic/turntable/physical-witness/turntable-physical-witness.cjs#L106-L114)也单独核面片变化，不以底杯角代替；本例还把整方中心朝向列为独立反证，并未修改或向它伪投真机数据。

**第二个独立拒绝：600→239。** A/B 分别改为给600正确的数学转层结果和不变的世界朝向，作为最有利对照；在原版校验器内只叫 `MATHEMATICALLY_CONSISTENT_ONLY`。保持来源冻结仍是600，另把请求验收的构型变成239，两例都返回 `MECHANICAL_EVIDENCE_BUILD_MISMATCH`。两个不同合法乱方、两份不同600轨迹或相同的“转台”标签，不能补 [239 自己的 A 联动、双侧开位、承载及 D 正/反行动](https://github.com/gonewx/quadcuber/blob/ffead0a764484d449eed4b536eb91ca47b781a4f/mechanical/experiments/three-way/stock-technic/native-viewer/orthogonal239-bound-preview/README.md#L3-L9)。真实验收须由独立证据绑定实装根、修订/BOM及运动链，不能只改字段名。本例的构型比较是纯数字规则，不是已给现有 v0/v1 增加运行功能。

## 复算

本目录只读同仓已发布首门与调试器固定依赖，Node 24 / Python 3，不联网、不改 v0/v1/执行器，四个反例仍 0 条实物命令、0 次实物面片提交。缺旧源或字节不匹配以 HOLD 退出，不以同名文件替换。

~~~sh
p=mechanical/experiments/three-way/stock-technic/acceptance-yaw-vs-D
node "$p/counterexamples.cjs" | cmp "$p/RESULT.json" -
node --test "$p/counterexamples.test.cjs"
~~~

可从任意路径传 `--repo /approved/checkout`（测试 `QC_YAW_REPO`）。
