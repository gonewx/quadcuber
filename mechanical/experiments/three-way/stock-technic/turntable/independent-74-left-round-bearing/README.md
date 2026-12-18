# 74件转台：同一独立左孔的原厂圆承支臂（拒绝）

保原版74真轴/零件及旧下托+4 mm路径，不借右外根、不借32054、不剪削件、不把弹性模拟当装入。八项只读输入，无新零件文件。本叶是数字否证，不是BOM、样机、上电或带方放行。

- 左32316的实际X空孔进未改15100，其实际Y圆眼(-32,-56,0)及三片厚梁32316/32523/32524都用原厂3673同轴圆销，孔距32/16/48 mm。坐标XZ依次(-32,0)、(-47.97982,27.72445)、(-35.8,38.1)、(12.2,38.1)，上下相邻厚片的圆眼轴真实重合。没有十字孔相位要求，也没有禁用全圆孔薄梁。
- 分开检：三片厚梁未插各自圆销时，各自从上装的121点均无严交；圆销进普通圆眼和15100进原孔 **有** 指定功能副网格交（终点也有）。这不是虚拟柔性：我们仍不能签整组刚性装入、实际压配、保持扭矩或拔出力。
- 名义若上梁被固定，原短套在+0.05 mm取得真的接触形面[5.424,−35.95,34.5]；旧下托+4整段81点未见新异件交；理想56方27同帧扰动样未见侵入。单侧局部保持仍没有第二个对抗圆铰摆动的独立约束。
- **独立拒绝**：即使把两只低臂和左外座全部视为绝对固定、旧右外根全失，在末端与下臂之间只有一个真实圆铰，向外偏−1.60°时，上梁对短套的有效X条带有+0.02148 mm实几何Z分离，短套抬+4无异件交。−2°时+0.30162 mm；反向+0.15°反会进原3705，坚决不把该碰撞当好止挡。保持低套时，从0到−1.60的异件扫不只离散：上梁Y随Yaw不变，其他留在该分层平面或更低，高出该面的轴件由全角Z半空间隔开。末端同名圆销不在这个异件扫保证中；其0°就存在原生压配形面交，不能据此说实际会自由摆、制造公差合格、能安装或能维护。结论是原厂几何缺第二个正向限制，不能用摩擦来补。

## 复核
需真实QC_FROZEN工作树固定dd9887f89cb694b91a218a5c93368be3f4a5aa34。下列路径都从共享历史工件父目录w取，从任意cwd运行verify；仅需已有Python numpy/scipy。

```sh
sh "$w/qc-independent-74-left-round-bearing/verify.sh" \
 "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
 "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
 "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
 "$w/qc-independent-57-four-way-D-guide/witness.json" \
 "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
 "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
 "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
 "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json"
```
