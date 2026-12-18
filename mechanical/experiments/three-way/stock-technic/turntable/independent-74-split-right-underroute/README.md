# 同74：右分体肩的真实低绕候选，仍无安装与防上爬闭环

仅组右侧真实原厂件，左侧不镜像、不装。保留原74、旧4mm下托及已证X40/Z8外轴。以低绕的32526（原厂厚L）从真实外端圆孔到X16/Z34.533的真实内圆孔；尝试原厂24316由下带肩，上面试一只相对上一步候选旋转过的41677。两处圆孔、上十字孔全部用原生网格核；没有虚构中间硬件、没有借外鞋或光学作为低位证明。不改现有杯或设备、不改远端。

- **几何上绕开D并看见真实受压。** 低梁Y[-52,-44]，选短腿先向外，在低平面越过原件；上41677为Y[-36,-32]，在理想56方同帧X/Z±0.50mm、偏航±1°的27个模型样本都不侵入，沿Z最小投影余量1.979mm。旧下托全4mm样程无此三件干涉。固定右肩的隔离样让原+Z套首升0.05mm，在[7.2347,−35.95,35.4478]命中真肩。此接触不是已安装后的额定反力，更不能用作实物公差。
- **三处装路必须分开。** 原外3705仍可先真装。若保持它，低梁由上尚差23.0mm时先见外轴/圆口刚体严交；只删外轴的数字对照全段无其它硬交。末孔的24316从下尚差21.4mm见低梁圆孔口严交；上41677随后由上进，在尚差6.0mm时与24316真键口也有严交；换侧进仍需穿头轴。它们都是本姿的真实分面交点；尤其圆口界面接近轴轮廓，不把刚体分面或插接弹性推作制造硬禁，也不能从投影搭接推为已装。未完成这组的实际装入/退出窗口。
- **独立掉线门仍开着。** 把外3705随低臂、上肩和内轴共同沿+Y移动（只做数字反证），原固定/随盘其余件在0…16mm各161样没有硬挡。外轴本身旧位置仍可拔；原根不因此变成正锁。即使暂认内轴头部相对低梁有作用，上41677在比内轴顶端高0.05mm的脱开终点（相对工作位+7.05mm）也无其它硬拦。这不承诺腿与孔从名义位至脱开点每一中间状态都可无碰移动；只说明没有可识别的独立顶部扣。不能用组件卡到方或孔壁摩擦代替保持。

无需再在这个右侧薄片上镜像推定通过。待原厂外根独立止爬、右片独立正向端扣和真实装序先成立，且再做左右/单故障后才允许谈接管。实机、控制、方托管、电机动作全未证；HOLD。

## 本地重放

只借现有已签资料及已有Python/NumPy/SciPy。`QC_FROZEN` 是实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。无网格转发、无联网、无设备控制。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-split-right-underroute/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-independent-74-rotor-side-cross-root/witness.json" \
  "$w/qc-independent-74-split-stock-shoulder/witness.json" \
  "$w/five-cad-next/24316.dat"
```
