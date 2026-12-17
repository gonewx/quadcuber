# 从 Quadcuber 仓库在本地打开单掌轴盒

只重建单掌14站，不重建四臂、转台或老的综合网页。已有 Python 3.12、NumPy、Node.js 与 Git 的 Linux 环境即可；本步骤不安装浏览器、零件包或其他外部资产。源码预检必须读取同一个仓库已有的两个历史对象，不能用浅克隆缺失的历史冒充完整构建。

**使用 [已发布源码 c741b8e…](https://github.com/gonewx/quadcuber/tree/c741b8e8625186a91c50bd043119a9c4a0ce0702/mechanical/experiments/three-way/stock-technic/native-viewer)。** 仓里放的是源码，不是新 HTML。c741 的准备脚本只复原模型缓存和闭包：用下列命令时会从原 c5835d 对象补入渲染轨迹所需的七个同仓 Python 源文件。若选择包含本修复的较新提交（请把其完整 SHA 写进 QUADCUBER_SOURCE_REF），准备脚本会自动归档这七个源码；两条路都不添加零件网格。旧仓库 [综合离线文件](https://github.com/gonewx/quadcuber/blob/7529f2838619e0c7df78b5420e632decf3ae2c97/mechanical/experiments/three-way/stock-technic/native-viewer/QuadCuber-offline.html) 仍可用其原有下载方式打开，但绝不是这份14站轴盒。这个 GitHub 文件页只预览源，不执行 3D。

## 一次本地重建

在已有 gonewx/quadcuber 工作目录运行下列 Bash 片段。默认用 c741b8e… 的冻结源码。如需改用含本修复的新提交，在运行前设定 QUADCUBER_SOURCE_REF 为已批准的完整 SHA。若本地缺 c741 源码提交，git archive 会退出128（本机显示 fatal: not a tree object）；若缺 c5835d 历史，PREPARE_HOLD 包住同类 Git 错误。先用现有仓库权限取得这两个提交。浅克隆或只下载源码 ZIP 不够。本地不需要 checkout 或 merge。

默认读取同仓 7529f28… 中已经存在的原证据 ZIP。完整克隆应有该历史，但本轮本地 Git 不含这一对象，**未运行这条默认取件分支**。若看到 PREPARE_HOLD 且 Git 退出128（本机 git show 7529 时显示该 ZIP 路径 does not exist in 7529；已核它确在远端固定提交），可只下载[这份同仓固定提交的原 ZIP](https://github.com/gonewx/quadcuber/blob/7529f2838619e0c7df78b5420e632decf3ae2c97/mechanical/experiments/three-way/stock-technic/round-2026-12-16/OPEN-ROOF-CASSETTE-EVIDENCE.zip)保存到本地，设定 QUADCUBER_PALM_SOURCE_ZIP 为其本地文件名，再运行下方命令。脚本会比对该 ZIP 的 Git blob 和 SHA-256；它不是新附件、无需解压，也不能替代本机缺失的 c5835d。**实际打通的是**已核同仓 ZIP 副本＋Git 中的 c5835d。任何对象缺失或哈希不合均停止，不能当成验收。该命令不会 checkout、安装软件、上网找零件或改工作区；它只在临时目录和新输出目录写文件。

    (
      set -euo pipefail
      export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
      export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
      unset NODE_OPTIONS
      repo=$(git rev-parse --show-toplevel)
      ref=${QUADCUBER_SOURCE_REF:-c741b8e8625186a91c50bd043119a9c4a0ce0702}
      view=mechanical/experiments/three-way/stock-technic/native-viewer
      out=${QUADCUBER_PALM_OUT:-"$HOME/QuadCuber-palm-local"}
      file=PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html
      expected=403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e
      if [ -e "$out" ] || [ -L "$out" ]; then
        echo '输出目录已存在。请换 QUADCUBER_PALM_OUT。' >&2; exit 2
      fi
      work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
      git --no-replace-objects -C "$repo" archive "$ref" -- "$view/local-action-source" "$view/preflight" | tar -xf - -C "$work"
      source="$work/$view/local-action-source"
      prep="$work/$view/preflight/prepare_pinned_inputs.py"
      read -r pre_hash _ < <(sha256sum "$prep")
      case "$pre_hash" in
        3cb67a249fe67522c460e59023e2f9ed34b75d3aa5a011205e66ecb2a56ed5f9|019243fe217d09ed162602256bc7591d3114e2e6baa38f00c43b04b384c5cd27) ;;
        *) echo '预处理版本未核验，停止。' >&2; exit 3 ;;
      esac
      python -B "$source/replay.py" --check-source
      prepare=( "$prep" --repo "$repo" --output "$work/inputs" )
      if [ -n "${QUADCUBER_PALM_SOURCE_ZIP:-}" ]; then
        prepare+=( --palm-zip "$QUADCUBER_PALM_SOURCE_ZIP" )
      fi
      python -B "${prepare[@]}"
      p="$work/palm"; v="$p/viewer"; s="$source/source"; i="$work/inputs"
      base=c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
      stock=mechanical/experiments/three-way/stock-technic/in-hand
      if [ "$pre_hash" = 3cb67a249fe67522c460e59023e2f9ed34b75d3aa5a011205e66ecb2a56ed5f9 ]; then
        for f in five-x-level-shoe-band-install-path.py five-x-heel-belt-tube.py five-x-heel-audit.py \
                 five-x-module-audit.py five-ev3-medium-audit.py five-native-audit.py five-native-v3-audit.py; do
          git --no-replace-objects -C "$repo" show "$base:$stock/$f" > "$i/c5835d/$stock/$f"
        done
      fi
      mkdir -p "$v"
      cp "$s/common/build.py" "$s/common/native_geometry.py" "$s/palm/viewer.js" "$v/"
      cp "$s/palm/page-markup.template" "$v/index.template.html"
      cat "$s/common/viewer.css" "$s/palm/cassette-style-tail.css" > "$v/viewer.css"
      cp "$s/palm/export_source_approach.py" "$s/palm/make_manifest.py" "$s/palm/verify-palm-cassette-steps.cjs" "$p/"
      python -B "$p/export_source_approach.py" --zip "$i/OPEN-ROOF-CASSETTE-EVIDENCE.zip" --root "$i/c5835d" --embedded "$i/cassette-three-local-poses-embedded.mpd" --out "$p/native"
      python -B "$p/make_manifest.py" "$p/manifest.json"
      python -B "$v/build.py" --repo "$i/c5835d" --models "$p/native" --manifest "$p/manifest.json" --output "$work/$file"
      (cd "$work"; printf '%s  %s\n' "$expected" "$file" | sha256sum -c -)
      node "$p/verify-palm-cassette-steps.cjs" "$work/$file" > "$work/palm-node-source-only.json"
      mkdir "$out"
      cp "$work/$file" "$work/palm-node-source-only.json" "$out/"
      printf '本地文件：%s\n' "$out/$file"
    )

文件产生并核对 SHA 后，用文件管理器双击或在正常本地浏览器中选择“打开文件”。Linux 命令是：

    xdg-open "$HOME/QuadCuber-palm-local/PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html"

若用 QUADCUBER_PALM_OUT，自行改到上面命令打印的路径。页面是自包含的，原件网格随本地生成页，CSP 禁止网络连接，不要修改浏览器安全设置，不用启动服务、禁用沙箱、放宽 file 访问或装插件。浏览器若无法创建 WebGL，保留页面错误；以原厂查看器打开导出的 MPD 是替代审图，不是 WebGL 通过。没有用户手机、实际浏览器或实机验收记录可继承到这里。

## 打开后看到什么

点击「查看下一已测点」。第14/14站是0 mm，四枚盒销**尚未装**，到这里停。「查缺销 +8 mm 红证」是独立反例，说明未固定的盒能退出，不是装入后的下一步。「查独立静态闭合」不是自动装销。此页面只呈现装盒局部检视，不是组装完的单掌、可带魔方或可自动解方。生成页保留原 LDraw 署名，只本地使用，不上传仓库或网站。
