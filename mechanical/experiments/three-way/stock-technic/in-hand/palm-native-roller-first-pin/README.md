# 真单手：高位滚面先碰原销，不先接住承托弯件

此处只有同一窄试件的三个原厂几何：固定比较件 32062 和 6536，加作为滚面的 32123a。它不是外置齿轮箱、旧柱冠或整个机械手验证。

对滚面做四个独立的 +Y 刚体静态诊断。0 时没有严格穿越；+0.001 及 +0.5 mm 时原 32062 轴端已有穿越，6536 仍未碰；+1 mm 时两者均有严格穿越。因此不能以滚面已碰到东西证明它先接住了作为承托件的 6536，也不将原销端当作新承力或止挡。数字偏置只是测试点，不是实物测量、连续首撞或加工公差。

未提供动作键、受力、真实接手、整机连续净空或硬件授权。不复制网格。

## 本地重放

使用 Python 3、NumPy、SciPy；需要固定 c5835d 工作树及实验树的 late-static-fragments 原件解析器，脚本核对完整哈希。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python3 -B audit.py "$QC_BASELINE_C5835D" "$QC_NATIVE_PARSER" | cmp - witness.json
```
