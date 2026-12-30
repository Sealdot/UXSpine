# 批次格式 · 1

每轮在新目录用 UTF-8 JSON 建立以下三份文件。数组按收到或发生顺序追加。所有 id 在批次内唯一，只用字母数字及 . _ -，首位字母数字。其他字段默认非空文本。未知填原因。输出定位使用相对路径或材料编号，避免真实姓名、私有路径和密钥。先手工脱敏，完整报告仅限本机。

- manifest.json 对象。batch（ID）、product、platform、version、date、mode（设计或交付）、independent（独立回稿数，非负整数）、task、done、limits、next。
- raw/entries.json 数组。逐条 id、method、at、text。复验新发现也单独编号。
- review.json 对象，含以下五个数组。无发现时 issues、top、checks 和原稿均为空，仍须列证据与对象。
  - evidence 每条 id、version、kind（图像、需求、材料、源码、运行、反馈）、at、fact。至少一条。
  - objects 每条 id、name、owner、create、find、manage、resume、result、links、evidence（证据 ID 数组）。至少一条。
  - issues 每条 id、title、object（对象 ID）、raw（原稿 ID 数组）、evidence（证据 ID 数组）、trigger、effect、test、high（布尔）、state（已证实、待核、已排除、设计提议）、action（建议先做、排期、暂缓、接受现状、待复验、复验通过）、reason（依据、反证与优先级）。可用 previous 数组显式指向上批编号，拆分合并保留全部映射。编号永不挪给别的问题。
  - checks 每条 id、issue、version、env、steps、expected、actual、control、result（通过、未通过、待核）、evidence（同版证据 ID 数组）。通过和未通过要有运行证据。复验通过对应旧断言在本版已排除。保留上版批次。
  - top 为至多三个问题 ID，非空问题集至少列一个。

脚本使用 Python 3.9+ 标准库。从 Skill 目录执行，BATCH 和 OLD 指已有批次，OUT 必须是新目录。

```sh
python3 scripts/ux.py check BATCH
python3 scripts/ux.py render BATCH OUT
python3 scripts/ux.py compare OLD BATCH
python3 scripts/ux.py summary BATCH
```

compare 为实验功能，基于产品、端与稳定 ID。换标题可沿用 ID，改变触发条件、后果、对象编号或验收条件、拆分或合并要人工确认。未重测与过期只提示，不关闭。相同版本字符串应表示相同构建。summary 仅返回计数，可作公开汇总。其余文件含原稿或编号，不能直接外发。脚本检查结构与引用，材料真实性、同义去重、证据充分性及产品决定由审阅者负责。
