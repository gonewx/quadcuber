# 8.8 mm 原厂齿条定位台架（独立备选，不替换 434 件合机）

[原厂 MPD](wide-rack-cartridge.mpd) · [新增件 BOM](wide-rack-cartridge-bom.csv) · [机理与配合数据](wide-rack-cartridge-proof.json)

8.4 mm 版已经有[实际 CAD 反例](rack-inward-float-proof.json)，本试件把两侧名义轴距扩大到 8.8 mm。20 个新增原厂件经原厂 3673 光销的圆冠支点、短梁与 11L 背桥传回实孔；模型共 25 个实例，含 5 个留用件，不是机器 BOM。

49 个选定开合位置、24 个待验实体对，无非配合严格三角交线。额外做 121 个行程点的 0.02 mm 向外试探，两齿条分别始终有至少 3 和 4 个实际支点网格接触。这只确认在规定位置能摸到定位面，不能证明轴距保持、传动接触、实际夹持力或带载稳定性；当前台架没有防向内浮动的预压件、两侧独立反馈，也未合入原机。请勿据此上电或自动夹方。

在本目录以已存在的冻结老版 checkout 重建：

```sh
QC_FROZEN=/path/to/quadcuber-dd9887f OPENBLAS_NUM_THREADS=1 python -B build_wide_rack_cartridge.py
```
