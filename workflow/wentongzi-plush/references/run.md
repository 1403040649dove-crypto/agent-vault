# 运行和验证

在 Windows 的 PowerShell 7 中，从本仓库根目录执行。先根据[依赖与来源](sources.md)准备本机工具。使用独立的私有项目目录，保留工程原件。

```powershell
$workflow = (Resolve-Path -LiteralPath './workflow/wentongzi-plush').Path
$p = (Resolve-Path -LiteralPath (Read-Host '项目版本目录')).Path
$python = (Get-Command python.exe).Source
$env:WENTONGZI_TOOLS = (Resolve-Path -LiteralPath (Read-Host '制版工具目录')).Path
$env:WENTONGZI_BLENDER = (Resolve-Path -LiteralPath (Read-Host 'Blender 可执行文件')).Path
$flow = Join-Path $workflow 'scripts\workflow.py'
& $python -B $flow hash $p
# 交两名审查员，保存独立回执后
& $python -B $flow gate $p
```

返回 STOP 或非零退出码时停止后续步骤，修正或退回。不要修改脚本绕开审批。

## 建模与数字样

1. 通过版型评审后，根据设计在 Blender 制作与成品同尺度的实体笼。标注结构缝和分色边，应用缩放及必要修改器，检查外法线。把交付网格做成独立命名对象，装饰与灯光分开。使用正面、侧面和背面的真实视图检查神态及绣位。保留工程原版本。
2. 单次 draft 对一个闭合、已应用修改器的网格执行。需有 Mark Seam、能分为圆盘状片区、缩放为 1，最长边与简报相差不超过 0.1 mm。若由多个独立缝制体组成，分别建立子件简报，以同一成品比例各自出样；成套交付前必须复核接合线、组合尺寸和整体用料。未核完不得只凭单件报告交付成套。
3. 将独立交付工程放在本版本目录根下，传递工程文件和准确对象名。命令在后台离线读取，禁用工程自带脚本。网格检查、插件模拟和真实纸样使用同一套分缝，模拟副本会归一化以避免插件的固定容差吞掉小网格。模拟仅检查装配链路，不作为充棉量或手感实测。

```powershell
& $python -B $flow draft $p --blend "$p\model.v1.0.0.blend" --object Body
```

本地程序把三角化后的 OBJ 和同序的零基顶点缝线送入 OpenPlush，输出 proof 下的数字样。不要把 UV 图直接用作纸样。面料名与 ID 请用英文，中文说明写在 material。开口不能作为 OpenPlush 的 seam kind 传入，须在标注页注明。保持原尺寸，切勿在出图时手工缩放。警告不会自动令上游程序退出，必须读 check.json、mesh-audit.json 及 pattern/pattern.json。

## 人工确认标记

```powershell
& $python -B "$workflow\scripts\annotate.py" $p --inspect
```

先备齐正视 front.png、侧视 side.png 和背视 back.png 三张实际渲染或视图，置于 proof 目录。points.pdf 只用于点号定位，不可剪裁。读 proof/points.pdf 和 proof/marks.template.json，按真实朝向与配缝关系将填写好的版本保存为项目根目录 marks.json。不要猜测点号。每个键为模板编号，每个数值为 sewing_line_mm 从 0 开始的点号，3.5 为点 3 到 4 的中点。nap 从毛根指向毛梢，opening 沿序号增加方向从返口起点到终点，无返口的片填 null。notches 的同名标记分别对应两片配缝点。需绣花、非对称翻版、图案或特殊工艺时在独立标注版补齐说明与位置并核对。保留用户要求的原始图。

```powershell
& $python -B "$workflow\scripts\annotate.py" $p
& $python -B $flow proof $p
# 以上完成后重新送两人审查，写齐本轮两份 proof 回执后
& $python -B $flow release $p
& $python -B $flow verify $p
```

实际交给用户的是 release 下的 sewing-guide.pdf 和 pattern 内的原始 PDF、SVG、JSON。印前选 A4、100% 原尺寸、关闭适应纸张，用尺实测 30 mm 框，再试裁。将单面绒的实裁方向在布料背面转印前复核，前后片须正确镜像。先核对净线再核裁线，不重复外加缝份。前后片共有的主返口沿缝线实长与 opening_mm 相差须不超过 0.1 mm，同一模板的各页必须一致。先用廉价近似面料试缝合适，再换正式面料。

同样的功能也可在新对话说“用 $wentongzi-plush 继续这个项目的校样复核”，传入项目版本目录。跨窗口必须重核版本与实际回执，不能把其他会话的总结当作审查通过。

## 出错时

- 打版丢面、重叠或拉伸过大时检查小面、漏缝、未分开的接缝、缩放、薄片和过密网格，调整分片与省道。不要放宽检查器来得到通过结果。
- 已有 proof 或 release 时保留旧版。失败操作保留日志并在新版本重跑。模型、图纸、版本或标记变化都要重审对应阶段。若改变设计或制作要求，先重新走双审。
- 记录实际的审核状态。程序核验独立记录、内容一致性与图纸尺寸，无法替代子智能体阅读，也不能以哈希代替实名签章。
