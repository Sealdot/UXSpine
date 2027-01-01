# UXSpine

**Review product architecture, user journeys and visual consistency in Codex.**

UXSpine 是一个面向 Codex 的产品体验审阅 Skill，附带可离线运行的报告和版本比较工具。适合需要检查跨页面分工、信息归属、状态恢复、UI 规范和视觉一致性的产品迭代。

例如，给首页加“继续编辑”时，先判断任意旧稿应该去哪里找，再验证同名稿、改名和跨日操作后，打开与保存的是否仍是同一份稿件。

[安装](#安装) · [日常迭代](docs/workflow.md) · [手工工作表](templates/review.md) · [批次格式](skills/ux-spine/references/format.md) · [MIT](LICENSE)

## v0.4.0 候选版

本分支供试用，正式版仍为 [v0.3.0](https://github.com/Sealdot/UXSpine/releases/tag/v0.3.0)。候选版沿用 v0.3 的视觉审阅规则，补充了建议的验收步骤和正常对照。可选的[效果记录与周计划](skills/ux-spine/references/outcomes.md)支持按项目查询、去重和复验。缺少可比数据时，用户效果保留为未知。

试用时，从本分支运行 `python3 -B tests/release.py`，解压 `.local/UXSpine-v0.4.0-candidate.zip`。确认没有同名安装后，将解压出的 `ux-spine` 文件夹放入 `~/.agents/skills/`。安装不会自动启用记录或定时任务。启用前请阅读[工作流指南](docs/workflow.md)。

## 安装

以下下载链接和安装命令对应正式版。

在 Codex 中使用 Skill Installer，或下载 [v0.3.0](https://github.com/Sealdot/UXSpine/releases/tag/v0.3.0) 的压缩包，将其中的 `ux-spine` 文件夹放进 `~/.agents/skills/`。已有同名 Skill 时先核对版本，避免重复安装。

```text
$skill-installer install https://github.com/Sealdot/UXSpine/tree/main/skills/ux-spine
```

也可以直接让助手读取本仓库的 [SKILL.md](skills/ux-spine/SKILL.md)。需要自动触发时，按[工作流指南](docs/workflow.md)配置项目或用户级规则。

## v0.3.0 的 UI 审阅

配置[自动审阅规则](docs/workflow.md)后，涉及 UI 的产品迭代会自动进入视觉审阅，包括只改一个图标、几行文案或一处间距的任务。开发前明确适用规范和可接受的差异，交付前按改动范围核对实现与渲染。安装包不会自行修改全局规则。

例如，导航从双行收为单行时，检查图标与文字是否仍然对齐，选中标记是否清楚，原来的状态提示是否仍能找到。控件框、点击区和可见笔画分别判断。只有源码时会注明画面未核验。

## 两个阶段与专项审阅

**开发前**，确认对象归属、入口职责和能暴露问题的验收路径。

> $ux-spine 设计检查。首页想新增“继续编辑”，资料库已有全部稿件。请看同名、改名和归档之后的入口分工。

**交付前**，先沿任务和对象分别审阅，再对照替代入口、已有保护与限制。保留原始发现、排除原因和待核问题。

> $ux-spine 交付审阅。只读检查这次改动，跟踪从历史打开、修改到保存后再次进入的路径。请区分源码判断和实测结果。

**UI 专项** 可在两个阶段使用，也能直接点名。先确认适用规则，再对照公共组件、页面覆盖和实际画面。没有可比画面时，明确列出渲染待核项。

> $ux-spine 检查设置页与详情页的 UI 规范和视觉一致性。对照设计文档、源码与这几张截图，列出已证实的偏差、允许的差异、缺少的规则和应补测的状态。

[视觉审阅指南](skills/ux-spine/references/visual.md) 包含手测方法和可选的本地笔画测量工具。只在材料能够支持时报告具体数值。本机已有 Pillow 时可用 `scripts/ink.py` 测量截图中的可见边界。没有 Pillow 时仍可手测，报告命令不受影响。

默认交付简短判断。需要可追溯的文件时，明确要求生成批次和离线报告，指定一个新的私有目录。模型负责审阅和判断，Python 工具校验结构与引用，生成 Markdown、单文件 HTML 和版本差异。它不会自行启动产品或访问模型服务。

## 用虚构项目试跑

在仓库根目录用 Python 3.9+ 执行以下命令，仅需标准库。报告输出目录必须是新目录。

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
