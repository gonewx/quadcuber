# 74：独立左外根＋两层错位短桥（拒绝，不是装机候选）

原74的53随盘＋21固定真件全保留，不抬拔原轴、不占被32054卡掉的中央左竖孔；不继承刮方的上片、右下绕或可移动旧右外根。这里的新几何不是BOM、没有实物、没有供电、没有夹住魔方的授权。

- 左原32316圆孔轴 (Y,Z)=(-56,0)，与外侧6536的X孔同轴。四条原生抽测射线给原孔壁X[-27.2,-20.8]、新孔壁X[-43.2,-36.8]；确有空孔而非纯投影。长6558两个穿孔样在距终点7 mm与各自指定圆孔网格有交；只记录原生面，不将弹销的可压配性判为通过或用这条定机械失败。左新3705沿Y进6536，指定静物样点无严格三角交；止拔与抗摇均未证。
- 24 mm原厂32449在Y−50，由轴(X,Z)=(-40,8)抵达外肘(-41.97869406,31.91829362)；8 mm原厂41677在Y−46连到(-35.8,37)。11478上桥在Y−38至左浅止片的(-3.8,37)外孔，保旧下托的+4 mm走廊。
- **拒绝：** 第一个真刚性关卡已经在左新钥轴。32449从+Y过来，121点中还剩23.8 mm即严交已就位的3705，终点也有严格交。更独立的最终态反证：中间两片的原厂十字孔相位差34.70665409°（模90）。分别按每片的精确相位放同一3705，只各自匹配，立即在对片取得真正三角穿越；0.25°×361个共轴相位没有一个同时通过。即使预装或改入向，也不能到这个最终姿态。
- 连续必要界不是采样外推：用真实 axlehol4 中段截面及原厂3705截面；若任一孔偏角绝对值在[10°,45°]（模90），3705截面内的有符号探针(2.25,±0.7)转后两个坐标绝对值至少1.096/1.080 mm，同时处于原外廓3.6 mm内；原孔在这一径向仅十字开窗，两坐标不可能均超过1 mm。各孔要求偏相严格不到10°，两必要窗尚相隔14.706654°。这是原生刚体必要界，不是制造公差，不声称对未改库存一般无解。用自由圆销替代会失去锁角，不算这条通过。
- **分开的正片段：** 假定孤立上桥和止片分别不带连接轴，低位时从−X到位再逆向退，121点/每程无严交；不是整组件装拆。老11478下托0..4共81样相对试件无额外严交。假定浅止片外部固定，旧右外根全缺时+Z原短套上行0.05 mm首次真截面点约[4.7638,−35.95,33.5121]，但这不是实际保护。计划上部两件在名义末态±0.5 mm X/Z与±1°小偏航下，+Z包络下界约4.416 mm，只排该局部与理想方。没有全转、连续卸料、载荷或安全释放验证。

## 本地复跑（只读九输入，无新资产）
从任意当前目录，需实际Git工作树 QC_FROZEN 在固定 dd9887f89cb694b91a218a5c93368be3f4a5aa34；w是已存历史工件的共有父目录。Python3 + 现有 numpy/scipy。所有源路径显式传入。

```sh
sh "$w/qc-independent-74-left-diagonal-pocket/verify.sh" \
 "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
 "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
 "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
 "$w/qc-independent-57-four-way-D-guide/witness.json" \
 "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
 "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
 "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
 "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
 "$w/qc-independent-74-split-stock-shoulder/witness.json"
```
