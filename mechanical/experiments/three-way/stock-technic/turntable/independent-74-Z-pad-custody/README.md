# 同74：+Z 真承座是向下止面，不锁低位也不防向上脱轴

只审一个原厂支点：`Z-upper-stop-pad/1`（32523）。同一独立74，另对照已归档11478下托停低、Z54外鞋处高位并撤+Z40mm的数字状态。本叶没有新增件、机械锁、动力、传感、实物动作或运行许可；不借61、600或别的持方版。

- **真同轴且能受压，但不是第二道捕获。** 32523、32123a、3705共Y轴，轴心X8/Z32；32523的原圆孔与套的原十字孔三条芯线都无遮挡，径向控制射线见真孔壁和不同截面。座Y=[−52,−44]、套低位Y=[−40,−36]、真轴Y=[−64,−32]。裸74套从低位下行，名义与32523差4mm，首个0.05mm离散严交在下行4.05mm [7.0815,−44.05,28.9826]；仅删该座后，下降6mm尚无挡。下托保留低位时由11478填4mm，数字压面链 `32123a→11478→32523→真32525`，各段0.05mm强制负偏见证。两枚原2780仍在真位；不称实物承载或抗拔。
- **两个动件都退出仍不证明持位。** 原74以及鞋退40/下托低各跑+Y0…12mm、每条241样，无上向硬挡。+8mm套底通过真轴顶部，+12mm已离轴4mm。这个无方运动反例不意味它会自行上浮，只说明在可能受扰、卡在高位或回程失败时未有形状约束可保证“已经在低位”。下托能留作低态承压，不能承担拉回；鞋已撤，不能贡献轴锁。即使日后补上防脱落上帽，也不自动阻止套离开低位。
- **最短单套故障反例。** 同版、理想56方仅+Z偏0.50mm，在套低、鞋外退后直落121样未发现严交。保持方位只让目标一只套上移，首0.05mm样的真面进入D层 [8.25144547,−35.975,28.45]；居中和纯−Z0.50mm对照到+4mm无此样点。若套先卡高+4mm，同一只方下降到离座3.8mm已碰套。两项均是严格数字见证，不是实方公差、停机余量或假定实际故障路径。

验收仍HOLD：需分别证明低位正向机械保持和轴端不丢，然后才可能把“机构已撤开”用于动作门；光学只能诊断、不能补这一项。未证明A/B实际接口、其他五套或上两层抓持。

## 重放

`QC_FROZEN` 指真实 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。仅复用现有签过的本地真件与 Python/NumPy/SciPy，不下载、不复制网格、本叶无MPD。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-Z-pad-custody/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json"
```
