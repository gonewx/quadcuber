# 8.8 mm 原厂齿条定位台架（独立备选，不替换 434 件合机）

[原厂 MPD](wide-rack-cartridge.mpd) · [新增件 BOM](wide-rack-cartridge-bom.csv) · [机理与配合数据](wide-rack-cartridge-proof.json)

8.4 mm 版已经有[实际 CAD 反例](rack-inward-float-proof.json)，本试件把两侧名义轴距扩大到 8.8 mm。20 个新增原厂件经原厂 3673 光销的圆冠支点、短梁与 11L 背桥传回实孔；模型共 25 个实例，含 5 个留用件，不是机器 BOM。

49 个选定开合位置、24 个待验实体对，无非配合严格三角交线。额外做 121 个行程点的 0.02 mm 向外试探，两齿条分别始终有至少 3 和 4 个实际支点网格接触。这只确认在规定位置能摸到定位面，不能证明轴距保持、传动接触、实际夹持力或带载稳定性；当前台架没有防向内浮动的预压件、两侧独立反馈，也未合入原机。请勿据此上电或自动夹方。

在本目录以已存在的冻结老版 checkout 重建：

```sh
QC_FROZEN=/path/to/quadcuber-dd9887f OPENBLAS_NUM_THREADS=1 python -B build_wide_rack_cartridge.py
```


## 齿区后续独立复算
[连续几何与双向触齿](wide-rack-contact-proof.json)：在行程 0–12 mm、初相 ±0.75°、单侧向内 0–0.20 mm 的理想模型域，原件三角投影和分域误差预算给出两侧均至少 0.001264 mm 的保守下界，不是实物公差。另在锁定齿条位置的独立正反转接触试验，588/588 个筛选位形的首个交线都落在原生齿形区；CAD 双向角空程最高 6.296875°，不能当实测。
[齿宽的离散截面](wide-rack-flank-width-proof.json)：相对齿轮中心 −0.8/+0.03125/+0.8 mm 三截面各见 588/588 个正确方向齿面；±1.6 mm 各 90/588；±2.5 mm 无。不宣称全部标称齿宽受载，也不据此推算实物夹持力。
复算：在本目录安装 GEOS C 库（3.11+），设置同一 `QC_FROZEN`，依次执行 `python -B prove_wide_rack_contact.py`、`python -B verify_wide_rack_axial_flanks.py` 及 `python -B rack_seat_gate.py`。最后一个脚本的 8 个判断测试只作用于独立实验模型，不接硬件，也不允许自动夹方。
