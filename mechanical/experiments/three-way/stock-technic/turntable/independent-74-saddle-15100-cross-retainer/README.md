# Z48短挡腿：两只15100的独立压梁（几何正片段，反向走失拒绝）

保持原74、4 mm下托、左圆承、Z48独立节点、原11件鞍夹及短32140旧腿止面。没有改零件、不加夹鼻、不接电、无实物。不要用此前32526长件或Z32共占旧孔作为这版的通过。

- **实际夹体**：两片32140、14720真H形横梁、32062头位与三只2780（7件）。外L压钩到原鞍夹32524横梁的背面；内L给两只15100的外鼻压面。8组原生真轴孔射线记录在案，其中一个32140端是十字孔配原32062，不假造圆孔。俯仰载荷和销脱出仍未证。
- **正向已量的几何**：短挡腿与旧固定40490的+Z 4.85 mm见证复用；旧腿反力沿−Z，本来正好拔15100。外座保持工作面时，两鼻各于−0.825 mm取得真按压面，独立外钩于−0.425 mm真压原鞍夹横梁背面。0.8+0.4=1.2 mm是名义几何闭合；−1.225 mm的同一复合步有两鼻压点+下游横梁压点，早于原8 mm名义搭接耗尽。不是把夹体假设完全刚性后宣称载荷已回：力共享、材料、抗弯与各轴保持仍未测。
- **装序及反向失败**：完整新增夹体从−Y的8.0 mm短程到位又退回各81样无异件碰。整U带夹体在不带自有下横/两下横销时的既有+Y装入121样也清。但没有独立防向下掉：真实件路径可沿−Y退8.05 mm（162样），此时压面已比两鼻低0.05 mm，后压钩也比原横梁低0.45 mm，整条压路消失。原底横在−8.50 mm首样才真挡，太晚；反向+Y只在0.10 mm碰原鼻/销，不是能挡−Y的独立保位。把15100单独向+Z推的另路见证含原功能副压配，不能作保持力证明。
- **不牺牲旧动作**：旧11478下托+4的81样异件清；新夹体至原74+左圆承+旧下托全行任意偏航Y向分离至少40 mm。未给上机许可，不把维护可抽离当工作态互锁。

## 重放
QC_FROZEN需要真实Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34。w为已有工件共有父目录，14输入，依赖只读或无新增下载。

```sh
sh "$w/qc-independent-74-saddle-15100-cross-retainer/verify.sh" \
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
 "$w/qc-independent-74-floor-portal-separate-node/witness.json" \
 "$w/qc-independent-74-floor-portal-split-saddle/witness.json" \
 "$w/qc-independent-74-floor-saddle-fixed-leg-keeper/witness.json" \
 "$w/qc-independent-74-floor-saddle-short-leg-keeper/witness.json"
```
