# 单掌：464件外侧回位带座，当前仅数字几何评审

**禁止撤托柱、禁止加载/通电换手、零转层。** 这是436件平托双硬挡上的独立增量。模型只显示**真实带座和机械零件**，不把计算圆管渲染成已安装、变形或具备真实预紧的带。

- 固定3713与随动42610都在X=±96的同一旋转掌杯上。固定轮支架借两枚41677键接该杯的固定四连杆轴，不接固定手掌或EV3外壳。42610通过同一真实随动轴带动水平托鞋，而非在同一空间穿两轴。此前X±92一枚32123a碰随动轮缘， [保留严交反例](five-x-level-shoe-stock-band-rejected-rim-end.json)，只采用外移一片原厂半轴套后的结果。
- [.4低挡、0、+.25及+.8的整掌核对](five-x-level-shoe-stock-band-x96-gate.json)：每个完整模型464实体、124条明名原厂同轴配合、0未解释硬交。四个站位的理想85543圆管对非槽零件**0候选**；沿带长的采样点间已作守界，**没有覆盖连续整杯转动、更没有真实橡胶变形/侧跑**。
- [真实槽尺寸的假设带形](five-x-level-shoe-stock-band-x96-tube.json)用原厂自由中心线直径15mm与线径1.6mm，按原厂成形参考得到有效半径3.4/4.6mm。平台−.4/0/+.25相对自由长度分别 **+1.326/+0.764/+0.412mm**，代表若这些名义尺寸成真有向上回位的几何可能性；+.8则 **−0.361mm**，到上挡前可能会松。1N理想均匀带张力的虚功方向向上、数值约1.406N，不是实际带张力、左右分载、轴允许扭矩或防丢证明。上限是机械保护，不是有效回位工作点。
- [不挂带时在低挡的进退](five-x-level-shoe-stock-band-x96-approach.json)只评审新增件、对侧及固定掌的离散位置；中央托柱零移动。禁止理解为挂带前后可靠状态相同。预挂带会主动抬鞋，仍没有自动低位锁／解锁机构、装带手指/带通道实测、实际脱落与疲劳控制。
- [真实单帧](five-x-level-shoe-stock-band-x96-inspection.mpd)只显示+.25mm数字位的原生机械件；当前四个原托帽及立轴仍是原装配，方体若降到−.25照旧会硬碰，不得用这一回位模块绕开。负载测试与满幅X转动仍待完成。

## 单次无电台架如何区分取证和实际操作

1. 先保持四帽原接触、验两枚机械横锁，不接带、不驱动；查看原厂件是否能装且没有偏位。若不能保证原柱上位或鞋自己停在低挡，停止。
2. 只有完成装配自查后，才在托柱仍上位、两机械横锁都在的独立台架试**一次性手工挂带**。量每条带的自由长度、各高度上左右鞋和中央柱的实测反力、摩擦及返回是否重复。若中央柱变成架空、轮或带擦到旁件、松脱或任何胶件夹入方缝，停止并撤去带；不要加马达力来掩盖。
3. 此手动挂带只是取证计划，**不能进入解乱方动作循环**。下一门是实际工况下机械低位锁、锁后二步释放/升降、受力失效时的原柱回到支撑保护以及带跟杯的整幅扫掠。

## 原厂来源与复算

[LDraw 85543自由圈](https://library.ldraw.org/parts/12935)；[LDraw 85543成形参考：3713配42610](https://library.ldraw.org/parts/12934)。这些是原厂零件的社区CAD，不是原厂材料或尺寸公差数据。

按[平托436](five-x-level-shoe-two-stops-notes.md)在独立检出生成原厂缓存，从仓库根运行。以下大文件均为临时，不放进仓库：

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
T=$(mktemp -d)
node "$H/five-x-tolerant-a.cjs" "$PWD" > "$T/a2.json"
printf '{"parts":[]}\n' > "$T/empty.json"
for Y in -.4 0 .25 .8; do
  QC_LEVEL_RODS_OUTBOARD=1 node "$H/five-x-level-shoe-band-platform.cjs" "$PWD" "$Y" > "$T/coupon-$Y.json"
  node "$H/five-x-level-shoe-compact-band.cjs" "$PWD" "$T/empty.json" "$T/coupon-$Y.json" > "$T/new-$Y.json"
  python -B "$H/five-x-level-shoe-compact-assemble.py" "$T/a2.json" "$T/new-$Y.json" "$T/all-$Y.json" --two-stops
  python -B "$H/five-x-level-shoe-integrate-audit.py" "$T/all-$Y.json" --output "$T/contacts-$Y.json"
done
python -B "$H/five-x-level-shoe-compact-gate.py" "$T/contacts--.4.json" "$T/contacts-0.json" "$T/contacts-.25.json" "$T/contacts-.8.json" --output "$T/fits.json"
python -B "$H/five-x-level-shoe-stock-band-tube.py" "$T/all--.4.json" "$T/all-0.json" "$T/all-.25.json" "$T/all-.8.json" --output "$T/tube.json"
python -B "$H/five-x-heel-approach.py" "$T/all--.4.json" --angle=0 --output "$T/approach.json"
python -B "$H/five-x-level-shoe-compact-export.py" "$T/all-.25.json" --output "$T/inspection.mpd"
node --max-old-space-size=4096 "$H/five-x-heel-native-display-check.cjs" "$T/inspection.mpd" 463 "$PWD"
```
