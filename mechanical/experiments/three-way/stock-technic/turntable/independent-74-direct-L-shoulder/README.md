# 同74：32526原厂单件随盘绕角肩，止面有而装入拒绝

只从同74已签外轴X40/Z8出发，试一个原厂32526厚L型梁。长腿过外角、短腿回+Z短套上方；只有此一个布局，不引横桥、闭槽、试帽或额外执行器。轴向与角度只作数字规定，不是真机动作。

- **真实局部止面**：绕外角的肘孔(29.0554,−32,38.0702)，末孔(14.0203,−32,32.5978)；圆孔按真原生探线。若外臂已被独立留在该姿，低套上行首0.05mm，肩面在(11.3808,−35.95,30.8976)真挡套。原下托全4mm采样无干涉；本体Y[-36,−28]，对旧21定件纯Y全角分离26mm。这里仍没有锁臂、锁轴或保夹。
- **实体硬拒不靠口径**：从上装，余7mm先碰真外轴的孔口区；终位也穿入原+X旧轴(33.5484,−33.4726,15.2)，单独删除外轴的对照仍首见原+X旧轴。再把这块假想肩往负方向转0.30°，又遇原+Z轴。不能把碰旧轴当向上防爬。模型理想方居中这项可清，但X、Z均偏+0.5mm且偏航+1°时，肩在D层实际侵入(28.93315226,−28.83572121,27.88021843)。该一组偏位的模型不是实际方的合格公差。
- **边界**：不再换同件相位。名义真圆孔即使对着真外轴，也不凭孔向、拉不动或撞方认定正向保持。先前外轴本身可沿轴退，是独立失效路径；不能把共同轴/头/回程鞋互相当保险。试姿不是有效初态，禁止拿撞件后的位形说已验证可拆或可持方。

## 改看最小释放门（不是控制命令）

1. **低位用途先锁住。** 需真实机械形状在动力全失、外轴或回程鞋退出后仍保持短套低位，并另有独立件保持方。既有肩罩、视觉“低样”和偏+0.05即侵入的反例不能当实际允许余量。目标层旋转属另一组持方相位，不能与必须套低的装卸/整方混用。
2. **撤一件前先有实体接承。** 独立见证盘静止及保持源已接，再沿真实可退出路径撤挡；撤次序错误时须能拒动，不把方体、邻层或旧轴当意外制动。未证失电制动、真实扭矩和回差，不给任何上机或上电动作为结论。

## 重放

只复用现存真件与已签输入，使用已有Python/NumPy/SciPy、不联网或分发原件。`QC_FROZEN` 必须是实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-direct-L-shoulder/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-independent-74-rotor-side-cross-root/witness.json"
```
