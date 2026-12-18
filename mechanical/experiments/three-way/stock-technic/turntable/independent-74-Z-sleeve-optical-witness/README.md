# 独立74：回程鞋撤开后，直接看一只原厂+Z短套（无传感器，HOLD）

复用同74（53转件、21固定件）、原厂下托和外退鞋Z54的签名结构，不增加零件或设备。回程鞋确已按模型退+Z40mm、下托低位、转盘处于名义真零且静止是检查前提，非本叶证据。沿+Z外侧斜看既有32123a，不用鞋的位置推套的位置。未接相机、未验实物，不给动作指令或转盘许可。

- **名义两个极端可分辨。** 视点 `(24,−34,120)`mm，相对高位撤鞋的真实远端十字孔 `(8,−30,110)` 为 `(+16,−4,+10)`mm；视点不是要在该孔装设备。在投影面 Z36，X在6.8–9.2，分别用低带 Y−39.65…−39.25、高带 Y−32.75…−32.35、原32523承座参照带 Y−49…−48，各15条离散射线。真实套低时低带15/15首先命中32123a且高带只命中3705；真实套高时交换。真实承座在两案都15/15，且鞋退在高或低Y两种模型下不改变区分。这个相对参照跟杯转动，不能校准底架零位。真实几何两极端套Y是[−40,−36]与[−36,−32]；数字重投同一个可见端面点得到约3.98mm投影差，非图像像素、仪器精度或测量数据。
- **即使鞋退也不一定看得见。** 正对+Z `(8,−34,120)` 且鞋处低位，三带45/45都先撞鞋；鞋处高位时参照带只见下托，也不能用同一观测口径。这不是「套回底」。固定斜视下，理想方 X/Z ±0.50mm、偏航±1°的27组合对每个极端均不遮住对应窗口；方体最大Z28.984403mm，小于真正首先命中的套/轴面。假设视点独立三轴各−1/0/+1mm，54个样中18个失去识别；不是可接受安装公差。
- **极端图样不能证明到硬止。** 套未落最后0.25mm（仍+0.25）时仍显示低位图样；套未升最后0.25mm（仅+3.75）仍显示高位图样。+0.50…+3.50mm的0.25mm离散中间样和目标套缺失均为未知。转盘及方一起虚拟偏+0.5°时两极端就都无法识别，偏−5°时此窗却仍显示正确的高低样：不仅不通用，也不能反推零角或转盘停稳。不能从看不见反推到位。无实物标定、清晰度/遮挡/颜色/重复性、公差、真实止面接触或其余五套的证据；本叶仅解除「只看鞋」的两个名义极端误判，不是运行互锁，仍HOLD。

## 最小本地重放

只读现有输入和 Python/NumPy/SciPy，不下载或转发原厂网格。`QC_FROZEN` 指真实Git工作树 `dd9887f89cb694b91a218a5c93368be3f4a5aa34`。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-Z-sleeve-optical-witness/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json"
```
