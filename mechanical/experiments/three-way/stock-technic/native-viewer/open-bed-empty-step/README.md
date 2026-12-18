# 开放托床：同版空托 W0 ⇄ +2 mm 的只读核查

**只开放本机数字端位选择，不打开机械动作。** 这不是悬空落托、闭扣、带方或托→F/B接重，也没有真实浏览器/拖动通过。两份引用可以分别在已获准、加载同版原厂库的本机 LDraw 阅读器查阅；不修改现有 viewer、不生成 HTML、不串接下一动作、**不插值**。没有附图、网格、生成 .ldr 或设备操作。

## 为什么选这一步

只取 [原开床审计](../../four-arm/11478-open-seat-keeper/) 的同一 **h0、d20、q0** 已落座空托，使用它本来就有的 W0 和 +2 mm 端位。8个动件的源行都来自原 compact()，以审计组 ID **audit:compact-empty-tray/h0/d20** 区分；这是固定的数字刚体组身份，不是声称已经建立的实体导轴。床内32件完全不动。端点各40条 Type 1；独立读回核对相同实例 ID、库存、旋姿，只有这8件各加 +W5 LDU（2 mm）。原 R5/四翼/下架进入碰撞计算，而不是画面临时删掉来求通过；原试验没把合扣或停靠着的 keeper 放进这个横移区域，故不外推已装 keeper 的动作。

| 证据 | 精确范围 |
| --- | --- |
| 全程 AABB 分离 | 8 动件对 1,316 固定件（1,152四翼＋120旧R5＋12下架＋32托床），共 **10,528** 对。用起止包围盒的合成覆盖纯 +W 平移全程，不用图片插值。下界 0，10 对等于0包含面/销的相切，不给公差或受载余量，其余最近的充分分离界 **1.19978768 mm**。1e−9 数值阈值不是实物公差。 |
| 两侧共同面斑 | b-8↔land-8 与 b8↔land8 的实际外露 V64 面是两对不同的原厂零件。各取同一原生三角对，把固定面三角与移动面三角在两端的半平面相交，再向内收，校验每个保守多边形都严格位于三端面内。纯平移时三角凸性保证这块固定多边形在整个 W0…2 均被覆盖；**各至少0.078900 mm²**。原两端整片名义面积约46.888/27.844 mm²，不能把端点大面积当成全程保证。 |
| 独立承托的边界 | 两原厂托轨分别保留在原模型，皆落在相同R5回架，不能当一侧丢失后的**独立物理备份**。压合斑不证明重心、可分侧实际反力、水平防跑、抗抬或锁闭；没测实际手推或驱动。没有带载或硬件许可。 |

## 同一源的本机端位选择

使用 Python 3/NumPy/SciPy；同仓已授权的 h0 开床原件、dd9887f 与 c5835d 固定源，按[原三张静态引用的前置](../late-static-fragments/README.md)准备。既有静态导出器只作为原厂行格式/顶点核对函数，不改它。只在新的临时目录生成引用和 JSON 数值。源文件或覆盖门不符时返回 HOLD；禁止换视图以外的模式。

    v="$SRC/native-viewer/open-bed-empty-step"
    work=$(mktemp -d)
    export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
    export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
    (cd "$v" && sha256sum -c SHA256SUMS)
    args=(--sources "$SRC" --base "$DD9887" --stock "$C5835D" \
          --late-refs "$SRC/native-viewer/late-static-fragments/static-fragments.py")
    python3 -B "$v/native-step.py" "${args[@]}" --current four-open-bed-h0-empty-W0 --select next \
      --output "$work/plus2.ldr" > "$work/next.json"
    python3 -B "$v/native-step.py" "${args[@]}" --current four-open-bed-h0-empty-W2 --select previous \
      --output "$work/zero.ldr" > "$work/previous.json"
    python3 -B "$v/verify-refs-pair.py" "$work/zero.ldr" "$work/plus2.ldr" "$work/next.json"

若只要审计 JSON，去掉 --current/--select/--output。当前键也可用 inspect 重出同一端位；错误父案键、越界 next/previous、任意新角/插值命令都不生成文件。选的是两个数字位置，不向实体发出“前/后退”动作。预期 SHA：

- W0：1c591b805d12e5ae0bfbcca132e8e8003025bec8ea88e47e1f9fc894eb94ebc1
- W2：bf044ac5e25d547d80dd80822693ae1d9d9b2eb668ed40892b7ad5c92822faaf

## 尚未满足的实际操作试验

还缺一套**同一 h0 物理装配**内可独立验明的空托保持：真正装上的导向、两向硬限位、相对于固定R5的零/端位读回、沿 W0…2 发生一侧脱落或脱轨时仍接住的另外一路承托，以及实装所有硬挡/keeper后的净空与末端捕获。这些不能由上表的双轨几何变成假设。先保留起止、路径中双侧接触/姿态与每一侧失效单列的证据要求；不要求用户现在通电、推托或撤件。实际 WebGL、鼠标拖动和两键映射则在有许可的普通本机浏览器单独验证。在完整证据到齐前，原整机首断点、所有转动/释托控制和实物门槛仍 HOLD。
