# 95658 新33：从本仓原厂对象复放两个空载位置引用

**允许的是同版、无方的 ±90° 离散引用导出。** 不生成动作、真实 D/D′、180°、45件变体、旧50、多帧插值、浏览器或硬件结果。`zero33.json` 是33个原件编号、原始颜色、LDU平移及姿态矩阵（数字锁），不存原三角或MPD、不是实际装配说明。`--audit` 只读验出处、依赖和结果，不输出引用帧。

从冻结原33的静态0°正式数字素材（19+14真姿态）取值：逐条对照19的 `fresh.json` 和33的 `x-cup.json`、原 `vertical-X-33-static.ldr` 保持实际颜色和姿态。两份源 LDR、两份源 JSON 指纹都留在 [`zero33.json`](zero33.json)；没有把工作站素材误称为早已跟踪的旧源。33中的95658整台原厂电机在已有Git原始shortcut中分成 `99550c01` 固定定子和 `99617c01` 同转转子；这两条替代一条引用，输出34条引用，仍是33件原厂物料。关于旧单向接口及模型边界参见[上一级局部证明](../README.md)。

## 从已批准的同仓 Git 对象运行

Python 3标准库＋Git即可；不需要先前本地历史目录、第三方缓存、下载、复制模型或新HTML。授权克隆必须已有完整对象。不自动拉取、关闭 Git 懒取，缺对象、数值源SHA不对、额外角度或不是原闭包即拒绝，无任何位置输出。只读取同仓 [c5835d 固定原物料](https://github.com/gonewx/quadcuber/blob/c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f/generated/mechanical/models/support-raised.mpd)（blob `2df8a60383ab355d5f1e6cfbd3e36cb1dc670424`，完整SHA-256 `4b33aedabad790a9c929600d30ef1b74761721d0c1d8d6568db6ca5c8f94b8c1`）。递归148个已署名原厂部件/原语，均有同仓原始CC BY 4.0头，源归属另见[冻结说明](../git-inputs.json)。已确认真实旧对象闭合；不会将资料变换、下载或写回Git。

从本目录、令 `REPO` 指向已授权同仓克隆：

```sh
sha256sum -c SHA256SUMS
python -B refs-only.py --repo "$REPO" --audit
out=$(mktemp -d)
python -B refs-only.py --repo "$REPO" --angle 90 > "$out/33-empty-plus90.ldr"
python -B refs-only.py --repo "$REPO" --angle -90 > "$out/33-empty-minus90.ldr"
(cd "$out" && sha256sum -c <<'EOF'
a73881eaccf9a093ea1a375e9eaaff9b5e382001fd08c964710cf3b3989a69e0  33-empty-plus90.ldr
18febcc8013d11be44a67da3ffed671856662f1a60a4e121bba26f8641a627b8  33-empty-minus90.ldr
EOF
)
QC_GIT_CHECKOUT="$REPO" python -B test_refs.py
```

两输出只供本地符合原版资源的阅读器查阅。没有命令要求用户上方、通电、装拆或运行旧浏览器。当前没有任何新HTML与真实浏览器验收；未把无方±90°误作实际D层、顶两层保持或落座更新。两套45只在审计中保留各自**静态**指纹，不能请求生成它们的动作或位置文件。没有许可将本补丁当发布或将第三方几何嵌入其他页面。
