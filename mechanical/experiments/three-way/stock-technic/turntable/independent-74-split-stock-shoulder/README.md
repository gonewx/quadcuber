# 同74：两片原厂41677能绕过原轴并局部挡低套，但没有实体锚和防脱

只复用此前已证的外侧真端口和同一74、同一原+Z半套及下托。两片短薄41677在+Z套外缘各覆盖一个上方受压区，不穿原3705、不复用L肩、外鞋或光学作保持。以下是可复跑的无载刚体几何；从已证外根通到这两片的结构仍缺，不能把两个试姿算成已搭好的夹环或硬件BOM。

- **两片确可分别装入并正向挡低套。** 放在同一Y为−36…−32、轴心两侧，中缝名义0.4mm。每片从自己外侧沿±X进24mm，留原3705和另一片原位各121样无严交；相反撤该件也清。假定各片自己有真固定根，单独试任一片，上推原+Z套首0.05mm即可见真实止面：左(4.7638,−35.95,33.5121)、右(8.5638,−35.95,35.4879)。不把单侧孤立按压当负载或失电冗余。如果方已经偏，真实停稳与下层反力仍需另证。
- **4mm通道原样保留。** 下托全4mm路径没有撞这两片。这里不意味着套能穿过闭合肩完成4mm上升。理想56方X/Z分别±0.50mm、偏航±1°窗口，两片均位于Z≥33.4，沿Z连续分离下界4.4156mm（27组相对姿态均清）。若真随盘，上述两片本体半径45.5487mm，对旧21定件全角纯Y分离26mm。未知真实架、导轨、驱动和公差。
- **退出是有条件的。** 套已经在低位时可按各自的±X真实路线独立退开；套若卡在+4高，两件在关位已与它严交，低位的退出路径不能代替解扣。反过来两片可分别上移避开原件；若两片都在Y上移4mm，原套向上4mm无挡。整体−0.50…+0.50mm的模型Z偏在采样范围仍见双止，+1mm两处不再接触；两片各朝中缝0.20mm仍仅边界、各0.25mm见首个所测交叠。只是离散假偏，不是实物装配允许或夹持力。
- **实体外根未闭合。** 已证外轴X40/Z8与四个41677真十字端孔分别相隔约35.34–52.53mm；验证同Y直连中心线均进入理想D内，连一根直牵梁都不能省去绕行。没有把一个共用轴当成两片的防拔，没有实际连接或抗向上、抗退出力路。先各自用真实架根及硬止保住这两片并证明留有撤出，才可讨论机械先承方/再撤，不凭空引用原外鞋释放。

整个机构仍HOLD，未操作实物、未改旧模型或远程。

## 本地重放

只复用既有签名网格及Python/NumPy/SciPy。`QC_FROZEN` 是实际的 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树；41677从已有模型读，本包不附原始网格。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-split-stock-shoulder/verify.sh" \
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
