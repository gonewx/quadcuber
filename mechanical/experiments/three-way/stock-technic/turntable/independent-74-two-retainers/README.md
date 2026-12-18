# 同74：外轴头肩与内桥压帽分别看，两个正锁仍没有闭合

只继承同74的原取力、真实外根及第二支点。外轴改用已在本地的原厂有肩24316做真几何试姿；内桥另找旧随盘32525的X8/Z−8真轴孔，用原厂43093和6632，**不互相当保险**。本叶不变原杯、驱动数量、设备或远端；原厂件试摆不作工作BOM。

## 外接口：有向上挡肩，不代表能沿孔完成装拆

- 原厂24316装姿刀口Y[−60.8,−37.0]；凸肩下置，旧6536定向不动，只将轴上推0.05mm时在[41.9313,−59.95,7.2]有真实肩面干涉，不需桥或内帽参与。轴最高Y−37低于理想56方D底Y−36；对原21固定件纯Y全角分离下界1.2mm，未给公差或力。
- **该装姿不准当可搭。** 所测原相从下直送，尚差22.0mm已见24316轴体擦入原6536真钥孔口壁 [37.7591,−59.7998,7.2003]；沿下拆反向到−14.4mm亦见同孔壁；从上头先入更撞。无桥及有桥时首异物相同，仅对当前刚体轴/孔及原相轨迹，不外推原厂实物的所有装法或猜弹性变形。接触名是配接件也不能删除名义硬干涉。无实体装法、没有可信的负向挡。

## 内接口：独立薄帽能接住桥，但自己没被正锁

- 另一个原厂43093固定在X8/Z−8真孔，6632薄帽在Y[−48,−44]，自身有两真十字孔。原桥强升首0.05mm时，薄帽接住桥 [6.6077,−48,4.6837]。帽常态距D底8mm；原下托的4mm窗口由纯Z分开16.8mm，不靠两个零间隙Y平面互穿。安装帽与自己根时没找到非预期干涉，只认计划的原厂销接而不推实物插接力。
- **真正的释放负例**：使帽单独升4.0mm可脱开3.8mm毛搭、尚有0.2mm余，且仍低于理想方。向−X移32mm可退出；反向＋X先撞外24316（首26.2mm），不是可用的阻力通路。帽按这条失位路径不在后，即便外轴头仍在，桥仍可升9mm，故“给外轴上肩”不等于“桥保险”。若帽不退只跟桥上爬，会在后段碰方，不许把撞方当保护。
- 试用同内根的另一只真实24316把头放到薄帽上方，本体Y[−67,−43.2]，由上入尚差6.8mm原轴就先撞转子原18938 [9.5999,−60.0736,−8.6524]；终位也真交。保持原杯，这条固定帽支承不成立，不再试同构垫高。

**仍HOLD。** 外头的向上局部反力、内帽的挡桥局部面是独立证据，却都没形成既可装又正向锁住的整件。不借紧配、相位、摩擦或撞方。下一根必须是随盘且不会自行滑脱的短横向实体捕获；设计出专用拆序前不触实物。

## 重放

只读现有已签输入、使用已有 Python/NumPy/SciPy。`QC_FROZEN` 指实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树。本包不带任何原厂网格。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-two-retainers/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-independent-74-rotor-side-cross-root/witness.json" \
  "$w/qc-four-recovery/two-r3-recovery/native/parts/43093.dat" \
  "$w/qc-four-recovery/two-r3-recovery/native/p/confric4.dat" \
  "$w/qc-four-recovery/two-r3-recovery/native/p/axleend20.dat" \
  "$w/qc-independent-74-rotor-second-antiroll/witness.json" \
  "$w/five-cad-next/6632.dat" \
  "$w/five-cad-next/24316.dat"
```
