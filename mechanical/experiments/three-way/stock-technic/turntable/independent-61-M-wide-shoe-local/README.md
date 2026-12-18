# 低 61：M 宽鞋的理想静点与原柱干涉

**不放行。** 同一 M 候选 c9d2d2e7… 的两个检查点各自验证，未与 U 宽头合并，未声称跑完该候选整机动作。

- 在 **L40.4**：原厂 43857 相对理想 56 mm 方，X28 侧面只有 M 层有相交投影，两片各 32 mm²；U/D 正面积为零。只说明这一个鞋的位置，不证明夹力、整个旋转或另一侧夹紧。
- 在 **L39.5**：发生真三角穿越的是下方原厂 **6536 适配器**，不是鞋。它在名义模型位置撞原 **32278** 固定柱，见证点约 (38.2105, −17.5587, 31.4441) mm。没有删除或替换旧柱。这是不同输入位置，不能以 L40.4 的理想接触覆写。

该静态小试不引入 D 扫掠、U/M 联动、实机或动作键，不发布任何网格。

## 重放

需 Python 3、NumPy、SciPy；输入是固定 c5835d 工作树、已锁定的 late-static-fragments 解析器和 X12 局部裁面脚本，源哈希在脚本中。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -B audit.py "$QC_BASELINE_C5835D" "$QC_NATIVE_PARSER" "$QC_X12_LOCAL_AUDIT" | cmp - witness.json
```
