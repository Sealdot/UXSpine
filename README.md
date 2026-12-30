# UXSpine

**Review product architecture before implementation. Verify user journeys before delivery.**

UXSpine 是一个面向 Codex 的产品体验审阅 Skill，附带可离线运行的报告和版本比较工具。适合需要检查跨页面分工、信息归属、状态恢复和历史记录的产品迭代。

例如，给首页加“继续编辑”时，先判断任意旧稿应该去哪里找，再验证同名稿、改名和跨日操作后，打开与保存的是否仍是同一份稿件。

[安装](#安装) · [日常迭代](docs/workflow.md) · [手工工作表](templates/review.md) · [批次格式](skills/ux-spine/references/format.md) · [MIT](LICENSE)

## 安装

在 Codex 中使用 Skill Installer，或下载 [GitHub Release](https://github.com/Sealdot/UXSpine/releases) 的压缩包，将其中的 `ux-spine` 文件夹放进 `~/.agents/skills/`。已有同名 Skill 时先核对版本，避免重复安装。

```text
$skill-installer install https://github.com/Sealdot/UXSpine/tree/main/skills/ux-spine
```

也可以直接让助手读取本仓库的 [SKILL.md](skills/ux-spine/SKILL.md)。需要自动触发时，按[工作流指南](docs/workflow.md)配置项目或用户级规则。

## 两个使用入口

**开发前**，确认对象归属、入口职责和能暴露问题的验收路径。

> $ux-spine 设计检查。首页想新增“继续编辑”，资料库已有全部稿件。请看同名、改名和归档之后的入口分工。

**交付前**，先沿任务和对象分别审阅，再对照替代入口、已有保护与限制。保留原始发现、排除原因和待核问题。

> $ux-spine 交付审阅。只读检查这次改动，跟踪从历史打开、修改到保存后再次进入的路径。请区分源码判断和实测结果。

默认交付简短判断。需要可追溯的文件时，明确要求生成批次和离线报告，指定一个新的私有目录。模型负责审阅和判断，Python 工具校验结构与引用，生成 Markdown、单文件 HTML 和版本差异。它不会自行启动产品或访问模型服务。

## 用虚构项目试跑

Python 3.9+，运行时仅用标准库。以下命令在仓库根目录执行。报告输出目录必须是新目录。

```sh
python3 skills/ux-spine/scripts/ux.py check examples/studio
python3 skills/ux-spine/scripts/ux.py render examples/studio .local/demo
python3 skills/ux-spine/scripts/ux.py compare examples/studio examples/studio-v2
python3 skills/ux-spine/scripts/ux.py summary examples/studio
```

打开 `.local/demo/report.html` 查看可筛选的报告。也可直接阅读[第一版](examples/studio/output/report.md)、[复验版](examples/studio-v2/output/report.md)与[比较结果](examples/studio-v2/compare.json)。示例中，提交前目标难辨的问题复验通过，多端并发仍待核，旧版未复测项继续列出。

版本比较为实验功能。它依赖稳定的问题编号和显式映射，拆分、合并与口径变化需人工确认。未重测不会自动关闭。

## 隐私与验证边界

完整报告包含审阅原稿和证据摘录。真实材料请放在私有目录，分享前检查内容。汇总命令只输出计数。仅有截图不能推断提醒频率，仅有源码不能证明用户已经受益。独立审阅需要隔离上下文与授权，单上下文会标明自审。

## 开发与测试

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/release.py
```

打包脚本会解压并验证四个命令。可选的浏览器测试需要本机 Playwright 和 Chromium，运行 `node tests/browser.cjs examples/studio examples/studio-v2`。欢迎用虚构或脱敏材料提交可复现的问题。
