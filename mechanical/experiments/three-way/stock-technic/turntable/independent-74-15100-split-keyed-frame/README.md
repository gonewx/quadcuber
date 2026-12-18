# Z48旧腿15100：外侧分体十字键套框（拒绝，不是内肩方案）

原固定腿、原15100、原74、旧下托、同版左圆承、Z48、已冻短腿鞍夹和压架不动。此前反插32054内肩有真实压力面但需从内侧拆的拒证仍独立；本叶不装任何该分支零件。没有实际操作、采购、焊钻或远端写入。

- **不同原理：** 两原厂32449颊（X−48/−24）和两原厂32449横片（Z4/28）形成跨旧固定腿的分体矩形；四个真实十字孔角接原厂32062（不借旋转圆爪或单销摩擦）。预装外U本意从−X，单独内颊从−Z、两内键从+Y，均不要求从原内肩的+X向抽出件。新用科技薄片是原厂双十字孔件，不用禁全圆薄梁。十字键轴向保持也未证。
- **实际装卸先拒：** 内颊及内侧两键的各自指定通路可分开跑通，但外U沿−X进入：Z28横片离终点15 mm就撞原右鞍颊；名义末位仍硬交[-34.4959,−124.8,29.0338]。逆序撤内颊/内键后，外U在始位仍有同一硬交。原短挡腿Z工作区另有新Z28键在+1.65碰原14720；原动件不能因此移除。该处原静腿Z19.6和原鞍颊Z24.0之间只4.4 mm，实际未缺口的横片宽7.2 mm；只说明此直横片不能在同一Y带挤进，不说所有外侧拓扑都无解。
- **孤立压力面，不是装配或止退：** 假设夹框及双面分别处于名义姿态，外侧截15100向外的面在0.825 mm首样，内侧压原固定腿于0.425 mm首样。同向组合1.225 mm首个两面严格碰，早于旧8 mm搭接，但因整套真实装入不成立，不将此写进独立X防拔通过。
- 旧下托0..4的81样未见新交；新件到全部随转件任意偏航Y分离下界48 mm。此前Z有限工作行程不保，因此不说“整机可运行”。

## 本地重放
QC_FROZEN指向实际Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34。w为冻结资产共有父目录；17个已存输入，无需下载。两侧原肩对照只用已签数值，不借其几何。

```sh
sh "$w/qc-independent-74-15100-split-keyed-frame/verify.sh" \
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
 "$w/qc-independent-74-floor-saddle-short-leg-keeper/witness.json" \
 "$w/qc-independent-74-saddle-15100-cross-retainer/witness.json" \
 "$w/qc-independent-74-15100-old-leg-shear-stand/witness.json" \
 "$w/qc-independent-74-15100-inboard-shoulder-catcher/witness.json"
```
