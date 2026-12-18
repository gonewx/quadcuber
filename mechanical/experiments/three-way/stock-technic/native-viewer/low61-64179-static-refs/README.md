# 低 61：同版 64179 导架的四份静态原件引用

**不放行。** 本目录只记录旧版 32062 根轴。在真 64179、双回框根与原厂 3708 的同版模型中只改变 3708 的 X 位置，其他 13 个根件不动。不要混入改用 24316 根轴或 55013 导轴的后续候选。

| 状态 | X 位移 | 实验中两闭喉的轴向重叠 |
| --- | ---: | --- |
| 名义原位 | 0 mm | 左 6.4 / 右 6.4 mm |
| 检查点 | +8 mm | 左 3.2 / 右 6.4 mm；不是行程端点 |
| 左侧失座反例 | +30 mm | 左 0 / 右 6.4 mm |
| 右侧失座反例 | −30 mm | 左 6.4 / 右 0 mm |

上面是投影和原件几何，不是加载验证，也不表示轴已完全抽出。两个失座位置均有连续几何撤出证据；装配侧进也不是防脱。未嵌入模型网格、未产生机器动作键、未主张真实浏览器运行。模型输出为 LDraw Type 1 引用，使用固定源中的原件及署名，不需要发布生成件或原件网格。

## 重放

在具备以下固定输入的工作区中，用 Python 3、NumPy、SciPy。运行前核对本目录的 `SHA256SUMS`。参数提供固定源而非猜本地文件名；`--sources` 接包含 `turntable/independent-61-M-X-slot-screen/slot.py` 的目录（实验树同路径，入口 SHA 由脚本检查）；`--stock` 是 c5835d 的原厂闭包；其余引用固定的原件校验助手、扫掠和静态导出工具。若缺任一源，结果只可检查现存 JSON，不能声称已重跑。

```sh
set -eu
here=$(pwd)
: "${QC_FROZEN:?fixed dd9887f source worktree}"
: "${QC_SOURCES:?fixed slot source and siblings}"
: "${QC_STOCK:?fixed c5835d OEM closure}"
: "${QC_DOCK:?fixed independent-dock source}"
: "${QC_CORRECTION:?fixed b02261 correction source}"
: "${QC_SWEEP:?fixed B65-FB-custody-geometry audit.py}"
: "${QC_LATE_REFS:?fixed late-static-fragments/static-fragments.py}"
out=$(mktemp -d)
sha256sum -c SHA256SUMS
export QC_FROZEN OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
python3 -B "$here/refs.py" --sources "$QC_SOURCES" --stock "$QC_STOCK" \
  --dock "$QC_DOCK" --correction "$QC_CORRECTION" --sweep "$QC_SWEEP" \
  --late-refs "$QC_LATE_REFS" --assembly "$here/assembly.json" \
  --withdraw "$here/withdraw.json" --output "$out/refs" > "$out/actual.json"
cmp "$here/witness.json" "$out/actual.json"
printf 'Local Type 1 refs: %s\n' "$out/refs"
```
