# 效果记录与周计划

仅在用户或本机规则明确启用时使用。记录发生在正在进行的真实项目会话内。盲测、演示、只读、禁止留存、项目身份不明时跳过。禁止为补数据扫描其他项目、抓历史对话、添加埋点或联网。没有证据就保留未知。调用失败要说明缺口，勿声称已回收。

## 在项目根目录执行

使用当前安装的 scripts/outcomes.py，工作目录始终是同一产品根目录。每个变更用一个可复用的任务编号，每条发现用项目内已有问题编号，证据使用本次决策、提交或测试记录编号。没有现成编号时在本次验收回复里给短编号，复验沿用。勿把用户、文件名、路径、原文或截图作为参数。命令不接受证据正文，编号仅以摘要落盘。脚本校验结构，证据真实性由执行审阅的助手核对。

复验或接手任务先在相同根目录用 `python3 -IB "$HOME/.agents/skills/ux-spine/scripts/outcomes.py" status --task T42 --issue I1` 核对已记阶段和当前状态。没有原编号或无法确认对应关系时不要猜测。每个实际完成的阶段先记一次 review，零发现也要记。同一任务同阶段同证据重放会去重。阶段选 design、delivery 或 followup。按发现的首要类别选 visual、flow、ownership、recovery、access、other。一个编号跨阶段沿用同一分类。下例为调用格式，请替换编号，切勿将示例计入产品。

```sh
tool="$HOME/.agents/skills/ux-spine/scripts/outcomes.py"
python3 -IB "$tool" record --task T42 --stage delivery --topic visual --state review --source review --proof R42
python3 -IB "$tool" record --task T42 --stage delivery --topic visual --issue I1 --state found --source render --proof R42-1
python3 -IB "$tool" record --task T42 --stage delivery --topic visual --issue I1 --state fixed --source change --proof C43
python3 -IB "$tool" record --task T42 --stage delivery --topic visual --issue I1 --state verified --source test --control --proof T44
```

- 审阅提出记 found，事后证实该次审阅漏掉的记 missed。证据来源选 review（仅 found）、render、test 或 feedback。明确采纳记 adopted（decision 或 change），暂缓记 declined（decision），确认误报记 false（decision、test 或 render）。已修改可直接记 fixed。未决不算误报。
- 原问题、正常对照和相邻边界均实测符合预期，才用不同的 test 或 render 证明 verified 并加 --control。失败或复发记 regressed，依据 test、render 或 feedback。再修复后重新验证。只发布或编译通过不能替代复验。
- 仅对 verified 的发现，在本项目已获准使用的汇总证据可比时记录 impact。已有记录时沿用任务与问题编号，回访先记 followup 的 review。来源选 analytics 或 study。用 --comparable 确认同任务、人群、分母定义和取值口径。用 --measure 依次提供指标、前窗起止日、后窗起止日（四个 YYYY-MM-DD，含首尾，等长且互不重叠）、前窗命中数、前窗机会数、后窗命中数、后窗机会数。仅支持 completion 完成率和 failure、retry、abandon 等负向率。分母必须为正。记观察方向，不能断言因果或显著性。不同问题、样本和指标不合并分母。
- 仅在得到历史回填授权时才用 --cohort history 和原审阅版本 --version 0.3。按录入日记账，始终单列，不能作为新版本成绩。

## 本机周计划

```sh
python3 -IB "$HOME/.agents/skills/ux-spine/scripts/outcomes.py" plan
```

默认统计本地昨天截止的七个自然日，可用 --end YYYY-MM-DD。live 是真实任务记录，retrospective 是回填。reviewed_tasks 按任务去重，reviews 按阶段计，transitions 计事件，latest 按本周有变化的发现取末态。application 只看本周状态有变化的审阅发现，依次统计发现、曾采纳或已实施、曾实施、当前仍验证通过。事后漏检不计为贡献。open_all 含历周尚未处理完的发现。effects 只统计本周有更新且仍有验证或观察结果的发现。没有任务总清单时不算触发率。没有用户观察时不算改善率。按 priorities 列最多三项下周工作，写清证据、验收条件和缺口，结合固定回归决定是否试验规则。定时执行需另行配置。

私有目录 ~/.ux-spine/ 按项目根目录摘要隔离，目录权限 0700。记录仅含日期、摘要编号、分类、阶段、状态、版本、来源和可选汇总量。摘要用于去重，无法防止本机已知编号猜测。周计划只输出聚合值，不导出项目清单。停用时移除自动触发规则与定时任务，按需单独清理本机数据。更换项目根目录会建立新的记录空间。
