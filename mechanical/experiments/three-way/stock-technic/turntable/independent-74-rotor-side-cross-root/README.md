# 独立74：真动根外置异轴接头，能搭住但仍不能承为刚性挡座

只从现有转子 `DK-rotor-true-X-axis-sill-1` 的原厂32316真X孔出发，不拆改原杯、其他销或+Z原取力件。试三件原厂6558、6536、3705，全部几何候选。参照的旧11478下托与已退出外鞋只作障碍，未合入工作锁、马达或传感器。不采购或操作实物。

- **真孔和实体搭接**：两个同X的圆孔在Y−56/Z0，分别真X20–28和X36–44；各有3芯线、7径向壁线。真6558覆盖X20–44，两端各8mm毛搭，中间是8mm空隔，不把它算成实体支撑。外置6536的异向十字口在X40/Z8，真3705用已审原轴朝向，轴长Y[−60,−28]，孔内8mm、孔口上24mm。独立扰动轴角时有两符号的真键壁；轴拔出再扰角变无接触。不是实物承扭或防拔。
- **真实入件序列（数字离散）**：6536沿+X外向入121样；6558随后沿+X入121样，除两个原厂计划孔的刚体接触外无异物严格相交。不把刚体压配外廓当成实物弹性卡合证明。3705从+Y入161样，未见非预期硬交；正向退出后，销可按逆序退出。真轴还能从两端各40mm拔出（各201样，现有该零位），因此没有积极止退。维修退出清楚，但不能把它当运行释放。
- **保持旧4mm取力通道**：同转子的三个新刚体与原下托全4mm路径有纯X分离8.4mm。它们与旧21固定件全角有纯Y分离2.0mm，不带未来联杆/马达总成。三件水平回转上界44.329306mm，与裸74同上界，既未扩大裸杯扫，也小于已存在下托的68.071727mm。实际负载/偏差无资料；不能借这点保证比它更高或更外的未来件。
- **最短失败**：新6536与实际Y轴围绕单枚圆X销在正反各10°、每向41样未遇实体反摆挡；在Y输出上施竖向力时约有8mm力臂绕X销，不能借摩擦把接头称刚性。轴自己的正反拔出反例与整个接头转动是两关。新根并未把机械挡片固定到动盘，不等于锁短套低位、放行B或允许触实物。

下一门需要真实第二异向支点，且用原厂两端实体挡闭Y轴；不要再穿+Z下托走廊、借地面或把一个方向的硬撞当止退。

## 重放

`QC_FROZEN` 用实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。只用原工作区素材和现有 Python/NumPy/SciPy；本包不另传网格，不联网。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-rotor-side-cross-root/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json"
```
