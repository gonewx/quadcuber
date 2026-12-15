# 单臂＋转台，原厂 EV3 底座开窗

针对 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` 的冻结原生零件模型。本目录是独立增量，不替换原发布整机；不能用本结果装配运行整台机器。夹头、四杆下一代布局、端子线缆和反馈仍不放行。

## 电机底座
1. 转台 EV3 原轴从 `(40, -64, 0)` 降至 `(40, -80, 0)`，垂直轴保留 `x=40,z=0`；20T/60T 仍中心距 40 mm、齿轮仍位于原高度。3L 轴换 6L `3706`，不改变第二颗 EV3 或 Geekservo 位置。3L 和 6L 都是原厂件。
2. 用原生壳体已有 `(16,-80,16)`、`(16,-80,32)` 两孔承扭。各用 `2780` 悬接 5L `32316` 到左侧 11L `32525` 纵梁；纵梁再在 `z=0,48` 两处从 2L `43857` 定距块、3L `6558` 入原左底梁和两根原纵轨。固定搭接均为 8 mm 层距。电机支架先从开窗中布置，最后抬合 6L 轴和 20T；不从齿轮口硬压入。
3. 壳下两道左右错层相搭的跨桥复接原外侧纵轨；每道有两枚间隔 8 mm 的 `2780` 跨梁搭接销，内侧不横穿马达。新四个前脚与两个后延高底面的 CAD 标高都是 `y=-124` mm，避免下移跨桥成为平板上的单支点；实物找平、刹车扭矩、活动行程仍未测。
4. Geometry reference: native EV3 `99550c01` casing only, excluding the rotating red output disc `99617c01`. Its two forward holes are derived from the actual connector primitive `s/99550s01` within the case transforms, not from approximate screen coordinates. Rear-hole flat transverse-fastening candidates were physically filtered out at the native surface level, not chosen arbitrarily.

## 数字验收及边界
- 冻结版六处壳体交线全可复现。两根留用下环承梁与新壳名义间距 0.4 mm；穿壳横梁移动到壳下并补上外侧堆叠和承扭桥。新固定件对壳没有非配合的严格三角面交线；两条摩擦销在各自座孔内出现预期配合，不是形变/强度实测。底座新硬件对保留的固定硬件静态没有新的严格交线，但这不是原 205 件设计的全体重验。
- 相对**新壳**：冻结的四杆 / 夹头开合行程有解析导数包络的连续保守下界 5.730283 mm；旧杯、低位翻转齿盘及 20T 整圈相对壳的连续轴向下界 8.0 mm。这些数字**不是夹头对杯、方体或新四杆方案的间隙**。6L 轴在 HOME 无壳/输出孔严格交线，轴向搭接及齿隙仍需手检。
- 相对刚性的 `design refs` 与三角面对应的间隙不含受力挠度、原厂尺寸公差、地面不平、线束实际插头或人工插销可达性。检修抽出电机所需空间和 0.4 mm 处负公差尚未放行。
- 断电试装门：双销完全扣在原厂壳孔、两道桥都入原架；观察新壳与下齿环托架实际间隙、手摇轴不擦壳且新旧 20T/60T 齿面仍全宽搭接；先取下方体，检查四脚在平面不摇，再在不加电时分别正反向轻压托盘，确认外框没有转动、滑脱、碰撞。此步骤未执行，只放行单独电机架的数字候选。

## 复现
保留原提交的 LDraw 依赖块和各零件作者/许可。要求已有冻结 checkout、Python+NumPy、Node，不需联网：
```sh
export QC_FROZEN=/path/to/quadcuber-dd9887f
OPENBLAS_NUM_THREADS=1 python -B build_correction.py
OPENBLAS_NUM_THREADS=1 python -B verify_motion.py
OPENBLAS_NUM_THREADS=1 python -B test_correction.py
```
脚本生成整机候选坐标 `correction.json`、可导入原生局部 `motor-cradle-study.mpd`、97 件原厂接口显示 BOM，以及固定与运动证据。重建脚本不会写入冻结 checkout。
