# 低 61：16 mm 力臂的两件同相／错相对照

**不放行。** 复跑局部 4fc13c… 的 6632 原厂薄梁和 32062 原厂十字轴。薄梁中间是圆孔，两端真键孔相距 16 mm。从原生参考文件只取零件网格，不借用 R8 的实际装配姿态。

L39.5 / L40 / L40.5 三个试姿的输出中心 X=73 / 72 / 71 mm，名义全跨度 2 mm（非 ±2 mm）。以相同中心独立比较十字轴：

- 随薄梁同时转：三个名义姿态这一对都未见严格穿越。
- 轴只平移、却不随相位转：中点仍不碰，两个端点会碰原厂梁。

这排除了只验 HOME 或只比较孔中心的替代检查。不是连续、夹力、实机公差、轴防脱、真实装拆或完整夹持的验收，也未重跑同版整机的 21 档。没有动作键或附加网格。

## 重放

固定 c5835d 源工作树与实验树现有 late-static-fragments 解析器。脚本核对完整哈希，只用已锁定仓内原件。需 Python 3、NumPy、SciPy。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -B audit.py "$QC_BASELINE_C5835D" "$QC_NATIVE_PARSER" | cmp - witness.json
```
