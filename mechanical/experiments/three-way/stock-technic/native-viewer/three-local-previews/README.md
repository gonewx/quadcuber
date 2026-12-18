# 统一生成三种局部 3D 预览（HOLD）

从**包含原厂冻结 Git 对象**的实验分支重放三个原有、彼此独立的查看器。无需外部服务器；不将渲染网格或生成 HTML 提交到 Git。不修改主分支、旧模型、控制逻辑或实机。

在仓库根目录执行（Linux，Python 3 + NumPy、Git、GNU mv；输出父目录应存在且可写）：

```sh
v=mechanical/experiments/three-way/stock-technic/native-viewer
sh "$v/three-local-previews/build-all.sh" . ./quadcuber-local-preview
```

浅克隆或只下载 HEAD 源文件不保证包含 `dd9887f` 和 `c5835d` 两个原厂冻结 Git 对象；构建需要完整历史或已取得这两个对象。三个查看器各自的 CPU 复跑另外需要 Node.js。

然后用浏览器打开生成目录的 `index.html`。若输出已存在，或某个同版已锁定输入不匹配，脚本停止，不覆盖已有文件。源码和离线绑定已核，不宣称实际拖、缩、点击或 WebGL 已验。另见 [三案对比与整机验收缺口](../../THREE-WAY-CHECKPOINT.md)。

## 可选：其它本机局部诊断

- [一份 Linux 工作树复跑三案、四翼无方六态与 R 双开接口核验](REPLAY-NATIVE-LINUX.md)。
- [18 件同足的三个原生诊断快照](../four-arm-common-foot-local-review/README.md)。它的 1152 件四翼背景不是上述 988 件六态，不能混用；不在三案索引或一键验收里，不演示接重、带方或解方。
- [三张原厂静态引用](../late-static-fragments/README.md)：开放托床（无门扣）、低 61 右拆耳（无驱动）和单掌移动笼侧偏红态。按同版原厂库分别查看，只导 Type 1；不纳入一键生成，动作按钮仍禁用，不加下一步或插值。

这些局部页的 CPU／CAD 检查不能替代真实浏览器交互或实机验收。实机仍沿用[原有实物放行标准](../../acceptance-mechanical-review-v1/THREE-PHYSICAL-RELEASE-CRITERIA-HOLD.md)，本节不修改任何门槛。
