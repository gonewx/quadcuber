# B0工作锁与B50高托未锁：两张独立只读参考

**不是动作、过渡或装机说明。** 按同仓 [01321c4](https://github.com/gonewx/quadcuber/commit/01321c40cc47153fc0a72be018c29b23aa7c972c) 已核字节分别找两种原979件姿态。从原厂件输出Type-1定位引用，不内嵌任何网格；并不将两图写入旧R8、求解器、页面选项或事件链。没有实物负载、真实浏览器或整机许可。

| 引用文件 | 原姿与新增差别 |
|---|---|
| `b0-work-lock-static.ldr` | [14件候选几何](../README.md)的 **低托退40.8mm，R/L开、F/B名义闭且B0°**。双托钥在原退出位，保留B40原墙孔、B99/B100原鼻梁位置；新增14件参考统一中性原色号16，不代表真实库存配色。979原实例显示967，加锁架14，共981引用。 |
| `b50-high-tray-unlocked-static.ldr` | [原高托独立检查](../../B-upper-handoff/README.md)的 **高托0mm、原两把钥在位、四头开且各50°**。不安装外锁架及其固定销；原979显示967。不是把B0低托模型旋转或移位当作动作。 |

省略两个非原厂代理源的共12条显示引用（4个近似舵机及8个名义胎），不作为机械删除或替换。源几何报告的979仍是原输入，之前原始模型的碰撞与负证不被本展示改写。不能拿缺失包络出净空结论。原厂零件库要由已授权本机已有资源解决，文件不附任何零件数据。两份输出分别看，**不作自动下一步、不播放、不插帧、不并置当装配连续性**。

高托和两销位置标签不是独立确认。原上游报告表明：外架即使在错误B50也能接近名义安装位置，±1°的样点又没有两止靴实际限制；若已经装架再往0转，46°是2°网格上最先记录的硬碰（B99等与外架），不是准确机械发生角。两图直接相接不授权。只有实际托得住、外架完全退离、真实回零/同版新机构、独立角读回、工作锁双向实证和F/B真实接管后，才讨论退托；不能由页面先走。

## 对授权同仓源码执行

已安装 Python、NumPy、SciPy。`SRC` 指包含锁定源文件的批准副本（原Git字节已发于01321c4，导出器先验上游14文件的SHA及报告）。命令只读、无网络、不调用 `build()` 的文件生成入口。正常以分支中的相对路径取高托报告；若跟本轮验证一样是较早已批准的准确原Git归档，高托报告单独取自**同一固定Git内容**，可设置 `--upper-report` 指向精确授权副本，仍严验SHA `382ec511ea5987b94840ad5c98299cd179b14595aef50ad9643f841cc12fe60a`。不会取用同名第三方替换件。读不到既有文件就拒绝；不取旧图补。

```sh
set -eu
sha256sum -c SHA256SUMS
python -B export-static-refs.py --source-tree "$SRC" --audit
out=$(mktemp -d)
python -B export-static-refs.py --source-tree "$SRC" --view b0-work-lock-static > "$out/b0-work-lock-static.ldr"
python -B export-static-refs.py --source-tree "$SRC" --view b50-high-tray-unlocked-static > "$out/b50-high-tray-unlocked-static.ldr"
(cd "$out" && sha256sum -c <<'EOF'
c72d1c4512b28b8c83d9989e8b21bbe844958e724da44df148e85349fd65823b  b0-work-lock-static.ldr
763dc5d4ccdd1f7b491732cf674166d49fa4943a8dbcd5d5d93509714e14ea99  b50-high-tray-unlocked-static.ldr
EOF
)
QC_B_SOURCE_TREE="$SRC" python -B test_refs.py
```

在本地可看引用文本，或用已获准且具有原厂库的LDraw阅读器分别打开；未实际渲染。 `--audit` 给两状态各自根引用数、未显示工位、双钥坐标、B40/B99/B100直接源行和输出SHA。没有HTML、网格、浏览器动作或自动放行。
