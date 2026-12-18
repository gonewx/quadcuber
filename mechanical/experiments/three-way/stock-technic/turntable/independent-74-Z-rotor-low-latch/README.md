# 独立74：随盘短摆挡的局部作用成立，原孔3L销零搭接（拒）

从原74真32523/32525相连的 X8/Z40 孔对试一个短薄原厂6632（两端十字孔、中心真圆孔），不移原基座。`6632` 围绕假定被支好的同轴Y中心 `(8,−34,40)` 只用于算隔离阻手；原Z40已有2780，`6558`是只在数字版提出的替代验证，非多插一根、非已装/BOM，也未购买。不借旧外固定鞋、电机或光学作为锁。

- **单件局部挡法**：35–90°、0.25°采样；46.25–64.00°间72样能在现套低位接触平面上挡单套向上0.05mm，且无额外原件严交。这是面向低位保持，不是仅作防脱轴。55.25°见套接触 [6.9233,−36,35.3859]；已低时从90到55.25的161样没有非预期严交，最内Z31.8975mm。90°不挡该套上升4mm；若套未先回低，从90向关时首撞63.9375°，不能靠相位硬顶。扫样不是连续受载或生产公差。
- **真正随盘时的外部边界，仅为一条条件**：物体同随盘转时保留上述局部相对外形；对原74 **21个原固定件**，孤立摆挡纯Y隔离26mm、试销纯Y隔离2mm（与旋角无关）。若摆挡改挂在不随盘的静架，则即便拨到90°，理想方/同Y区间的D扫首撞仍为−21.9°/+37.9°；关位55.25°为−24.9°/+29.4°。这些是0.1°离散真形见证，不是相位许可。开位避套不等于退净整方。
- **整机构型拒证**：三孔在真Y轴（各3芯线开口及7侧壁）。原2780若保留，再插6558会撞原销。用6558替换并保持原两层真承孔，正反装的轴都只覆盖Y[−60,−36]，摆挡圆眼Y[−36,−32]，恰贴边、**实际长度搭接0mm**。原最低承面到摆挡上面总包络28mm，对比24mm销（不是任何候选必须28mm的实测装配标准）。换向不增加有效伸出。并且保留已证下托时，试销的理想终点已与11478严交 [9.9236,−43.2,38.642]；按两向入件抽样也分别先遇11478。与已命名接收孔的原厂销刚体压配不作为弹性装配结论。未证新件锚到转子、转轴下部抗拔、开闭硬限位、失电默认或A接头；整机仍HOLD、不推荐安装。

## 只读重放

`QC_FROZEN` 用实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。复用现存本地原厂真件，两件原始网格不随包发布。只需现有 Python/NumPy/SciPy，不下载、不碰设备。十个参数：

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-Z-rotor-low-latch/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/five-cad-next/6632.dat" \
  "$w/qc-turntable-D-90-bench-native-source/6558.dat"
```
