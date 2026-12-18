# 74 Z48旧静腿：单原厂15100眼冠下撑（几何正片段、仍HOLD）

原74、左圆承、旧下托、同版Z48/短挡腿/两15100压架全部保留。未改变4 mm，未加夹鼻，不动实物、动力或远端。不是额定件或实机安装许可。

- **明确旧孔与力接触**：原左固定40490腿，真X孔中心线(Y,Z)=(-128,16)，孔壁X[-36,-28]。一件原厂15100放X−40，原厂入针朝+X、眼孔向Z，让眼冠上沿Y−124.4位于原14720压架腹底Y−124.0下0.4 mm。−Y在0.425 mm首细测严交，真点[-39.9707,−124.4058,16.8058]；全压架0.05 mm档首样−0.45，先于原无撑失持8.05。+Y走0.05撞原罩别件，是旧硬交不是本件好止。
- **可逆的几何顺序**：先就位旧压架，再从−X把水平眼位滑进旧孔；逆序只沿外侧−X退本件，然后旧压架才下降。24 mm每向121样，除了指定插针/圆孔网格压配无异件交。+X反面入距终点15.4 mm已撞旧腿，不是替代服务方向。实际压入/拔出力和维保操作仍无实测。
- **端位独立核**：旧短挡腿上一版最后未见严交的Z−4.4、0、+4.8三状态，新撑作用首样都为−Y0.45且各自终点无异件交。位置间185个样对新件清；不是任意姿态或实测公差。全转按新件最大Y与全部随转件最低Y分隔至少56.4 mm；旧下托+4的81样另清。
- **故障限制**：这是绕X孔的径向承压而非已证明轴向X止拔；单一15100若被抽离，原−8.05压架失持反证完整恢复。以偏心眼位故障做的八个抽样里，±45°在名义闭位已碰H，不能让原厂圆孔随意角度装；无材料、抗拔、疲劳、单失效保护或额定。归一化纯Y力可能使约8 mm轴外支距产生弯矩，不以名义真接触当结构合格。

## 本地复跑
QC_FROZEN为实际Git工作树dd9887f89cb694b91a218a5c93368be3f4a5aa34；w为冻结输入路径共有父目录。15项只读，无下载。

```sh
sh "$w/qc-independent-74-15100-old-leg-shear-stand/verify.sh" \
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
 "$w/qc-independent-74-saddle-15100-cross-retainer/witness.json"
```
