# 74不同固定根：原底横双孔＋外置三角小架（拒绝）

保留原74件与已冻左圆承、原11478下托，不改变被拒立柱的尺寸，不装第二止面，不操作实机。本叶只验静态固定根和维修装拆；未声称任何带载、快拆或自动保护。

- 原左底横DK-outer-floor-two-ties--1（40490）不同于前案左竖立柱。真实X圆孔在(Y,Z)=(-136,24)/(-136,32)，两根2780拟跨原底横与外延。外侧双32278柱在X−56、Z56/72，顶横在X−64。32524斜梁用两实际圆孔跨40 mm，YZ三顶点(-136,32)、(-136,56)、(-104,56)，是24/32/40真三角；16处孔轴与包络壁射线分别列出，不能以此签反扭刚度、同孔轴销装配或止拔。
- 14个新增原厂件是CAD试件，不是BOM。在两根底接销均未装的前提下，预装架沿−X 32 mm进退，各161点不见异件严格交；沿X的连续包络只有原底横与外延及三角销两对恰好相触、无正间隙。按每个原旋转件真实径向上界和Y段计算，含原74＋左圆承＋下托0..4所有高度，14件逐对在任意偏航存在正分离，最小5.75076292 mm（前侧32278柱对原11478）。这只是刚体模型几何值，不覆盖方体、负载或制造公差；原下托直线4另有81个异件清的样点。
- **实体否证：** 原底横Z32的真实2780轴占X[-52,-36]，下三角6558轴占X[-68,-44]，同轴重叠8 mm。完成位两只不同销有真正本体穿越[-46.9935,-134.1631,33.4877]，不是正常压配边缘。分别由任一先装都不能同在终态；外侧若先预装三角，Z32根销还没到孔就撞18654、32524与6558。Z24根销仅见指定圆孔压配网格，不拿其几何当安装/拔出实测。
- 所以可接近和无遮挡不是可装闭环：不能用少一根底销或少三角那根销的架当通过。不加第二挡面，不允A，不套用前案±角度。顶部已核孔到前案隔离挡面轴还隔64.9923 mm；没有证实后续力臂、另一根正回架或故障止。

## 本地复现
把 QC_FROZEN 指向实际Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34，w为历史工件共有父目录。脚本不取新资产、不改旧输入；需要现有Python、numpy、scipy。

```sh
sh "$w/qc-independent-74-floor-portal-triangle/verify.sh" \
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
