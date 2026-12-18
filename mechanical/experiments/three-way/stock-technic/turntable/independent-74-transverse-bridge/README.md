# 同74：把桥改成Z向短键组，名义整组可进，单件横卸与真实预装未过

不再把24316上/下头移到旧孔；本叶把两6536的输出改变为Z向。用原转子保留的X输入与32525在X8/Z0的真Y输入，内外Z十字口分别在X16和X40；侧放原厂32449（两端十字）配两根32062短轴。只继承原74与旧取力／已退鞋作障碍，不改旧实验，未动实物。

- **终点与包络**：两真转接和两真短键名义无非配接严交；两Z键对相应真十字孔在正反0.25°首样有键壁证据，不是额定扭矩。对旧下托全4mm路径有纯Z净隔17.6mm；对旧21固定件全角纯Y隔2.0mm；裸转半径从44.329增到44.732mm（+0.403mm，仍小于已计的旧下托68.072）。间隙仅对这些名义原件。
- **横向卸桥拒证**：正常终点单独平移薄桥，−Z 2.2mm先碰两6536，+Z 2.6mm先撞旧+Z侧9L轴座。两侧直接把内短键送入在两端又各碰原9L。将这五件**假定已离体合好**，不带方、先放真Y输入销再整组沿Y入座，最后真X销入位；组几何对旧件入／退各161样无额外硬交，只有命名原厂圆销配接。带方从同位整组抬，+8.2mm首撞内6536的D底侧，不能当工作卸桥或故障制动。
- **不能把组能移动变成实际可预装**：两只当前32062在隔离的同一真6536孔，两侧轴向进件各有严格穿越，退件亦有原生样点。作为同孔剖面对照，真正较长的3705在同相两向入口样点无严交；作为实际内侧替代件却在终点同时撞两条旧9L和一枚原座销。优先把结果写成此短轴/孔的刚体证据不闭合，不猜真实弹性，也不能借长轴的局部入孔图放行。

没有新的正向保持或运行授权；没有借机接新的执行器或修改原杯。下一横卸拓扑须同时给出短键真实装序、低槽和独立退出路径；本试件不再继续在同孔调尺寸。

## 重放

从任意目录读取已签本地件。`QC_FROZEN` 是实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。32449从既有模型读，32062用已有签名原件，不联网、不分发源网格。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-transverse-bridge/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-turntable-D-OEM-bevel-axle-source/32062.dat"
```
