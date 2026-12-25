# 顾问团

版本 v1.2.0

常规顾问团六位，工业设计顾问团四位。深泽直人同时参加两组，合计九位。

## 直接这样说

- “召集工业设计顾问团。请从四个角度判断音箱顶盖要不要保留一圈亮缝。”
- “只请艾维和葛切奇，评审网罩的材料交界和拆装顺序。”

- “请深泽直人评审这款床头音箱。关灯以后，用户怎么找到音量键？”
- “请乔布斯和马斯克各自评估，首版要不要做触屏？最后给我一个取舍建议。”
- “召集顾问团，评估这款产品能否按期上市。” 主持人从常规六位中选两三位。说“六位全体评审”请齐六位。“五位全体评审”沿用原五位名单。
- “请诺兰把这段五秒视频续写五秒，列出要保留的动作和声音。”
- “请江南评这段小说，先看人物选择和情感变化，再看对白潜台词与叙事节奏。保留结局，只改一处。”
- “把我刚确认的决定和验证方法保存为床头音箱项目交接。” 新对话可说“继续床头音箱的顾问评审，请芒格复核这次定价。”

## 常规顾问团

| 顾问资料 | Codex 角色名 | 专长 | 优先检查 |
| --- | --- | --- | --- |
| [乔布斯](steve-jobs-perspective/SKILL.md) | `advisor_jobs` | 产品 | 取舍、首用体验、产品定位 |
| [深泽直人](naoto-fukasawa-perspective/SKILL.md) | `advisor_fukasawa` | 工业设计 | 人、物、环境与使用动作 |
| [马斯克](elon-musk-perspective/SKILL.md) | `advisor_musk` | 工程 | 需求、物理约束、成本与瓶颈 |
| [芒格](munger-perspective/SKILL.md) | `advisor_munger` | 商业 | 激励、反向推演、机会成本 |
| [诺兰](christopher-nolan-perspective/SKILL.md) | `advisor_nolan` | 影视叙事 | 观众信息、时间结构、连续镜头 |
| [江南](jiangnan-perspective/SKILL.md) | `advisor_jiangnan` | 文学评稿 | 人物选择、情感塑造、关系潜台词、叙事节奏 |

## 工业设计顾问团

| 顾问资料 | Codex 角色名 | 专长 | 优先检查 |
| --- | --- | --- | --- |
| [深泽直人](naoto-fukasawa-perspective/SKILL.md) | `advisor_fukasawa` | 使用行为 | 环境、姿势、第一下动作 |
| [乔纳森·艾维](jony-ive-perspective/SKILL.md) | `advisor_ive` | 材料、加工与交互 | 触点、形面过渡、分件和维护路径 |
| [康士坦丁·葛切奇](konstantin-grcic-perspective/SKILL.md) | `advisor_grcic` | 结构、成形与制造 | 承载、连接、成形、装配和样件验证 |
| [佐藤大](oki-sato-perspective/SKILL.md) | `advisor_sato` | 创意与产品辨识度 | 改变一个条件，让用途、个性或系列差异更易看出 |

说“召集工业设计顾问团”或“工业设计圆桌会”请齐四位。只点名时按指定范围邀请。未注明分组的“全体评审”仍请常规六位。明确指定九位时，深泽直人只参加一次。[分工和试样示例](industrial-design.v1.0.0.md)

支持角色调度的 Codex 可以按角色名创建独立子智能体。其他环境可根据名单中的资料做单会话分析，需标明实际方式。角色依据作品和可核验资料进行推演，具体意见归于本次分析。

## 文学评稿

“请文学顾问评稿”默认点名江南。请参阅[文学评稿方法](jiangnan-perspective/SKILL.md)，依次检查人物选择、情感塑造、关系潜台词与叙事节奏。想拍成短剧时可以让江南处理人物和台词，诺兰处理视点、镜头和时长。

## 怎样接续

跨会话可复用的是角色配置和你确认保存的项目交接。重新点名会开启新的工作上下文。先查看[交接模板](projects/handoff-template.v1.0.0.md)或用[虚构样例](examples/demo-speaker.v1.0.0.md)试一次。交接文件放在 `advisors/projects/<项目标识>/`。有多个项目同名时请明确指定一份记录。

## 工具入口

- [顾问团调度](../skill/advisor-team/SKILL.md)负责选人、并行评审和汇总，可用 `$advisor-team` 指定。
- [女娲](../skill/huashu-nuwa/guide.v1.0.0.md)负责研究新顾问和维护方法，可用 `$huashu-nuwa` 指定。
- [资料出处和许可](sources.v1.2.0.md)记录固定版本、访谈和使用边界。
