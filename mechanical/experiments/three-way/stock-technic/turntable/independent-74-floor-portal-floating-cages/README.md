# 74 Z48地脚：双原厂64179竖环，轴向防拔拒绝

只检查一条无需摩擦的机制：两块未改64179各自立置，Z24/Z32两站以闭口左右硬面夹住原底横与外延。保Z48异节点的14件装姿、原74与左圆承；无第二止头，未接触实机，不改Z32共孔负对照。这里不是BOM或试装许可。

- **两站、两符号面都真存在。** 把64179真三角裁到原两梁共同Y[-139.6,−132.4]高度，内壁X严格界−56、−32，梁宽合计16、环开口24。单环临时在几何上固定时，外置梁−X和原固定梁相对+X各到4.00 mm才贴面，±4.05 mm是两站各自第一个严格交样点。这证明环的两个功能侧面，不证明环自然固定。
- **独立无摩擦拒绝。** 假定两旧销不提供正锁（只在数字负对照中不计两旧销），外梁与整个外门架可沿−X移8.00 mm，同时双环各随移4.00 mm。两梁在共同Y带的X边界正好耗完两侧总8 mm窗口；此时若旧销跟随任一侧，另一侧的原8 mm名义搭接已为零。到8.05 mm，现成真网格才在两环的内、外侧各严交。不是声称浮着的原销一定已掉，也不是制造公差或冲击余量；结论是这组原厂笼没有早于搭接耗尽的正止退储备。
- **装序另拒。** 两站在原Z48地脚、下托和左圆承都保留时，各六个轴向直进每程121样均有硬异件：−Z先碰原固定腿/脚销，+Z在异节点附近碰斜撑、间隔件或柱，±X/±Y也受原梁/销占位。不是穷尽所有复杂曲线；不得将无严交的末态当成装法。即使能预装，仍留8 mm零储备的上述拒绝。
- 两环全角扫与原74＋左圆承＋下托0..4的原件在Y上隔开40 mm；原下托的+4全行另跑81样无交。原Z48静架已核5.75076 mm另保，不迁移到新的接触安全口径。

## 复跑
实际QC_FROZEN工作树固定dd9887f89cb694b91a218a5c93368be3f4a5aa34。w是已有工件共有目录，11项输入，无新模型下载。

```sh
sh "$w/qc-independent-74-floor-portal-floating-cages/verify.sh" \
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
