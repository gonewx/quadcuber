# 低 61：左止墙在 X12 的原件静态压面

本叶仅重建新的中央实腹反力接口（局部来源 8de9ce9…）：保留原厂 64179 左墙，新增 32524、15100 与两枚 2780。它不依赖旧 32062 根轴那四幅静态图，也不把相关试件并入旧版。

从固定 c5835d 的原始 MPD 读四种零件，逐件按右手坐标系放置，裁相对两面的真三角。X=12 处有 **29 个正面积裁片**，总约 **3.644299 mm²**，最大单片约 **0.275544 mm²**。这些是共面几何诊断，不能凭面积推断承载能力或实物装配公差。记录的销和横梁只用来确定试验构型；未在本脚本验证整体受力、两向防拔、带载或先承后放。没有动作键，不发布网格。

## 重放

`QC_NATIVE_MPD` 指向 c5835d 中固定的 `mechanical/inputs/baseline-machine-899.mpd`。
`QC_NATIVE_PARSER` 指向实验树固定的 `native-viewer/late-static-fragments/static-fragments.py`（已有签名的本机原件读取器）。需 Python 3、NumPy 和 SciPy，两个文件的完整哈希由脚本验证。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -B audit.py "$QC_NATIVE_MPD" "$QC_NATIVE_PARSER" | cmp - witness.json
```
