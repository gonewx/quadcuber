# 同74：独立左根改用原随盘40490，原有32054使此低绕拒绝

只试不同的真实转子根：原 `DK-cup-Z-retainer-return-9L`（40490）在X0/Z24的真Y空孔。用原厂2780在旧孔（不撤原销），一只原厂32140低绕到独立末孔、原厂24316上头肩试留左41677。旧X40外根三件是仅用于数值单失效比较，并非这条受力链。旧轴、旧杯、原4mm下托均未在本模型中拆除；无电机、无实物、无远端修改。

- **新根有真实部位，不是虚拟固定。** X0/Z24原40490与新增32140的真Y孔有原生透线。2780从+Y入121样只和预定40490本孔配接，没有非预期原件硬碰（不当作弹性插入力/拔出力）。拟右移隔离出来的以前外根轴X40/Z8距新人根43.081mm，两者不是同一个支点。本构造末孔为X−4/Z34.583；左41677的目标上压力面在没有旧外根三件时保持名义位，短套只试升0.05mm即可看到真接触(5.0788,−35.95,33.9834)。不等于这片是实际拦阻或承载额定。
- **不成立的实际安装链。** 32140从上尚差15.8mm已见原+Z `DK-cup-true-Z-stop-1`（32054）硬交(−1.0129,−36,33.5705)，终点也严格交。即使先不放入新2780，换从两侧放入，同一最终体积与原件仍未通过，样点分别列在JSON。上头版24316自己的终位也碰原40490与同32054；这些都是无关硬件障碍，不能当作自己的独立上止或外根失效后的备用保持。
- **分清下托窗口与轴力路。** 新增分立件的终位对旧下托自身纯Y0…4mm样程没发现严交，理想方27偏位也未见新D侵入，且旧21固定件最小Y几何隔离2mm。这不证明新的部件能装上，也不证明换顺序能躲过原旧件。将旧外根全部拿掉与保留作单故障计算，全部共同爬升首碰记录完全相同；顶肩未形成装好的形锁，不以被旧轴顶住作失效安全。

仅存一次不同原件与根的反证，不在同孔挪近似件。下一类需要绕过既有32054及原装方支撑的真实横向固定肩，既能从外装入、又在独立根下承担上下失效；无完整真装配仍HOLD。

## 重放

仅用现有本地真网格和Python/NumPy/SciPy。`QC_FROZEN` 是实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。此包不附网格且不联网、不操作设备。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-left-independent-root/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-independent-74-rotor-side-cross-root/witness.json" \
  "$w/qc-independent-74-split-stock-shoulder/witness.json" \
  "$w/five-cad-next/24316.dat"
```
