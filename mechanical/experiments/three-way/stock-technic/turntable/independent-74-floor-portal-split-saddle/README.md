# 74 Z48地脚：拆分鞍夹，早止X、却能沿Z走失（拒绝）

不用双浮环。保原74、左圆承、旧下托及Z48三角14原厂件，保两根原底销名义位置。不加第二止头、不改件、不做实物操作。这里只是刚性几何与拆装证据，不是材料变形、载荷或快拆认证。

- **真实夹层：** 11件原厂，五片厚32524（两侧夹颊、双上横梁、单独可拆下横梁）和六枚2780。两侧各有两点上回架，实际孔轴均为Z，12处圆孔扫见开芯和实体壁，不用薄圆梁。对向面为X−52.4/−35.6，在原X−52/−36两面之外各0.4 mm。固定鞍夹逐侧试，±0.45 mm首严交；鞍夹跟随外地脚一半位移时，0.80 mm名义贴合，0.825 mm两面均首严交，明显早于8 mm旧销搭接耗尽。没有虚拟固定架；此处只计算X面、未保证Z方位。
- **装拆先证：** 完整上半马鞍从+Y到位、无下梁时逆向可出；旧机、左圆承、Z48三角全在。下横独立从−Y入/退，先去自有两枚Z向连销。四路的各121样无异件碰，销进孔只见指定压配功能副，不从几何接触承诺实际能插、拔力或材料强度。下横装后，整体向+Y的实物首碰样是0.9 mm处旧/新底梁（另有固定腿）；向−Y 8.9 mm首碰旧/新底梁。不是开口一提即掉。
- **纵向独立拒绝：** 保存整个下横及所有六枚夹楔销时，−Z 4.5 mm首样碰原固定腿；+Z在到11.6 mm时夹颊和旧底横已经失去重叠，11.65 mm全组名义姿态无异件交，12.5 mm才撞外架柱/间隔件，晚于失持。数字负例只在轴向比较不计两枚已失效的原底压销：夹层先滑到+11.65 mm，然后与外架一起沿−X移8.05 mm，162样未见再接住；按刚体保留旧底横及左圆承，不是说实际振动实测会如此。本案硬面能早止纯X，但没有独立的正向Z保位。
- 新件Y向与保留随转件（旧下托全4 mm、左圆承、原74）任意偏航连续隔开至少24.4 mm；原下托+4的81样另清。Z走失路径有些包围盒相交，真实网格运动按离散样报告，不把样点当连续保证。无弹性/摩擦数，未上机。

## 复跑
QC_FROZEN应为真实Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34。w为共享历史工件根。11输入全已存在，不下载新几何。

```sh
sh "$w/qc-independent-74-floor-portal-split-saddle/verify.sh" \
 "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
 "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
 "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
 "$w/qc-independent-57-four-way-D-guide/witness.json" \
 "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
 "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
 "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
 "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
 "$w/qc-independent-74-left-round-bearing/witness.json" \
 "$w/qc-independent-74-floor-portal-triangle/witness.json" \
 "$w/qc-independent-74-floor-portal-separate-node/witness.json"
```
