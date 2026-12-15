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
