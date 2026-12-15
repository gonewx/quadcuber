# 473 件带原厂反力回架的转台 CAD 试片

[可旋转整机](wide-full-fit/turntable-wide-reaction-candidate.mpd) · [BOM](wide-full-fit/turntable-wide-reaction-bom.csv) · [592 姿变件与反力路径检查](wide-full-fit/wide-reaction-bridge-dynamics.json) · [机架五段](wide-full-fit/reaction-machine/turntable-integrated-dynamics.json) · [原杯六段](wide-full-fit/reaction-machine/dual-apq-machine-envelope.json)

在 448 件备选上增加 25 件，通过上座实孔、15L 梁、双侧 6536 键接和双立柱，将反力路径回接到原有两侧导杆和导架。原厂 12L 轴换下原 8L（不增加件数）。10 个承压接口分别有 8 mm 原厂孔内实搭接；四向偏置试算保留真墙接触证据，但原生网格不能代替配合公差、抗扭或刚度实测。

592 个采样与五段指定硬体工况未发现非配合严格交线；原杯/下 EV3 六段连续检查最窄仍为翻方 0.623204 mm。边界只涵盖各报告所列零件与位形，不证明带载变形、实物装配或整机成功。实际 Geekservo 四耳/外壳固定、两齿条预压与到位回读、接方和三个实际驱动负载仍缺。

用同一冻结 dd9887f checkout，在此目录设置 `QC_FROZEN` 后，依次执行 `python -B screen_wide_reaction_bridge.py`、`python -B verify_reaction_bridge_dynamics.py`、`python -B verify_reaction_bridge_machine.py`。MPD SHA-256 `04838bdac2e8a1159a3dcffa6c4fd85ff173adc55c266d1371aa6e8979b10d61`。
