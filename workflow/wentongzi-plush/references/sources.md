# 依赖与来源

工作流 v1.1.0。公开库提供流程、双审职责与脚本。运行前需配置以下本地依赖，不随仓库分发编译程序、第三方安装包或个人审查记录。

- [问童子方法](../../../skill/wentongzi-plush-framework/SKILL.md) v1.0.0。结合 [Plush Doll Designer](https://github.com/veriyoung/toy-design-skills/tree/17e2278165aebf8fecb061a1a0522920f0d16c30/plush-doll-designer) 和 [OpenVibeModel](https://github.com/Somiona/OpenVibeModel/tree/401b4e6e905898565145cc15b2992b39800ac273/skills) 的七个模块。请将 plush-doll-designer 和 ovm-core、ovm-refsheet、ovm-blockout-sculpt、ovm-poly-topology、ovm-fabricate、ovm-review-aesthetic、ovm-review-tech 分别安装到库根目录的 skill/ 下。
- 使用 Blender 5.3.1。插件 [Seams to Plush Simulation](https://github.com/ThundazZ/Seams-to-Plush-Simulation/tree/c883a7a7b1f0920622917ec631b2cc929b89608d) 由原仓库按 GPL 条款发布。面板位于 3D 视图侧栏 Tool。插件处理分缝与模拟，打印图由独立程序生成。
- [OpenPlush CLI](https://github.com/openplush/openplush/tree/15c9a78f59cd69d5feabbef8bc34932e8fe09fa9) 为早期版本，许可 MIT 或 Apache-2.0。需要单独构建或安装命令行程序。
- 使用 Python 3.14，准备 Shapely、pypdf、reportlab 及其依赖。将制版工具的绝对目录设为 `WENTONGZI_TOOLS`，Blender 可执行文件的绝对路径设为 `WENTONGZI_BLENDER`。在工具目录下分别准备 `blender-addon/seams_to_plush_simulation/`、`openplush/bin/openplush-cli.exe` 和 `python-libs/`。只使用自己核对过的依赖。
- 将本工作流的目录注册到所在平台的技能入口。角色声明按[审查职责](roles.md)在本机配置，也可由两位独立的通用子智能体分别承担。首次使用前运行[命令说明](run.md)中的核对步骤。
