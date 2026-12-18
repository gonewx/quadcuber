# 74左圆承的第二止面：原固定腿双孔（拒绝，非BOM）

不改已冻结左圆承，不借旧右侧根，不拆任一原74转轴。独立固定根是原来左侧DK-independent-9L-outer-bearing-leg--1-1（40490），真实X孔在(Y,Z)=(-96,16)/(-88,16)，原壁X[-36,-28]；加一块真实40490立柱的重合双孔X[-44,-36]。这成立的是孔向和位置，不是弹销压配成功、外撑强度或扭矩额定。外挑15100、32316、32524、3673及3705/42610取原生零件，反力链未闭。

- 隔离止面条件正证：42610止面轴到原末圆铰37.14364 mm，假定由外界刚性固定，−1.15°首样真正截获[0.1084,−30.002,42.4215]，比同版逃逸−1.60°早0.45°；0.05°角采样，不是公差。+侧直到+4°都未到同止面；+0.15°只是碰已有Z向3705，明确不计为相反方向的成功。此正片段不证明真实第二根可以承扭。
- **同版装入失败：** 原固定腿独立存在时，新柱侧向样点可达；保留原左圆承32316实体，沿−X装入还差11.4 mm就首次严交，正上装从路径起点就交。成组在HOME相撞，拆掉止头后仍撞。这不是新轮缘和旧轴的接触误判。独立反事实：即使去掉整条左圆承，只用原53随盘件，±45°的0.25°样点中也分别在−1.50°和+40.00°撞这根静柱；不把该对照写成另一版设备。
- 向−Y拿裸头在5.0 mm撞原下托11478；向+Y在8.2 mm撞新横梁。先移掉新增3705轴后，裸止头可在两种下托高度沿+Z或±X退24 mm（121样）；沿−Z仅移0.8 mm即撞原圆承上梁。不属于有轴向保持的整机快拆。和任何撤头路径独立的是旧下托+4 mm的81档名义异件样点无交。
- 原右外根在所有测试中完全不在场；本新件不能在旧根单失效后提供独立止，因为静柱与同版左真实支臂在HOME占同空间，且没有已闭合双向止和主动释放。即使可从某个方向拆裸头，也不能修正仍留在机内的柱。未用虚拟柔性、未装机、未通电、未发控制命令。

## 本地复跑
QC_FROZEN必须是实际Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34。w指历史工件共有父目录，九项明确输入，无新增外部网格或下载。

```sh
sh "$w/qc-independent-74-left-fixed-outer-stop/verify.sh" \
 "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
 "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
 "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
 "$w/qc-independent-57-four-way-D-guide/witness.json" \
 "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
 "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
 "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
 "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
 "$w/qc-independent-74-left-round-bearing/witness.json"
```
