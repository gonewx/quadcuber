# 下层 D：真齿顶窄环、21件原厂回框与实际32123a负证

**仅CAD；不采用这套齿顶推力挡。** 原件600留全、同固定基点 b02261da3c4a692feac8583e2d0aa5838958e2e1。不通电、不装方，不把测试截面或实物手感当放行。

- **齿顶连续窄环，而不是整个表面。** 原32269在Y−44的352个共面原生三角，经圆弧逐边切分与半径事件区间可核一圈完整R[7.04,7.28] mm。R7.04–7.45范围失败：首证R7.3510486、方位0.1774503…0.1794970 rad。R8.6–8.7齿顶也不成圈。理论环半宽0.12 mm仅解释为何严苛，**不是制造公差目标、验收值或按图推荐变成齿顶止挡。** 
- **原厂两排回框明确。** 两枚候选固定臂各接回本机32278的已有真实铰接孔 X48,Y−112,Z0/48，实例 fix-underpan-right-0/48，轴向Y。力路模型：两枚2780→两件6536/各4519→X56框64179→两处相隔48mm的真销接→X64框64179→X56/X72耳→分离的X向上方止挡轴。第一组合（下框X72/底座X64）12对硬交，移动下框X56后仍有4对，保持旧结构并把候选底部连接挪到原孔X48后，名义杯90°、四杆0°的原600+21试件检查0非配合严交、14拟配合三角见证。**没有**由此推断运动联接、锚强度、装配和双向轴向保持。
- **实际不是一个合适的接触件。** 原厂32123a在Y−43.6、Z0的真实两条最低唇为X[46.8,47.8]/[49.8,50.8]，各宽1mm，名义仅近唇交到窄整环，不是整唇都在环内。由15462真头面至外耳实际端面留有理论X浮量−0.2…+1.2mm；偏到外耳的真站位时两唇分别只在R[8,9]/[11,12]，与可证的环交宽都是零。不能用摩擦套圈、固定CAD姿态、假设整圈齿尖或缩写公差消掉这个反证。未验证任何材料、力、载荷和真实游隙；下方实体止挡也没有。

复算以主最小反证包同一 QC_FROZEN、SRC 原厂资产和 Node/Python/NumPy；本附证另使用原厂15462的原始 CC BY 4.0 数据（Max Martin Richter），已在第一轮用于备查，仍保留原件头。
 
```sh
python -B screen_axial_external_thrust_geometry.py "$SRC"
python -B prove_600_gear_thrust_top_band.py "$SRC"
python -B screen_native_upper_thrust_bridge.py "$SRC"
python -B screen_native_upper_thrust_bridge.py "$SRC" --shifted-lower
python -B screen_native_upper_thrust_bridge.py "$SRC" --shifted-lower --shifted-foot
python -B verify_600_actual_roll_pad_band.py "$SRC"
sha256sum -c UPPER-THRUST-SHA256SUMS
```

下一轮比较轴本身/轴承承力路，不把齿面或齿顶当轴向止口。不存在兼顾安装和双向保持证据就维持未放行。
