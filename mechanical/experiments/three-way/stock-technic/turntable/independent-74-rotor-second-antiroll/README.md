# 同74：一条薄桥接到第二原始真孔，局部止摆成立，仍不能保持

只继承先前真外置异轴接口。原随盘32525在X8/Z8处有第二个真Y空孔；使用原厂43093（实际Y−60…−44.2），将11478两真实十字孔连到X8/Z8与此前外根X40/Z8的3705。桥Y−52…−48，原杯、驱动数量、下托及机械其余部分均不变。试件未采购、未安装、不操作设备；不是新BOM、相位控制或整机复原。

- **有两处真几何。** 内销由+Y入，从121样中只见命名原孔的原厂弹性销配面，没见其它硬交；在两钥仍在的状态，桥从上161样无硬交。两端孔与真轴分别核实，没拿同轴外包盒截获当实装。若把桥保持在工作高度，外根绕圆X销两向首0.05°均有3705与桥真实键壁阻摆（负：[42.4,−52,7.9965]，正：[42.4,−52,8.0035]）。单论正向，拿走3705后只留6536本体，至+8°无真桥阻挡；所以不能让轴自由退出再说仍保双向。
- **原有4mm窗口没被占。** 桥对+Z11478全程有纯Y净隔4.0mm，内销对该下托纯Z隔17.2mm；桥/内销对原21固定件全角纯Y分离10/2mm。新增件名义水平半径不超过裸74既有44.329306mm。仅限现在的原件和姿态；无载、无公差、无全套设备空间验证。
- **不是防故障保持。** 外输出轴相对桥/6536仍可按两向Y移动40mm，没见严格硬挡；直接向两侧±X移动则0.05mm立即发生键面见证。两轴不动时，桥可上移+9mm、脱开独立内键，仍挂在外轴。上述故障态绕X −4°尚无硬挡，正向+2.75°先撞旧7L与邻X套。此撞不能用于止摆或放行；不声称振动一定能升9mm。
- **拆出是另一关。** 保持静态同一几何，先脱外轴后桥上提9、沿±X各40均可离开（离散121/181/201样，以证据文件各段为准）；不需要穿过原下托的4mm窗口。桥从工作位直接向−Y首0.2mm撞真承件；在已移桥的情况下，内销向上可抽，而向下首0.2mm碰原转子环。若两钥留在原位，带理想方时直接把整桥朝上拔，+12.2mm便撞方。维修数字动作不等于主动解锁或已允操作。

有条件的好处：第二处真实支点确能在桥被正向保住时阻正负摇摆。缺口仍是桥不爬升、外Y轴双向真实止退与实际低位压住目标套；不可用摩擦或拆卸路径补门。HOLD。

## 重放

仅复用冻结工作区和已有 Python/NumPy/SciPy。`QC_FROZEN` 是实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树；本包不分发网格，也不会访问设备。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-rotor-second-antiroll/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-independent-74-rotor-side-cross-root/witness.json" \
  "$w/qc-four-recovery/two-r3-recovery/native/parts/43093.dat" \
  "$w/qc-four-recovery/two-r3-recovery/native/p/confric4.dat" \
  "$w/qc-four-recovery/two-r3-recovery/native/p/axleend20.dat"
```
