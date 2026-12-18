# 74 Z48单件撑的X防拔：反插原厂有肩针＋外爪（局部正片段，外侧维护拒绝）

保旧74、Z48、旧腿、小撑15100、原4 mm下托、原短挡腿和C压架。只试两件原厂：反插32054与外32140。未钻、未切、未动硬件、不接电，无第二止头。静态与装拆几何不等于带载/强度。

- **真原架有肩：** 使用原旧底横Z8真X孔 (Y,Z)=(-136,8)，原壁X[-44,-36]。反置32054的实际内环处于X[-36,-28]，外杆进入32140原厂圆孔X[-52,-44]。只裁出原生内环的600三角（不含普通卡销杆的压力对），沿−X外拔0.025 mm即与原底横实壁严交[-36,−134.3949,4.8259]。同径向抽样原底横物料面确在X[-44,-36]；这是压力肩，不是把普通圆销紧配当止拔。
- **真实截获片段：** 32140第二孔后的实体边从外侧靠住原15100。假定32140先固定，15100沿−X的首网格截获0.45 mm，早于8.05失持；未穿改原15100。终点对原架无异件严交。整鞍夹在Z−4.4…+4.8的185样及原下托0..4的81样对本试件均无严交；新件vs所有随转件任意偏航按Y带至少56.4 mm。
- **所需外侧维修不成立。** 外爪可沿−X装退24 mm（各121点清），但前提是先从+X内侧插/拔新增32054；内侧数字轨迹只见自身原厂压配功能副。若沿原默认外侧−X拔，正是上述内肩立即阻住；从外侧装，只有真实内肩部分在还差15.8 mm时已撞旧底横。不是外侧可逆仍可挡的独立解。其他复杂路径/真实容差没核。
- **不能连称抗拔：** 32140外爪与32054外端仍只有圆孔卡扣，名义同副网格交不足以测出外爪的保持力、滑脱或受偏扭，不能拿内肩为外端背书。未键的爪在纯绕X试样负向9°先碰原压架14720、正向6.5°先碰可拆底横。这是外物硬交，不能计合格角锁；抽到−90°的孤立姿态虽不挡15100，也没宣称纯旋转可到。无客观受力或上电许可。

## 复跑
QC_FROZEN为实际Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34。w为所有历史工件的共有父目录，16输入，无新增网格或网络。

```sh
sh "$w/qc-independent-74-15100-inboard-shoulder-catcher/verify.sh" \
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
 "$w/qc-independent-74-15100-old-leg-shear-stand/witness.json"
```
